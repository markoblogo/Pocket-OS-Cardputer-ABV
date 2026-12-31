#pragma once
#include <cstring>
#include <memory>
#include <new>
extern "C" {
#include "vendor/calcseek_engine.h"
}

namespace pocket_ai {
// Keep each allocation small enough for fragmented internal SRAM.
class Session {
    CalcSeekState state{};
    std::unique_ptr<float[]> kda{new(std::nothrow) float[CS_KDA_S_BYTES / sizeof(float)]};
    std::unique_ptr<uint32_t[]> kv{new(std::nothrow) uint32_t[CS_KV_BYTES(64) / sizeof(uint32_t)]};
    int ids[34]{};
    int count = 0, pos = 0, generated = 0;
    int pending = 0;

public:
    char input[33]{}, question[33]{}, answer[193]{};
    bool busy = false, limited = false;

    bool ready() const { return kda && kv; }

    void key(char c) {
        if (busy) {
            if (c == '\n') busy = false;
            return;
        }
        size_t n = strlen(input);
        if (c == '\b' && n) input[n-1] = 0;
        if (c >= ' ' && c <= '~' && n < sizeof(input)-1) {
            input[n] = c;
            input[n+1] = 0;
        }
        if (c != '\n' || !ready() || !input[strspn(input," ")]) return;
        strcpy(question, input);
        input[0] = answer[0] = 0;
        cs_init(&state, kda.get(), kv.get(), 64, 42);
        ids[0] = CS_TOK_USER;
        count = 1 + cs_bpe_encode(question, ids+1, 32);
        ids[count++] = CS_TOK_ASST;
        generated = pos = 0;
        limited = false;
        busy = true;
    }

    // One forward pass per main-loop iteration so GO stays responsive.
    void tick() {
        if (!busy) return;
        cs_step(&state, pos < count ? ids[pos++] : pending);
        if (pos < count) return;
        pending = cs_argmax(&state);
        if (pending <= CS_TOK_ASST) {
            busy = false;
            return;
        }
        char token[64];
        int len = cs_tok_str(pending, token, sizeof(token));
        size_t n = strlen(answer);
        if (len <= 0 || n + len >= sizeof(answer)) {
            limited = true;
        } else {
            for (int i=0; i<len; ++i)
                answer[n+i] = token[i] >= ' ' && token[i] <= '~' ? token[i] : ' ';
            answer[n+len] = 0;
            limited = ++generated >= 32;
        }
        busy = !limited;
    }
};
}
