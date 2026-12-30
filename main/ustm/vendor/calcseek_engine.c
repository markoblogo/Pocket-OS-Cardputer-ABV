#include "calcseek_engine.h"
#include <math.h>
#include <string.h>

/* 2 * E2M1 integer LUT (nibble 0..7 = +, nibble 8..15 = -) */
static const int8_t E2M1_X2[16] = {
    0,  1,  2,  3,  4,  6,  8, 12,
    0, -1, -2, -3, -4, -6, -8,-12
};

/* Strictly 32-bit aligned zero & copy helpers (100% safe on SH7305 PRAM0!) */
static void u32_zero(void *dst, size_t n_bytes) {
    volatile uint32_t *p = (volatile uint32_t *)dst;
    size_t n = n_bytes >> 2;
    for (size_t i = 0; i < n; i++) p[i] = 0u;
}

static void u32_copy(void *dst, const void *src, size_t n_bytes) {
    volatile uint32_t *d = (volatile uint32_t *)dst;
    const volatile uint32_t *s = (const volatile uint32_t *)src;
    size_t n = n_bytes >> 2;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
}

/* Fast exact 2^exp via IEEE-754 exponent bits */
static inline float fast_exp2_i(int exp) {
    if (exp < -126) return 0.0f;
    if (exp > 127)  exp = 127;
    union { uint32_t u; float f; } v;
    v.u = (uint32_t)(exp + 127) << 23;
    return v.f;
}

/* Portable IEEE-754 FP16 <-> FP32 conversion */
static inline float fp16_to_f32(uint16_t h) {
    uint32_t sign = (uint32_t)(h & 0x8000u) << 16;
    uint32_t exp  = (h >> 10) & 0x1Fu;
    uint32_t mant = h & 0x03FFu;
    union { uint32_t u; float f; } v;
    if (exp == 0) {
        if (mant == 0) { v.u = sign; return v.f; }
        exp = 127 - 14;
        while ((mant & 0x0400u) == 0) { mant <<= 1; exp--; }
        mant &= 0x03FFu;
        v.u = sign | (exp << 23) | (mant << 13);
        return v.f;
    } else if (exp == 31) {
        v.u = sign | 0x7F800000u | (mant << 13);
        return v.f;
    }
    v.u = sign | ((exp + (127 - 15)) << 23) | (mant << 13);
    return v.f;
}

static inline uint16_t f32_to_fp16(float f) {
    union { uint32_t u; float f; } v;
    v.f = f;
    uint32_t x = v.u;
    uint16_t sign = (uint16_t)((x >> 16) & 0x8000u);
    int32_t exp = (int32_t)((x >> 23) & 0xFFu) - 127 + 15;
    uint32_t mant = x & 0x007FFFFFu;
    if (exp <= 0) {
        if (exp < -10) return sign;
        mant = (mant | 0x00800000u) >> (1 - exp);
        return (uint16_t)(sign | ((mant + 0x00001000u) >> 13));
    } else if (exp >= 31) {
        return (uint16_t)(sign | 0x7BFFu);
    }
    uint32_t rounded = mant + 0x00001000u;
    if (rounded & 0x00800000u) {
        rounded = 0;
        exp++;
        if (exp >= 31) return (uint16_t)(sign | 0x7BFFu);
    }
    return (uint16_t)(sign | ((uint32_t)exp << 10) | (rounded >> 13));
}

static inline float fast_sigmoid(float x) {
    if (x > 16.0f) return 1.0f;
    if (x < -16.0f) return 0.0f;
    return 1.0f / (1.0f + expf(-x));
}

static inline float fast_silu(float x) { return x * fast_sigmoid(x); }
static inline float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

/* Per-token symmetric INT8 activation quantization */
static float quantize_act_i8(const float *x, int n, int8_t *xq) {
    float amax = 1e-8f;
    for (int i = 0; i < n; i++) {
        float a = x[i] < 0.0f ? -x[i] : x[i];
        if (a > amax) amax = a;
    }
    float scale = amax / 127.0f;
    float inv_s = 127.0f / amax;
    for (int i = 0; i < n; i++) {
        float v = x[i] * inv_s;
        int q = (int)(v >= 0.0f ? (v + 0.5f) : (v - 0.5f));
        if (q > 127) q = 127;
        if (q < -127) q = -127;
        xq[i] = (int8_t)q;
    }
    return scale;
}

