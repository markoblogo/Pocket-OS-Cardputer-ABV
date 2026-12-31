#include "flashlight.h"
#include <cassert>

int main() {
    Flashlight f;
    using Mode = Flashlight::Mode;
    assert(f.mode == Mode::White && f.lit && !f.tick(60000));
    f.cycle(true, 60000);
    assert(f.mode == Mode::BlinkWhite && f.lit);
    assert(!f.tick(60499));
    assert(f.tick(60500) && !f.lit);
    assert(f.tick(61000) && f.lit);
    f.cycle(true, 61000);
    assert(f.mode == Mode::BlinkRed && f.lit);
    assert(f.tick(65000) && !f.lit && !f.tick(65001));
    f.cycle(true, 65010);
    assert(f.mode == Mode::White && f.lit && !f.tick(72000));
    f.cycle(false, UINT32_MAX-249);
    assert(f.mode == Mode::BlinkRed && !f.tick(249));
    assert(f.tick(250) && !f.lit);
    f.select(Mode::White, 300);
    assert(f.lit && !f.tick(1000));
}
