// c++ -std=c++17 -O2 tests/speech_core_test.cpp main/speech/synth.cpp -o build/speech-core
// build/speech-core build/speech-demo.wav ["Custom text"]
#include "../main/speech/synth.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>

using Samples = std::vector<int16_t>;
struct Capture {
    Samples pcm;
    size_t calls = 0;
    size_t stop = 0;
    static bool receive(const int16_t* src, size_t count, void* ctx) {
        auto& self = *static_cast<Capture*>(ctx);
        assert(src && count && count <= 512);
        self.pcm.insert(self.pcm.end(),src,src+count);
        return ++self.calls != self.stop;
    }
};

static Samples render(const char* text) {
    Capture c;
    bool ok = speech::synthesize(text,Capture::receive,&c);
    assert(ok);
    return c.pcm;
}

static void wav(const char* path, const Samples& pcm) {
    FILE* f = fopen(path,"wb");
    assert(f);
    auto put = [f](uint32_t val, int bytes = 4) {
        while (bytes--) { fputc(val & 255,f); val >>= 8; }
    };
    fwrite("RIFF",1,4,f); put(36+pcm.size()*2); fwrite("WAVEfmt ",1,8,f);
    put(16); put(1,2); put(1,2); put(16000); put(32000); put(2,2); put(16,2);
    fwrite("data",1,4,f); put(pcm.size()*2);
    for (auto v : pcm) put(uint16_t(v),2);
    int status = fclose(f);
    assert(!status);
}

int main(int argc, char** argv) {
    assert(!speech::synthesize(nullptr,Capture::receive,nullptr));
    assert(!speech::synthesize("Hi",nullptr,nullptr));
    assert(render("").empty() && render("   ...").empty());
    const auto hello = render("Hello!");
    assert(hello.size() > 4000 && hello == render("HELLO!"));
    assert(hello != render("Hello?"));
    assert(hello != render("Hello."));
    assert(render("One. Two.").size() > render("One, Two.").size());
    assert(render("1000002") == render("one million two"));
    assert(render("007") == render("zero zero seven"));
    assert(render("89%") == render("eighty nine percent"));
    assert(render("one, two").size() > render("one two").size());
    assert(render("42") == render("forty two"));
    assert(render("3.05%") == render("three point zero five percent"));
    assert(render("It's ready.") == render("It’s ready."));
    const auto novel = render("quandiflorous");
    assert(novel != render("zindlewark"));
    assert(std::count_if(novel.begin(),novel.end(),[](int16_t v){ return v != 0; }) > 3000);
    assert(render("word\xe2") == render("word"));
    assert(render(std::string(165,'a').c_str()).size() > 16000);
    assert(render("word\xe2\x80") == render("word"));
    // A nested call must not corrupt the outer stream.
    auto nested = [](const int16_t* pcm, size_t n, void* ctx) {
        assert(!speech::synthesize("inner",Capture::receive,ctx));
        return Capture::receive(pcm,n,ctx);
    };
    Capture outer;
    assert(speech::synthesize("Hello!",nested,&outer));
    assert(outer.pcm == hello);
    Capture aborted;
    aborted.stop = 2;
    assert(!speech::synthesize("Hello!",Capture::receive,&aborted));
    assert(aborted.calls == 2 && aborted.pcm.size() == 1024);
    assert(render("Hello!") == hello);
    aborted = {};
    aborted.stop = (hello.size()+511)/512;
    assert(!speech::synthesize("Hello!",Capture::receive,&aborted));
    assert(aborted.pcm == hello);
    auto demo = render(argc > 2 ? argv[2] :
        "Hello, welcome to Cardputer. The battery level is eighty five percent. "
        "You can read a book, or listen to a message. "
        "The quick brown fox jumps over the lazy dog. Are you ready?");
    auto peak = std::max_element(demo.begin(),demo.end());
    assert(peak != demo.end() && *peak > 4000 && *peak < 32767);
    printf("PASS, %zu samples, %.3f seconds, peak %d\n",demo.size(),demo.size()/16000.,*peak);
    if (argc > 1) wav(argv[1],demo);
}