/* Native W4A8 MXFP4 Matrix-Vector Multiply (pure integer inner loop!) */
static void mxfp4_matvec(float *out, const float *x, int blk_off, int out_dim, int in_dim) {
    int8_t xq[CS_D_FF];
    float x_scale = quantize_act_i8(x, in_dim, xq);
    int n_blks_per_row = in_dim >> 5;

    int blk = blk_off;
    for (int r = 0; r < out_dim; r++) {
        float row_sum = 0.0f;
        for (int b = 0; b < n_blks_per_row; b++, blk++) {
            const uint8_t *p = cs_mxfp4_nib + (blk << 4);
            const int8_t *xb = xq + (b << 5);
            int32_t acc = 0;
            for (int k = 0; k < 16; k++) {
                uint8_t byte = p[k];
                acc += (int32_t)xb[k * 2]     * (int32_t)E2M1_X2[byte & 0x0Fu];
                acc += (int32_t)xb[k * 2 + 1] * (int32_t)E2M1_X2[byte >> 4];
            }
            row_sum += (float)acc * fast_exp2_i((int)cs_mxfp4_exp[blk] - 1);
        }
        out[r] = row_sum * x_scale;
    }
}

static void mxfp4_matvec_emb_proj_t(float *out, const float *x) {
    int8_t xq[CS_D_MODEL];
    float x_scale = quantize_act_i8(x, CS_D_MODEL, xq);
    for (int j = 0; j < CS_D_EMB; j++) out[j] = 0.0f;

    for (int r = 0; r < CS_D_MODEL; r++) {
        int blk = BLK_EMB_PROJ + r;
        float xr = (float)xq[r] * fast_exp2_i((int)cs_mxfp4_exp[blk] - 1);
        const uint8_t *p = cs_mxfp4_nib + (blk << 4);
        for (int k = 0; k < 16; k++) {
            uint8_t byte = p[k];
            out[k * 2]     += xr * (float)E2M1_X2[byte & 0x0Fu];
            out[k * 2 + 1] += xr * (float)E2M1_X2[byte >> 4];
        }
    }
    for (int j = 0; j < CS_D_EMB; j++) out[j] *= x_scale;
}

static void mxfp4_embed_lookup(float *out, int token_id) {
    if (token_id < 0 || token_id >= CS_VOCAB_SIZE) token_id = 0;
    int blk = BLK_EMB + token_id;
    float sc = fast_exp2_i((int)cs_mxfp4_exp[blk] - 1);
    const uint8_t *p = cs_mxfp4_nib + (blk << 4);
    for (int k = 0; k < 16; k++) {
        uint8_t byte = p[k];
        out[k * 2]     = (float)E2M1_X2[byte & 0x0Fu] * sc;
        out[k * 2 + 1] = (float)E2M1_X2[byte >> 4]    * sc;
    }
}

static void fp16_linear(float *out, const float *x, int w_off, int b_off, int out_dim, int in_dim) {
    for (int r = 0; r < out_dim; r++) {
        float acc = fp16_to_f32(cs_fp16_params[b_off + r]);
        const uint16_t *wr = cs_fp16_params + w_off + r * in_dim;
        for (int c = 0; c < in_dim; c++) acc += fp16_to_f32(wr[c]) * x[c];
        out[r] = acc;
    }
}

static void rmsnorm_fp16(float *out, const float *x, int w_off, int n) {
    float ss = 0.0f;
    for (int i = 0; i < n; i++) ss += x[i] * x[i];
    float inv_rms = 1.0f / sqrtf(ss / (float)n + 1e-6f);
    for (int i = 0; i < n; i++) out[i] = x[i] * inv_rms * fp16_to_f32(cs_fp16_params[w_off + i]);
}

static void l2_normalize(float *v, int n) {
    float ss = 0.0f;
    for (int i = 0; i < n; i++) ss += v[i] * v[i];
    float inv = 1.0f / sqrtf(ss + 1e-12f);
    for (int i = 0; i < n; i++) v[i] *= inv;
}

static const int L_WQ[4] = { BLK_L0_WQ, BLK_L1_WQ, BLK_L2_WQ, BLK_L3_WQ };
static const int L_WK[4] = { BLK_L0_WK, BLK_L1_WK, BLK_L2_WK, BLK_L3_WK };
static const int L_WV[4] = { BLK_L0_WV, BLK_L1_WV, BLK_L2_WV, BLK_L3_WV };
static const int L_WO[4] = { BLK_L0_WO, BLK_L1_WO, BLK_L2_WO, BLK_L3_WO };
static const int L_WG[4] = { BLK_L0_WG, BLK_L1_WG, BLK_L2_WG, BLK_L3_WG };
static const int L_WU[4] = { BLK_L0_WU, BLK_L1_WU, BLK_L2_WU, BLK_L3_WU };
static const int L_WD[4] = { BLK_L0_WD, BLK_L1_WD, BLK_L2_WD, BLK_L3_WD };

