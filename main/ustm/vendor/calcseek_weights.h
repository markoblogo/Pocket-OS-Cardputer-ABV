#ifndef CALCSEEK_WEIGHTS_H
#define CALCSEEK_WEIGHTS_H
#include <stdint.h>

#define CS_VOCAB_SIZE   768
#define CS_D_EMB        32
#define CS_D_MODEL      64
#define CS_N_UNIQUE     4
#define CS_N_LOOPS      2
#define CS_N_LAYERS     8
#define CS_N_Q_HEADS    4
#define CS_N_KV_HEADS   2
#define CS_D_HEAD       16
#define CS_D_FF         96
#define CS_MAX_SEQ      128
#define CS_N_MERGES     667
#define CS_TOK_PAD      0
#define CS_TOK_BOS      1
#define CS_TOK_EOS      2
#define CS_TOK_USER     3
#define CS_TOK_ASST     4

/* MXFP4 block offsets (each block = 32 weights = 16 nibble bytes + 1 exp byte) */
#define BLK_EMB             0  /* 768x32 */
#define BLK_EMB_PROJ      768  /* 64x32 */
#define BLK_L0_WQ         832  /* 64x64 */
#define BLK_L0_WK         960  /* 32x64 */
#define BLK_L0_WV        1024  /* 32x64 */
#define BLK_L0_WO        1088  /* 64x64 */
#define BLK_L0_WG        1216  /* 96x64 */
#define BLK_L0_WU        1408  /* 96x64 */
#define BLK_L0_WD        1600  /* 64x96 */
#define BLK_L1_WQ        1792  /* 64x64 */
#define BLK_L1_WK        1920  /* 32x64 */
#define BLK_L1_WV        1984  /* 32x64 */
#define BLK_L1_WO        2048  /* 64x64 */
#define BLK_L1_WG        2176  /* 96x64 */
#define BLK_L1_WU        2368  /* 96x64 */
#define BLK_L1_WD        2560  /* 64x96 */
#define BLK_L2_WQ        2752  /* 64x64 */
#define BLK_L2_WK        2880  /* 32x64 */
#define BLK_L2_WV        2944  /* 32x64 */
#define BLK_L2_WO        3008  /* 64x64 */
#define BLK_L2_WG        3136  /* 96x64 */
#define BLK_L2_WU        3328  /* 96x64 */
#define BLK_L2_WD        3520  /* 64x96 */
#define BLK_L3_WQ        3712  /* 64x64 */
#define BLK_L3_WK        3840  /* 32x64 */
#define BLK_L3_WV        3904  /* 32x64 */
#define BLK_L3_WO        3968  /* 64x64 */
#define BLK_L3_WG        4096  /* 96x64 */
#define BLK_L3_WU        4288  /* 96x64 */
#define BLK_L3_WD        4480  /* 64x96 */

/* FP16 parameter offsets inside cs_fp16_params[] */
#define FP16_L0_CONV_W      0
#define FP16_L0_CONV_B    256
#define FP16_L0_ABG_W     320
#define FP16_L0_ABG_B    1088
#define FP16_L1_CONV_W   1100
#define FP16_L1_CONV_B   1356
#define FP16_L1_ABG_W    1420
#define FP16_L1_ABG_B    2188
#define FP16_L2_CONV_W   2200
#define FP16_L2_CONV_B   2456
#define FP16_L2_ABG_W    2520
#define FP16_L2_ABG_B    3288
#define FP16_L3_GATE_W   3300
#define FP16_L3_GATE_B   3556
#define FP16_P0_NORM1    3560
#define FP16_P0_NORM2    3624
#define FP16_P0_QNORM    3688
#define FP16_P0_KNORM    3704
#define FP16_P0_LOOPB    3720
#define FP16_P0_ARESQ    3784
#define FP16_P0_MHC      3848
#define FP16_P1_NORM1    3853
#define FP16_P1_NORM2    3917
#define FP16_P1_QNORM    3981
#define FP16_P1_KNORM    3997
#define FP16_P1_LOOPB    4013
#define FP16_P1_ARESQ    4077
#define FP16_P1_MHC      4141
#define FP16_P2_NORM1    4146
#define FP16_P2_NORM2    4210
#define FP16_P2_QNORM    4274
#define FP16_P2_KNORM    4290
#define FP16_P2_LOOPB    4306
#define FP16_P2_ARESQ    4370
#define FP16_P2_MHC      4434
#define FP16_P3_NORM1    4439
#define FP16_P3_NORM2    4503
#define FP16_P3_QNORM    4567
#define FP16_P3_KNORM    4583
#define FP16_P3_LOOPB    4599
#define FP16_P3_ARESQ    4663
#define FP16_P3_MHC      4727
#define FP16_P4_NORM1    4732
#define FP16_P4_NORM2    4796
#define FP16_P4_QNORM    4860
#define FP16_P4_KNORM    4876
#define FP16_P4_LOOPB    4892
#define FP16_P4_ARESQ    4956
#define FP16_P4_MHC      5020
#define FP16_P5_NORM1    5025
#define FP16_P5_NORM2    5089
#define FP16_P5_QNORM    5153
#define FP16_P5_KNORM    5169
#define FP16_P5_LOOPB    5185
#define FP16_P5_ARESQ    5249
#define FP16_P5_MHC      5313
#define FP16_P6_NORM1    5318
#define FP16_P6_NORM2    5382
#define FP16_P6_QNORM    5446
#define FP16_P6_KNORM    5462
#define FP16_P6_LOOPB    5478
#define FP16_P6_ARESQ    5542
#define FP16_P6_MHC      5606
#define FP16_P7_NORM1    5611
#define FP16_P7_NORM2    5675
#define FP16_P7_QNORM    5739
#define FP16_P7_KNORM    5755
#define FP16_P7_LOOPB    5771
#define FP16_P7_ARESQ    5835
#define FP16_P7_MHC      5899
#define FP16_FINAL_NORM  5904

extern const uint8_t  cs_mxfp4_nib[74752];
extern const int8_t   cs_mxfp4_exp[4672];
extern const uint16_t cs_fp16_params[5968];
extern const uint8_t  cs_vocab_blob[2681];
extern const uint16_t cs_vocab_off[768];
extern const uint8_t  cs_vocab_len[768];
extern const int16_t  cs_byte_to_tok[128];
extern const uint16_t cs_bpe_merges[2001];

#endif
