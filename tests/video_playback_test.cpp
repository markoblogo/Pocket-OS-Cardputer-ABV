#include "video_player.h"
#include "video_clock.h"
#include "video_sd.h"
#include <M5Unified.hpp>
#include <fstream>
#include <string>

int main(int argc,char** argv) {
    assert(argc==2);
    std::string file=std::string(argv[1])+"/test.pav";
    std::ofstream out(file,std::ios::binary);
    out.write("PAV1\x06\0\0\0",8);
    for (int i=0;i<6;i++) {
        int16_t pcm[2000]={static_cast<int16_t>(i)};
        const unsigned char jpeg[]={255,216,static_cast<unsigned char>(i),255,217};
        out.write("\x05\0\0\0",4);
        out.write(reinterpret_cast<const char*>(pcm),sizeof pcm);
        out.write(reinterpret_cast<const char*>(jpeg),sizeof jpeg);
    }
    out.close();
    sdmmc_card_t card;
    video::VideoBus upload;
    for (int limit : {10000,5000,400}) {
        maxStable=limit;
        assert(upload.begin(&card,5000) && rate==(limit<5000?400:5000));
        assert(upload.restore() && rate==400);
    }
    video::clips={{file,"Test"}};
    auto& sp=M5.Speaker;
    for (int limit : {10000,5000,400}) {
        maxStable=limit;
        assert(video::start(false,&card) && rate==limit);
        assert(video::update() && sp.queue.size()==2);
        // A slow LCD exhausts two slots. PCM must survive, stale JPEG must not.
        sp.consume(0); sp.consume(1);
        assert(video::update());
        assert(video::update());
        assert(M5.Display.shown==std::vector<int>({0,2}));
        video::toggle();
        sp.consume(2); assert(video::update());
        sp.consume(3); assert(video::update());
        assert(sp.queue.empty());
        M5.now+=5000;
        video::toggle();
        assert(video::update());
        assert(video::update());
        sp.consume(4); assert(video::update());
        sp.consume(5); assert(!video::update());
        assert(sp.submitted==std::vector<int>({0,1,2,3,4,5}));
        video::stop();
        assert(rate==400);
        sp.submitted.clear();
        M5.Display.shown.clear();
    }
    video::Clock clock;
    clock.sent=2;
    clock.observe(0,6); clock.observe(0,6);
    assert(clock.empty==1 && clock.dropped==2);
    std::ofstream(file,std::ios::binary).write("PAV1\x06\0\0\0",8);
    maxStable=10000;
    assert(!video::start(false,&card) && rate==400 && sp.queue.empty());
}