static const int KDA_CONV_W[3] = { FP16_L0_CONV_W, FP16_L1_CONV_W, FP16_L2_CONV_W };
static const int KDA_CONV_B[3] = { FP16_L0_CONV_B, FP16_L1_CONV_B, FP16_L2_CONV_B };
static const int KDA_ABG_W[3]  = { FP16_L0_ABG_W,  FP16_L1_ABG_W,  FP16_L2_ABG_W  };
static const int KDA_ABG_B[3]  = { FP16_L0_ABG_B,  FP16_L1_ABG_B,  FP16_L2_ABG_B  };

static const int P_NORM1[8] = { FP16_P0_NORM1, FP16_P1_NORM1, FP16_P2_NORM1, FP16_P3_NORM1, FP16_P4_NORM1, FP16_P5_NORM1, FP16_P6_NORM1, FP16_P7_NORM1 };
static const int P_NORM2[8] = { FP16_P0_NORM2, FP16_P1_NORM2, FP16_P2_NORM2, FP16_P3_NORM2, FP16_P4_NORM2, FP16_P5_NORM2, FP16_P6_NORM2, FP16_P7_NORM2 };
static const int P_QNORM[8] = { FP16_P0_QNORM, FP16_P1_QNORM, FP16_P2_QNORM, FP16_P3_QNORM, FP16_P4_QNORM, FP16_P5_QNORM, FP16_P6_QNORM, FP16_P7_QNORM };
static const int P_KNORM[8] = { FP16_P0_KNORM, FP16_P1_KNORM, FP16_P2_KNORM, FP16_P3_KNORM, FP16_P4_KNORM, FP16_P5_KNORM, FP16_P6_KNORM, FP16_P7_KNORM };
static const int P_LOOPB[8] = { FP16_P0_LOOPB, FP16_P1_LOOPB, FP16_P2_LOOPB, FP16_P3_LOOPB, FP16_P4_LOOPB, FP16_P5_LOOPB, FP16_P6_LOOPB, FP16_P7_LOOPB };
static const int P_ARESQ[8] = { FP16_P0_ARESQ, FP16_P1_ARESQ, FP16_P2_ARESQ, FP16_P3_ARESQ, FP16_P4_ARESQ, FP16_P5_ARESQ, FP16_P6_ARESQ, FP16_P7_ARESQ };
static const int P_MHC[8]   = { FP16_P0_MHC,   FP16_P1_MHC,   FP16_P2_MHC,   FP16_P3_MHC,   FP16_P4_MHC,   FP16_P5_MHC,   FP16_P6_MHC,   FP16_P7_MHC   };

void cs_init(CalcSeekState *st, float *kda_s_buf, uint32_t *gqa_kv_buf, int max_seq, uint32_t seed) {
    if (max_seq > CS_MAX_SEQ) max_seq = CS_MAX_SEQ;
    if (max_seq < 16) max_seq = 16;
    st->kda_s = kda_s_buf;
    st->gqa_kv = gqa_kv_buf;
    st->max_seq = max_seq;
    cs_reset(st, seed);
}

void cs_reset(CalcSeekState *st, uint32_t seed) {
    st->pos = 0;
    st->rng_state = seed ? seed : 0x12345678u;
    if (st->kda_s) u32_zero(st->kda_s, CS_KDA_S_BYTES);
    u32_zero(st->kda_conv, sizeof(st->kda_conv));
    u32_zero(st->logits, sizeof(st->logits));
    if (st->gqa_kv && st->max_seq > 0) {
        u32_zero(st->gqa_kv, CS_KV_BYTES(st->max_seq));
    }
}

