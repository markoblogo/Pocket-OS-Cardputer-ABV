#pragma once
#include <cstdint>

struct Flashlight {
    enum class Mode { White, BlinkWhite, BlinkRed };
    Mode mode = Mode::White;
    bool lit = true;
    uint32_t changed = 0;

    void select(Mode next, uint32_t now) {
        mode = next;
        lit = true;
        changed = now;
    }

    void cycle(bool forward, uint32_t now) {
        select(static_cast<Mode>((static_cast<int>(mode) + (forward ? 1 : 2)) % 3), now);
    }

    bool tick(uint32_t now) {
        if (mode == Mode::White || now - changed < 500) return false;
        // Never catch up with rapid flashes after a delayed frame.
        changed = now;
        lit = !lit;
        return true;
    }
};
