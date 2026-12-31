#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>

namespace music_memory {
struct Profile {
    size_t input;
    int ms;
    // At 16 kHz, Layer III outputs at most 1152 mono samples per frame
    // (576 at 8 kHz, 1152 at 32 kHz or above).
    constexpr int target() const { return 16 * ms; }
    constexpr size_t pcm() const { return target() + 1152; }
};
constexpr Profile normal{16384, 400}, compact{8192, 180}, small{4096, 120};
struct Capacity { size_t input, frame, current, next; };
inline bool fits(Profile profile, Capacity cap, size_t free, size_t largest) {
    size_t total = 8192; // FAT, speaker and UI reserve
    const auto need = [&](size_t have, size_t want, size_t width) {
        if (have >= want) return true;
        total += want * width;
        return want * width <= largest;
    };
    return need(cap.input, profile.input, 1) && need(cap.frame, 2304, 2)
        && need(cap.current, profile.pcm(), 2) && need(cap.next, profile.pcm(), 2)
        && free >= total;
}
inline Profile choose(Capacity cap, size_t free, size_t largest) {
    for (auto profile : {normal, compact, small})
        if (fits(profile, cap, free, largest)) return profile;
    return {};
}
}