void cs_step(CalcSeekState *st, int token_id) {
    float e[CS_D_EMB];
    float x[CS_D_MODEL];
    float s0[CS_D_MODEL], s1[CS_D_MODEL];
    float history[CS_N_LAYERS + 1][CS_D_MODEL];

    mxfp4_embed_lookup(e, token_id);
    mxfp4_matvec(x, e, BLK_EMB_PROJ, CS_D_MODEL, CS_D_EMB);

    memcpy(s0, x, sizeof(x));
    memcpy(s1, x, sizeof(x));
    memcpy(history[0], x, sizeof(x));

    int kda_idx = 0;
    int gqa_idx = 0;
    const float inv_sqrt_d = 0.125f;
    const int kv_stride = CS_N_KV_HEADS * CS_D_HEAD; /* 32 */
    const int max_seq = st->max_seq;

    for (int pass = 0; pass < CS_N_LAYERS; pass++) {
        int li = pass % CS_N_UNIQUE;
        int is_kda = (li < 3);

        /* 2a. mHC 2-stream mixing */
        float p_mix = fast_sigmoid(fp16_to_f32(cs_fp16_params[P_MHC[pass] + 0]));
        float in0 = fp16_to_f32(cs_fp16_params[P_MHC[pass] + 1]);
        float in1 = fp16_to_f32(cs_fp16_params[P_MHC[pass] + 2]);
        float max_in = in0 > in1 ? in0 : in1;
        float e0 = expf(in0 - max_in), e1 = expf(in1 - max_in);
        float w_in0 = e0 / (e0 + e1), w_in1 = e1 / (e0 + e1);

        float h_stream[CS_D_MODEL];
        for (int c = 0; c < CS_D_MODEL; c++) {
            float ns0 = p_mix * s0[c] + (1.0f - p_mix) * s1[c];
            float ns1 = (1.0f - p_mix) * s0[c] + p_mix * s1[c];
            s0[c] = ns0;
            s1[c] = ns1;
            h_stream[c] = w_in0 * ns0 + w_in1 * ns1;
        }

        /* 2b. AttnRes over depth history[0..pass] */
        int n_hist = pass + 1;
        float ares_q[CS_D_MODEL];
        for (int c = 0; c < CS_D_MODEL; c++) ares_q[c] = fp16_to_f32(cs_fp16_params[P_ARESQ[pass] + c]);

        float scores[CS_N_LAYERS + 1];
        float max_sc = -1e30f;
        for (int k = 0; k < n_hist; k++) {
            float dot = 0.0f;
            for (int c = 0; c < CS_D_MODEL; c++) dot += history[k][c] * ares_q[c];
            scores[k] = dot * inv_sqrt_d;
            if (scores[k] > max_sc) max_sc = scores[k];
        }
        float sum_w = 0.0f;
        for (int k = 0; k < n_hist; k++) {
            scores[k] = expf(scores[k] - max_sc);
            sum_w += scores[k];
        }
        float inv_sw = 1.0f / sum_w;

        float h_in[CS_D_MODEL];
        for (int c = 0; c < CS_D_MODEL; c++) {
            float acc = 0.0f;
            for (int k = 0; k < n_hist; k++) acc += (scores[k] * inv_sw) * history[k][c];
            h_in[c] = 0.5f * h_stream[c] + 0.5f * acc + fp16_to_f32(cs_fp16_params[P_LOOPB[pass] + c]);
        }

        /* 2c. Attention Sub-block */
        float h_norm1[CS_D_MODEL];
        rmsnorm_fp16(h_norm1, h_in, P_NORM1[pass], CS_D_MODEL);
        float attn_out[CS_D_MODEL];

        if (is_kda) {
            float h_conv[CS_D_MODEL];
            int cw = KDA_CONV_W[li];
            int cb = KDA_CONV_B[li];
            for (int c = 0; c < CS_D_MODEL; c++) {
                float val = h_norm1[c]                  * fp16_to_f32(cs_fp16_params[cw + 0 * CS_D_MODEL + c])
                          + st->kda_conv[kda_idx][0][c] * fp16_to_f32(cs_fp16_params[cw + 1 * CS_D_MODEL + c])
                          + st->kda_conv[kda_idx][1][c] * fp16_to_f32(cs_fp16_params[cw + 2 * CS_D_MODEL + c])
                          + st->kda_conv[kda_idx][2][c] * fp16_to_f32(cs_fp16_params[cw + 3 * CS_D_MODEL + c])
                          + fp16_to_f32(cs_fp16_params[cb + c]);
                h_conv[c] = fast_silu(val);
            }
            /* 32-bit safe ring shift */
            u32_copy(st->kda_conv[kda_idx][2], st->kda_conv[kda_idx][1], sizeof(h_norm1));
            u32_copy(st->kda_conv[kda_idx][1], st->kda_conv[kda_idx][0], sizeof(h_norm1));
            u32_copy(st->kda_conv[kda_idx][0], h_norm1, sizeof(h_norm1));

            float q[CS_D_MODEL], k_kv[CS_N_KV_HEADS * CS_D_HEAD], v_kv[CS_N_KV_HEADS * CS_D_HEAD];
            mxfp4_matvec(q,    h_conv,  L_WQ[li], CS_D_MODEL, CS_D_MODEL);
            mxfp4_matvec(k_kv, h_conv,  L_WK[li], kv_stride, CS_D_MODEL);
            mxfp4_matvec(v_kv, h_norm1, L_WV[li], kv_stride, CS_D_MODEL);

            for (int h = 0; h < CS_N_Q_HEADS; h++) {
                rmsnorm_fp16(q + h * CS_D_HEAD, q + h * CS_D_HEAD, P_QNORM[pass], CS_D_HEAD);
                l2_normalize(q + h * CS_D_HEAD, CS_D_HEAD);
            }
            for (int kh = 0; kh < CS_N_KV_HEADS; kh++) {
                rmsnorm_fp16(k_kv + kh * CS_D_HEAD, k_kv + kh * CS_D_HEAD, P_KNORM[pass], CS_D_HEAD);
                l2_normalize(k_kv + kh * CS_D_HEAD, CS_D_HEAD);
            }

            float abg[CS_N_Q_HEADS * 3];
            fp16_linear(abg, h_norm1, KDA_ABG_W[li], KDA_ABG_B[li], CS_N_Q_HEADS * 3, CS_D_MODEL);

            float y_cat[CS_D_MODEL];
            for (int h = 0; h < CS_N_Q_HEADS; h++) {
                int kh = h >> 1;
                const float *qh = q + h * CS_D_HEAD;
                const float *khv = k_kv + kh * CS_D_HEAD;
                const float *vhv = v_kv + kh * CS_D_HEAD;
                float alpha = fast_sigmoid(abg[h * 3 + 0]);
                if (alpha < 1e-4f) alpha = 1e-4f;
                float beta  = fast_sigmoid(abg[h * 3 + 1]);
                float gate  = fast_sigmoid(abg[h * 3 + 2]);

                float *S = st->kda_s + ((size_t)(kda_idx * CS_N_Q_HEADS + h) * CS_D_HEAD * CS_D_HEAD);
                float pred[CS_D_HEAD];
                for (int j = 0; j < CS_D_HEAD; j++) pred[j] = 0.0f;

                for (int i = 0; i < CS_D_HEAD; i++) {
                    float ki = khv[i];
                    float *Si = S + i * CS_D_HEAD;
                    for (int j = 0; j < CS_D_HEAD; j++) {
                        float sij = Si[j] * alpha;
                        Si[j] = sij;
                        pred[j] += ki * sij;
                    }
                }
                float delta_v[CS_D_HEAD];
                for (int j = 0; j < CS_D_HEAD; j++) delta_v[j] = beta * (vhv[j] - pred[j]);

                float o_h[CS_D_HEAD];
                for (int j = 0; j < CS_D_HEAD; j++) o_h[j] = 0.0f;

                for (int i = 0; i < CS_D_HEAD; i++) {
                    float ki = khv[i], qi = qh[i];
                    float *Si = S + i * CS_D_HEAD;
                    for (int j = 0; j < CS_D_HEAD; j++) {
                        float sij = Si[j] + ki * delta_v[j];
                        Si[j] = sij;
                        o_h[j] += qi * sij;
                    }
                }
                for (int j = 0; j < CS_D_HEAD; j++) y_cat[h * CS_D_HEAD + j] = o_h[j] * gate;
            }
            mxfp4_matvec(attn_out, y_cat, L_WO[li], CS_D_MODEL, CS_D_MODEL);
            kda_idx++;
        } else {
            /* Gated GQA with 32-bit packed FP16 (K<<16 | V) cache */
            float q[CS_D_MODEL], k_kv[CS_N_KV_HEADS * CS_D_HEAD], v_kv[CS_N_KV_HEADS * CS_D_HEAD];
            mxfp4_matvec(q,    h_norm1, L_WQ[li], CS_D_MODEL, CS_D_MODEL);
            mxfp4_matvec(k_kv, h_norm1, L_WK[li], kv_stride, CS_D_MODEL);
            mxfp4_matvec(v_kv, h_norm1, L_WV[li], kv_stride, CS_D_MODEL);

            for (int h = 0; h < CS_N_Q_HEADS; h++) {
                rmsnorm_fp16(q + h * CS_D_HEAD, q + h * CS_D_HEAD, P_QNORM[pass], CS_D_HEAD);
            }
            for (int kh = 0; kh < CS_N_KV_HEADS; kh++) {
                rmsnorm_fp16(k_kv + kh * CS_D_HEAD, k_kv + kh * CS_D_HEAD, P_KNORM[pass], CS_D_HEAD);
            }

            uint32_t *layer_kv = st->gqa_kv + (size_t)gqa_idx * (size_t)max_seq * (size_t)kv_stride;
            int cur_pos = st->pos;
            if (cur_pos >= max_seq) {
                cur_pos = max_seq - 1;
                /* 32-bit safe forward shift */
                u32_copy(layer_kv, layer_kv + kv_stride, (size_t)(max_seq - 1) * (size_t)kv_stride * sizeof(uint32_t));
            }
            uint32_t *dst_kv = layer_kv + (size_t)cur_pos * (size_t)kv_stride;
            for (int i = 0; i < kv_stride; i++) {
                dst_kv[i] = ((uint32_t)f32_to_fp16(k_kv[i]) << 16) | (uint32_t)f32_to_fp16(v_kv[i]);
            }
            int seq_len = cur_pos + 1;

            float g_logits[CS_N_Q_HEADS];
            fp16_linear(g_logits, h_norm1, FP16_L3_GATE_W, FP16_L3_GATE_B, CS_N_Q_HEADS, CS_D_MODEL);

            float y_cat[CS_D_MODEL];
            float attn_scores[CS_MAX_SEQ];
            const float inv_sqrt_dh = 0.25f;

            for (int h = 0; h < CS_N_Q_HEADS; h++) {
                int kh = h >> 1;
                const float *qh = q + h * CS_D_HEAD;
                float max_a = -1e30f;
                for (int t = 0; t < seq_len; t++) {
                    const uint32_t *kvt = layer_kv + (size_t)t * (size_t)kv_stride + kh * CS_D_HEAD;
                    float dot = 0.0f;
                    for (int d = 0; d < CS_D_HEAD; d++) {
                        dot += qh[d] * fp16_to_f32((uint16_t)(kvt[d] >> 16));
                    }
                    float sc = dot * inv_sqrt_dh;
                    attn_scores[t] = sc;
                    if (sc > max_a) max_a = sc;
                }
                float sum_a = 0.0f;
                for (int t = 0; t < seq_len; t++) {
                    attn_scores[t] = expf(attn_scores[t] - max_a);
                    sum_a += attn_scores[t];
                }
                float inv_sa = 1.0f / sum_a;
                float gate = fast_sigmoid(g_logits[h]);

                float *oh = y_cat + h * CS_D_HEAD;
                for (int d = 0; d < CS_D_HEAD; d++) oh[d] = 0.0f;
                for (int t = 0; t < seq_len; t++) {
                    float wt = attn_scores[t] * inv_sa;
                    const uint32_t *kvt = layer_kv + (size_t)t * (size_t)kv_stride + kh * CS_D_HEAD;
                    for (int d = 0; d < CS_D_HEAD; d++) {
                        oh[d] += wt * fp16_to_f32((uint16_t)(kvt[d] & 0xFFFFu));
                    }
                }
                for (int d = 0; d < CS_D_HEAD; d++) oh[d] *= gate;
            }
            mxfp4_matvec(attn_out, y_cat, L_WO[li], CS_D_MODEL, CS_D_MODEL);
            gqa_idx++;
        }

        /* 2d. Clamped SwiGLU FFN */
        float h_mid[CS_D_MODEL], h_norm2[CS_D_MODEL];
        for (int c = 0; c < CS_D_MODEL; c++) h_mid[c] = h_in[c] + attn_out[c];
        rmsnorm_fp16(h_norm2, h_mid, P_NORM2[pass], CS_D_MODEL);

        float fg[CS_D_FF], fu[CS_D_FF], ffn_out[CS_D_MODEL];
        mxfp4_matvec(fg, h_norm2, L_WG[li], CS_D_FF, CS_D_MODEL);
        mxfp4_matvec(fu, h_norm2, L_WU[li], CS_D_FF, CS_D_MODEL);
        for (int j = 0; j < CS_D_FF; j++) {
            float g_c = fast_silu(clampf(fg[j], -6.0f, 6.0f));
            float u_c = clampf(fu[j], -6.0f, 6.0f);
            fg[j] = g_c * u_c;
        }
        mxfp4_matvec(ffn_out, fg, L_WD[li], CS_D_MODEL, CS_D_FF);

        /* 2e. mHC Writeback */
        float wout0 = fast_sigmoid(fp16_to_f32(cs_fp16_params[P_MHC[pass] + 3])) * 2.0f;
        float wout1 = fast_sigmoid(fp16_to_f32(cs_fp16_params[P_MHC[pass] + 4])) * 2.0f;
        for (int c = 0; c < CS_D_MODEL; c++) {
            float delta = attn_out[c] + ffn_out[c];
            s0[c] += wout0 * delta;
            s1[c] += wout1 * delta;
            history[pass + 1][c] = 0.5f * (s0[c] + s1[c]);
        }
    }

    float out_vec[CS_D_MODEL], out_norm[CS_D_MODEL], h_emb[CS_D_EMB];
    for (int c = 0; c < CS_D_MODEL; c++) out_vec[c] = 0.5f * (s0[c] + s1[c]);
    rmsnorm_fp16(out_norm, out_vec, FP16_FINAL_NORM, CS_D_MODEL);
    mxfp4_matvec_emb_proj_t(h_emb, out_norm);
    mxfp4_matvec(st->logits, h_emb, BLK_EMB, CS_VOCAB_SIZE, CS_D_EMB);

    if (st->pos < max_seq) st->pos++;
}

