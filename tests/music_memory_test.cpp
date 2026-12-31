#include "music_memory.h"
#include <cassert>

int main() {
    using namespace music_memory;
    assert(choose({}, 64000, 31744).ms == 400);
    assert(choose({}, 48000, 31744).ms == 180);
    assert(choose({}, 32000, 8192).ms == 120);
    assert(choose({}, 64000, 4607).ms == 0);
    assert(choose({}, 24000, 31744).ms == 0);
    assert(choose({16384,2304,7552,7552},8192,512).ms == 400);
    assert(choose({16384,2304,7552,7552},8191,512).ms == 0);
    for (auto profile : {normal, compact, small}) {
        for (int hz : {8000,11025,12000,16000,22050,24000,32000,44100,48000}) {
            int samples = hz >= 32000 ? 1152 : 576;
            assert(profile.target()-1 + samples*16000/hz <= int(profile.pcm()));
        }
    }
}
