#include "sleep_timer.h"
#include <cassert>
#include <cstdio>

int main() {
    SleepTimer timer;
    assert(!timer.expire(0));
    for (unsigned i=1;i<=4;++i) {
        timer.step(true,123);
        assert(timer.minutes==i*15 && timer.seconds(123)==i*900);
    }
    timer.step(true,500);
    assert(!timer.minutes && !timer.expire(9000000));
    timer.step(false,500);
    assert(timer.minutes==60);
    timer.set(1,UINT32_MAX-499);
    assert(timer.seconds(500)==59);
    assert(!timer.expire(59499));
    assert(timer.expire(59500) && !timer.expire(59501));
    timer.set(15,100);
    timer.set(30,1000);
    assert(!timer.expire(900100) && timer.expire(1802222));
    puts("Sleep timer: presets, cancellation, rearm, rollover and one-shot expiry PASS");
}