int cs_argmax(const CalcSeekState *st) {
    int best = 0;
    float best_v = st->logits[0];
    for (int i = 1; i < CS_VOCAB_SIZE; i++) {
        if (st->logits[i] > best_v) { best_v = st->logits[i]; best = i; }
    }
    return best;
}

static uint32_t xorshift32(uint32_t *state) {
    uint32_t x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *state = x;
    return x;
}

int cs_sample(
    CalcSeekState *st,
    const int *recent_reply,
    int n_recent,
    float temperature,
    float top_p,
    float rep_penalty
) {
    float l[CS_VOCAB_SIZE];
    u32_copy(l, st->logits, sizeof(l));

    l[CS_TOK_PAD] = -1e30f;
    l[CS_TOK_BOS] = -1e30f;
    l[5]          = -1e30f;

    if (rep_penalty > 1.0f && recent_reply && n_recent > 0) {
        int start = n_recent > 24 ? n_recent - 24 : 0;
        uint8_t seen[CS_VOCAB_SIZE];
        memset(seen, 0, sizeof(seen));
        for (int i = start; i < n_recent; i++) {
            int tid = recent_reply[i];
            if (tid >= 0 && tid < CS_VOCAB_SIZE && !seen[tid]) {
                seen[tid] = 1;
                l[tid] = (l[tid] > 0.0f) ? (l[tid] / rep_penalty) : (l[tid] * rep_penalty);
            }
        }
    }

    if (temperature < 1e-3f) {
        int best = 0;
        for (int i = 1; i < CS_VOCAB_SIZE; i++) if (l[i] > l[best]) best = i;
        return best;
    }

    float max_l = -1e30f;
    float inv_t = 1.0f / temperature;
    for (int i = 0; i < CS_VOCAB_SIZE; i++) {
        l[i] *= inv_t;
        if (l[i] > max_l) max_l = l[i];
    }
    float sum_p = 0.0f;
    for (int i = 0; i < CS_VOCAB_SIZE; i++) {
        l[i] = expf(l[i] - max_l);
        sum_p += l[i];
    }
    float inv_sp = 1.0f / sum_p;
    for (int i = 0; i < CS_VOCAB_SIZE; i++) l[i] *= inv_sp;

    int top_idx[32];
    float top_val[32];
    int n_top = 0;
    for (int i = 0; i < CS_VOCAB_SIZE; i++) {
        float p = l[i];
        if (n_top < 32 || p > top_val[n_top - 1]) {
            int pos = n_top < 32 ? n_top++ : 31;
            while (pos > 0 && p > top_val[pos - 1]) {
                top_val[pos] = top_val[pos - 1];
                top_idx[pos] = top_idx[pos - 1];
                pos--;
            }
            top_val[pos] = p;
            top_idx[pos] = i;
        }
    }

    float cum = 0.0f;
    int keep = 0;
    for (int i = 0; i < n_top; i++) {
        keep = i + 1;
        cum += top_val[i];
        if (cum >= top_p) break;
    }

    uint32_t rng = st->rng_state;
    float r = ((float)(xorshift32(&rng) & 0xFFFFFFu) / 16777216.0f) * cum;
    st->rng_state = rng;
    float acc = 0.0f;
    for (int i = 0; i < keep; i++) {
        acc += top_val[i];
        if (r <= acc) return top_idx[i];
    }
    return top_idx[keep - 1];
}

