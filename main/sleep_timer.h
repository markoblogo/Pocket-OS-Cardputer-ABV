#pragma once
#include <cstdint>

// One session timer, independent of the alarm clock and display timeout.
struct SleepTimer {
    uint32_t started = 0;
    unsigned minutes = 0;

    void set(unsigned preset, uint32_t now) {
        minutes = preset;
        started = now;
    }

    void step(bool forward, uint32_t now) {
        const unsigned level = minutes / 15;
        set(((level + (forward ? 1 : 4)) % 5) * 15, now);
    }

    unsigned seconds(uint32_t now) const {
        const uint32_t elapsed = now - started;
        const uint32_t duration = minutes * 60000u;
        return elapsed >= duration ? 0 : (duration - elapsed + 999u) / 1000u;
    }

    bool expire(uint32_t now) {
        if (!minutes || seconds(now)) return false;
        minutes = 0;
        return true;
    }
};
