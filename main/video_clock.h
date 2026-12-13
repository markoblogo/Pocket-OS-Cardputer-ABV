#pragma once
#include <cstdint>
#include <algorithm>

namespace video {
// Two JPEG slots, three PCM slots. The mixer retains at most two PCM pointers.
// Sent packets leave the queue in sample order, one per 2000 samples.
struct Clock {
    uint32_t loaded=0, sent=0, nextDraw=0, dropped=0, empty=0;
    bool starved=false;
    uint32_t observe(unsigned depth, uint32_t total, bool intentional=false) {
        const auto active=sent-std::min<uint32_t>(sent, depth);
        if (!depth && sent && sent<total && !intentional && !starved) ++empty;
        starved=!depth;
        if (active>nextDraw) {
            dropped+=active-nextDraw;
            nextDraw=active;
        }
        return active;
    }
    bool canRead(uint32_t active, uint32_t total) const {
        return loaded<total && loaded-nextDraw<2 && loaded-active<3;
    }
};
}
