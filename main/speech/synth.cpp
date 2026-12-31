#include "synth.h"
#include <math.h>
#include <string.h>

namespace speech {
namespace {
#include "english.inc"

constexpr int stress = 64;
constexpr int maxWord = 64;
constexpr int rate = 16000;
constexpr float pi = 3.14159265f;
using Sink = bool (*)(const int16_t*, size_t, void*);

bool alpha(char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
bool digit(char c) { return c >= '0' && c <= '9'; }
char lower(char c) { return c >= 'A' && c <= 'Z' ? char(c + 32) : c; }
Phone phone(int p) { return Phone(p & 63); }
bool vowel(Phone p) { return p >= AA && p <= AX; }

const uint8_t* lookup(const char* word) {
    unsigned lo = 0, hi = sizeof(entries)/sizeof(*entries);
    while (lo < hi) {
        const unsigned mid = (lo + hi) / 2;
        const char* key = reinterpret_cast<const char*>(lexicon + entries[mid]);
        const int cmp = strcmp(word, key);
        if (!cmp) return reinterpret_cast<const uint8_t*>(key + strlen(key) + 1);
        if (cmp < 0) hi = mid;
        else lo = mid + 1;
    }
    return nullptr;
}

// Flite English decision graph. Each question addresses one of the three
// letters on either side. '#' marks a boundary and '0' the padding beyond.
const uint8_t* letter(const char* word, int len, int i) {
    const int k = word[i] - 'a';
    const bool wide = k == 0 || k == 4;
    const uint8_t* root = nodes + roots[k];
    const uint8_t* node = root;
    while (*node != 255) {
        const int f = *node / 28;
        const int j = i + f - (f < 3 ? 3 : 2);
        const int symbol = j == -1 || j == len ? 1 :
                           j < 0 || j >= len ? 0 : word[j] - 'a' + 2;
        const int branch = symbol == *node % 28 ? 0 : 1;
        const int high = wide ? node[3+branch] : (node[3] >> (4*branch)) & 15;
        node = root + (4 + int(wide)) * (node[1+branch] + (high << 8));
    }
    return node + 1;
}

struct Tract {
    float f1, f2, f3;
};
struct Sound {
    Tract tract;
    int ms;
    float voice;
    int hiss; // noise resonance in Hz
};

// Targets in Phone order. Stops use place-of-articulation loci during
// closure. Glides and liquids retain their own voiced resonances.
constexpr Sound sounds[] = {
    {{490,1500,2500},  0,0,0},
    {{730,1090,2440},126,1,0}, // AA
    {{690,1750,2500},135,1,0}, // AE
    {{640,1240,2500},104,1,0}, // AH
    {{570, 850,2410},130,1,0}, // AO
    {{760,1320,2510},166,1,0}, // AW
    {{750,1270,2530},165,1,0}, // AY
    {{535,1840,2540},105,1,0}, // EH
    {{465,1340,1650},133,.91f,0}, // ER
    {{490,1920,2570},140,1,0}, // EY
    {{390,1990,2600}, 90,.92f,0}, // IH
    {{285,2290,3000},128,.96f,0}, // IY
    {{535, 980,2440},148,1,0}, // OW
    {{550, 860,2440},166,1,0}, // OY
    {{435,1060,2370}, 95,.95f,0}, // UH
    {{315, 870,2240},130,.94f,0}, // UW
    {{480,1450,2490}, 75,.75f,0}, // AX
    {{240, 820,2200}, 76,.22f,1300}, // B
    {{270,1900,2600},135,0,3150}, // CH
    {{265,1800,2750}, 69,.21f,4350}, // D
    {{350,1650,2570}, 72,.53f,4300}, // DH
    {{290,1160,2400},110,0,1950}, // F
    {{260,1650,2050}, 85,.21f,1800}, // G
    {{500,1450,2460}, 72,0,0}, // HH
    {{270,1880,2630},115,.30f,3020}, // JH
    {{260,1650,2050},112,0,2300}, // K
    {{360,1050,2750}, 84,.78f,0}, // L
    {{255,1000,2200}, 92,.64f,0}, // M
    {{265,1680,2630}, 82,.64f,0}, // N
    {{280,1940,2240},104,.63f,0}, // NG
    {{240, 820,2200}, 99,0,1400}, // P
    {{350,1260,1580}, 87,.79f,0}, // R
    {{270,1760,2670},117,0,5250}, // S
    {{300,1820,2520},127,0,2920}, // SH
    {{260,1800,2700}, 95,0,4700}, // T
    {{320,1540,2500},101,0,4450}, // TH
    {{285,1120,2400}, 84,.50f,1850}, // V
    {{280, 720,2200}, 79,.82f,0}, // W
    {{255,2320,3010}, 75,.81f,0}, // Y
    {{280,1730,2650}, 94,.45f,4910}, // Z
    {{300,1820,2520}, 99,.46f,2860} // ZH
};
static_assert(sizeof(sounds)/sizeof(*sounds) == ZH+1);

float unit(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
Tract mix(Tract a, Tract b, float t) {
    return {a.f1+(b.f1-a.f1)*t, a.f2+(b.f2-a.f2)*t, a.f3+(b.f3-a.f3)*t};
}
Tract endOf(Phone p) {
    switch (p) {
    case AW: return sounds[UH].tract;
    case AY: case OY: return sounds[IH].tract;
    case EY: return sounds[IY].tract;
    case OW: return sounds[UW].tract;
    default: return sounds[p].tract;
    }
}
bool nasal(Phone p) { return p == M || p == N || p == NG; }
bool stop(Phone p) { return p == B || p == D || p == G || p == P || p == T || p == K; }

// Two-pole resonator. A unit impulse produces a decaying sinusoid.
// Update coefficients every 2 ms, keeping the per-sample loop multiply/add.
struct Resonator {
    float a, b, gain, last, older;
    void tune(float hz, float bw) {
        const float r = expf(-pi*bw/rate);
        const float w = 2*pi*hz/rate;
        a = 2*r*cosf(w);
        b = -r*r;
        gain = sinf(w);
    }
    float tick(float source) {
        float v = gain*source + a*last + b*older;
        older = last;
        last = v;
        return v;
    }
};

enum Break { Space, Comma, Period, Question, Exclaim };
struct Voice {
    Sink emit;
    void* ctx;
    int16_t pcm[512];
    size_t used;
    uint32_t seed;
    float phase, pitch, elapsed, lastNoise;
    Resonator low, mid, high, upper, noise;
    bool flush() {
        if (!used) return true;
        const size_t n = used;
        used = 0;
        return emit(pcm,n,ctx);
    }
    bool push(int16_t value) {
        pcm[used++] = value;
        return used != 512 || flush();
    }
    bool pause(int ms) {
        for (int i = 0; i < ms*16; ++i) if (!push(0)) return false;
        return true;
    }
    bool segment(Phone prev, Phone p, Phone next, bool strong, Break after, bool tail) {
        const Sound& s = sounds[p];
        const bool v = vowel(p), plosive = stop(p), affricate = p == CH || p == JH;
        const bool final = after >= Comma;
        const bool glide = p == R || p == L || p == W || p == Y;
        const bool aspirate = p == HH;
        const bool nasalized = nasal(p);
        int ms = s.ms;
        if (v) {
            ms = int(ms * (strong ? 1.10f : .82f));
            if (next == P || next == K || next == T || next == S || next == F) ms = ms*4/5;
            if (tail && final) ms += 31;
        } else if (plosive && prev == S) ms -= 20;
        const int release = affricate ? 43 : ms - (s.voice ? 20 : p == K ? 58 : 44);
        const Tract start = aspirate && next ? sounds[next].tract : s.tract;
        const Tract end = aspirate ? start : endOf(p);
        const Tract releaseTarget = next ? sounds[next].tract : end;
        if (p == K) noise.tune(next && releaseTarget.f2 < 1400 ? 1610.f : float(s.hiss), 1150);
        else if (s.hiss) noise.tune(float(s.hiss), p == S || p == SH || affricate ? 1250 : 2200);
        else noise.tune(3400,2000);
        const float base = 125 - 17*unit(elapsed/2400);
        for (int t = 0; t < ms; t += 2) {
            const float pos = float(t)/ms;
            float target = base + (strong ? 16*(1-pos) : 0);
            if (after == Exclaim && strong) target += 12;
            if (tail && final) {
                target += (after == Question ? 36 : after == Comma ? 9 : -20) * (v ? pos : 1);
            }
            pitch += .10f * (target - pitch);
            Tract f = mix(start,end,unit((pos-.22f)*1.5f));
            // Move the vowel towards its neighbours, especially stop loci.
            if (v || glide || nasalized) {
                if (prev && prev != HH) {
                    const float weight = v ? (vowel(prev) ? .45f : .78f) : .24f;
                    f = mix(f,endOf(prev),weight*unit(1-t/34.f));
                }
                if (next && next != HH) {
                    const float weight = v ? (vowel(next) ? .45f : .60f) : .24f;
                    f = mix(f,sounds[next].tract,weight*unit(1-(ms-t)/31.f));
                }
            }
            if (plosive && t >= release)
                f = mix(f,releaseTarget,.45f*unit(float(t-release)/(ms-release)));
            low.tune(f.f1,nasalized ? 75 : 83);
            mid.tune(f.f2,107);
            high.tune(f.f3,155);
            float voice = s.voice * (strong ? 1.08f : 1);
            if (prev == K && t < 16) voice *= .20f + .05f*t;
            float hiss = 0, breath = aspirate ? .115f : .003f;
            if (plosive || affricate) {
                if (t >= release) {
                    const int age = t - release;
                    if (affricate) hiss = .29f;
                    else if (p == K) {
                        // A velar release often has two short bursts before aspiration.
                        hiss = .60f*unit(1-age/11.f) + .095f;
                        if (age >= 10) hiss += .49f*unit(1-(age-10)/14.f);
                    }
                    else hiss = (p == T ? .57f : .32f)*unit(1-age/17.f);
                    breath = affricate ? .019f : s.voice ? .042f : p == K ? .132f : .105f;
                }
            } else if (s.hiss) {
                switch (p) {
                case S: case SH: hiss = .30f; break;
                case Z: case ZH: hiss = .19f; break;
                case F: case TH: hiss = .14f; break;
                default: hiss = .092f;
                }
            }
            const float midAmp = nasalized || plosive ? .085f : .64f - .37f*unit((f.f2-1000)/1400);
            const float highAmp = nasalized || plosive ? .042f : p == R || p == ER ? .45f : .19f;
            const float step = pitch / rate;
            for (int j = 0; j < 32; ++j) {
                seed = seed*1664525u+1013904223u;
                const float white = float(seed>>8)*(1.f/8388608.f)-1;
                phase += step;
                const float pulse = phase >= 1 ? 1 : 0;
                phase -= pulse;
                const float source = pulse*voice + white*breath;
                float sample = low.tick(source) - midAmp*mid.tick(source)
                             + highAmp*high.tick(source) - .095f*upper.tick(source);
                sample += hiss * (.73f*noise.tick(white) + .27f*(white-lastNoise));
                lastNoise = white;
                const int at = t*16+j;
                if (!prev) sample *= unit(at/160.f);
                if (!next) sample *= unit((ms*16-at)/180.f);
                // Soft limiting, including resonant transients between phones.
                sample *= 16100.f / (1 + .50f*fabsf(sample));
                if (!push(int16_t(sample))) return false;
            }
        }
        elapsed += ms;
        return true;
    }

    bool word(char* spelling, Break after) {
        uint8_t seq[2*maxWord+2];
        int n = 0;
        if (const auto* known = lookup(spelling)) {
            while (*known && n < 2*maxWord) seq[n++] = *known++;
        } else {
            int len = 0;
            for (int i = 0; spelling[i]; ++i)
                if (alpha(spelling[i])) spelling[len++] = spelling[i];
            spelling[len] = 0;
            for (int i = 0; i < len; ++i) {
                const auto* pair = letter(spelling,len,i);
                if (pair[0]) seq[n++] = pair[0];
                if (pair[1]) seq[n++] = pair[1];
            }
            if (!n && len) {
                char single[] = {spelling[0], 0};
                const auto* name = lookup(single);
                if (name) while (*name) seq[n++] = *name++;
            }
        }
        int lastVowel = 0;
        for (int i = 0; i < n; ++i) if (vowel(phone(seq[i]))) lastVowel = i;
        seq[n] = SIL;
        low = mid = high = upper = noise = {};
        upper.tune(3680,260);
        phase = .66f;
        for (int i = 0; i < n; ++i) {
            if (!segment(i ? phone(seq[i-1]) : SIL,phone(seq[i]),phone(seq[i+1]),
                         seq[i]&stress,after,i >= lastVowel)) return false;
        }
        if (after >= Comma) elapsed = 0;
        return pause(after == Space ? 25 : after == Comma ? 175 : 320);
    }

    bool say(const char* name, Break after = Space) {
        char buf[maxWord+1];
        // Internal number and symbol names fit in ten bytes.
        const size_t size = strlen(name) + 1;
        if (size > sizeof(buf)) return false;
        memcpy(buf,name,size);
        return word(buf,after);
    }

    bool number(const char* begin, int len, Break after, bool decimal) {
        static constexpr char small[][10] = {
            "zero","one","two","three","four","five","six","seven","eight","nine",
            "ten","eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen",
            "eighteen","nineteen"
        };
        static constexpr char tens[][10] = {
            "","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety"
        };
        static constexpr char power[][10] = {"","thousand","million","billion"};
        if (decimal || len > 12 || *begin == '0') {
            for (int i = 0; i < len; ++i)
                if (!say(small[begin[i]-'0'], i+1 == len ? after : Space)) return false;
            return true;
        }
        while (len) {
            int value = 0;
            do {
                value = value*10 + *begin++ - '0';
                --len;
            } while (len%3);
            if (!value) continue;
            bool more = false;
            for (int i = 0; i < len; ++i) more |= begin[i] != '0';
            Break end = more ? Space : after;
            Break group = len ? Space : end;
            if (value >= 100) {
                if (!say(small[value/100]) || !say("hundred",value%100 ? Space : group)) return false;
                value %= 100;
            }
            if (value >= 20) {
                if (!say(tens[value/10],value%10 ? Space : group)) return false;
                value %= 10;
            }
            if (value && !say(small[value],group)) return false;
            if (len && !say(power[len/3],end)) return false;
        }
        return true;
    }

    bool read(const char* text) {
        const char* p = text;
        bool decimal = false;
        while (*p) {
            const char* begin = p;
            char token[maxWord+1];
            int len = 0;
            const char* symbol = nullptr;
            const bool numeric = digit(*p);
            if (alpha(*p)) {
                while (len < maxWord) {
                    if (alpha(*p)) token[len++] = lower(*p++);
                    else if (*p == '\'' && alpha(p[1])) { token[len++] = '\''; ++p; }
                    else if ((unsigned char)p[0] == 0xe2 && (unsigned char)p[1] == 0x80 &&
                             (unsigned char)p[2] == 0x99 && alpha(p[3])) {
                        token[len++] = '\'';
                        p += 3;
                    } else break;
                }
                token[len] = 0;
            } else if (numeric) {
                while (len < maxWord && digit(*p)) { ++p; ++len; }
            } else {
                switch (*p++) {
                case '%': symbol = "percent"; break;
                case '+': symbol = "plus"; break;
                case '&': symbol = "and"; break;
                case '@': symbol = "at"; break;
                case '-': if (digit(*p)) symbol = "minus"; break;
                case '.': if (digit(*p)) symbol = "point"; break;
                default: break;
                }
                decimal = *begin == '.' && symbol;
                if (!symbol) continue;
            }
            Break after = Space;
            while (*p && !alpha(*p) && !digit(*p)) {
                if (strchr("%+&@",*p) || ((*p == '.' || *p == '-') && digit(p[1]))) break;
                if (*p == '?') after = Question;
                else if (*p == '!' && after < Question) after = Exclaim;
                else if ((*p == '.' || *p == '\n') && after < Period) after = Period;
                else if (strchr(",;:",*p) && after < Comma) after = Comma;
                ++p;
            }
            if (!*p && after == Space) after = Period;
            if (numeric) {
                if (!number(begin,len,after,decimal)) return false;
                decimal = false;
            } else if (symbol) {
                if (!say(symbol,after)) return false;
            } else if (!word(token,after)) return false;
        }
        return flush();
    }
};
static_assert(sizeof(Voice) < 2048);
} // namespace

bool synthesize(const char* text, Sink emit, void* ctx) {
    static Voice voice;
    if (!text || !emit || voice.emit) return false;
    voice.emit = emit;
    voice.ctx = ctx;
    voice.seed = 12345;
    voice.pitch = 123;
    voice.elapsed = 0;
    voice.lastNoise = 0;
    voice.used = 0;
    const bool result = voice.read(text);
    voice.emit = nullptr;
    voice.ctx = nullptr;
    return result;
}
} // namespace speech