/* --- Exact ByteLevel BPE-768 Tokenizer (ASCII) --- */
static int is_ascii_alpha(char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
static int is_ascii_digit(char c) { return (c >= '0' && c <= '9'); }
static int is_ascii_space(char c) { return c == ' ' || c == '\t' || c == '\n' || c == '\r'; }

static int bpe_encode_chunk(const char *s, int len, int *out_ids, int max_ids) {
    int ids[128];
    int n = 0;
    for (int i = 0; i < len && n < 128; i++) {
        unsigned char c = (unsigned char)s[i];
        if (c < 128 && cs_byte_to_tok[c] >= 0) ids[n++] = cs_byte_to_tok[c];
    }
    while (n >= 2) {
        int best_rank = CS_N_MERGES;
        int best_pos = -1;
        int best_merged = -1;
        for (int i = 0; i < n - 1; i++) {
            int a = ids[i], b = ids[i + 1];
            for (int r = 0; r < best_rank; r++) {
                if ((int)cs_bpe_merges[r * 3] == a && (int)cs_bpe_merges[r * 3 + 1] == b) {
                    best_rank = r;
                    best_pos = i;
                    best_merged = (int)cs_bpe_merges[r * 3 + 2];
                    break;
                }
            }
        }
        if (best_pos < 0) break;
        ids[best_pos] = best_merged;
        for (int i = best_pos + 1; i < n - 1; i++) ids[i] = ids[i + 1];
        n--;
    }
    int wrote = n < max_ids ? n : max_ids;
    for (int i = 0; i < wrote; i++) out_ids[i] = ids[i];
    return wrote;
}

int cs_bpe_encode(const char *text, int *out_ids, int max_ids) {
    int n_out = 0;
    int len = (int)strlen(text);
    int i = 0;
    while (i < len && n_out < max_ids) {
        if (text[i] == '<' && i + 4 < len && text[i + 1] == '|') {
            if (strncmp(text + i, "<|u|>", 5) == 0) { out_ids[n_out++] = CS_TOK_USER; i += 5; continue; }
            if (strncmp(text + i, "<|a|>", 5) == 0) { out_ids[n_out++] = CS_TOK_ASST; i += 5; continue; }
            if (strncmp(text + i, "<|e|>", 5) == 0) { out_ids[n_out++] = CS_TOK_EOS;  i += 5; continue; }
        }
        if (text[i] == '\'' && i + 1 < len) {
            char c1 = text[i + 1];
            char c2 = (i + 2 < len) ? text[i + 2] : 0;
            int clen = 0;
            if (c1 == 's' || c1 == 't' || c1 == 'm' || c1 == 'd') clen = 2;
            else if ((c1 == 'r' && c2 == 'e') || (c1 == 'v' && c2 == 'e') || (c1 == 'l' && c2 == 'l')) clen = 3;
            if (clen > 0) {
                n_out += bpe_encode_chunk(text + i, clen, out_ids + n_out, max_ids - n_out);
                i += clen;
                continue;
            }
        }
        int start = i;
        if (text[i] == ' ' && i + 1 < len && !is_ascii_space(text[i + 1])) i++;
        if (i < len && is_ascii_alpha(text[i])) {
            while (i < len && is_ascii_alpha(text[i])) i++;
        } else if (i < len && is_ascii_digit(text[i])) {
            while (i < len && is_ascii_digit(text[i])) i++;
        } else if (i < len && !is_ascii_space(text[i])) {
            while (i < len && !is_ascii_alpha(text[i]) && !is_ascii_digit(text[i]) && !is_ascii_space(text[i])) {
                if (i > start && text[i] == '<' && i + 1 < len && text[i + 1] == '|') break;
                i++;
            }
        } else {
            while (i < len && is_ascii_space(text[i])) i++;
            if (i < len && i - start > 1 && text[i - 1] == ' ') i--;
        }
        n_out += bpe_encode_chunk(text + start, i - start, out_ids + n_out, max_ids - n_out);
    }
    return n_out;
}

int cs_tok_str(int token_id, char *out_buf, int buf_size) {
    if (token_id < 0 || token_id >= CS_VOCAB_SIZE || buf_size <= 0) return 0;
    int len = (int)cs_vocab_len[token_id];
    int off = (int)cs_vocab_off[token_id];
    if (len >= buf_size) len = buf_size - 1;
    memcpy(out_buf, cs_vocab_blob + off, (size_t)len);
    out_buf[len] = '\0';
    return len;
}
