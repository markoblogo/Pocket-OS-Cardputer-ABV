#pragma once
#include <cassert>
#include <cstdint>
#include <deque>
#include <vector>
struct FakeBoard {
    uint32_t now=0;
    uint32_t millis() { return now; }
    void delay(unsigned d) { now+=d; }
    struct { void end() {} } Mic;
    struct Sound {
        std::deque<const int16_t*> queue;
        std::vector<int> submitted;
        bool begin() { return true; }
        void stop(int) { queue.clear(); }
        void end() { queue.clear(); }
        unsigned isPlaying(int) { return queue.size(); }
        bool playRaw(const int16_t* p,unsigned n,int hz,bool,int,int) {
            assert(n==2000 && hz==24000 && queue.size()<2);
            submitted.push_back(*p);
            queue.push_back(p);
            return true;
        }
        void consume(int expected) {
            assert(!queue.empty() && *queue.front()==expected);
            queue.pop_front();
        }
    } Speaker;
    struct LCD {
        std::vector<int> shown;
        bool drawJpg(const uint8_t* data,unsigned,int,int,int,int) {
            shown.push_back(data[2]);
            return true;
        }
        void fillRect(int,int,int,int,int) {}
        void setTextSize(int) {}
        void setTextColor(int,int) {}
        void setCursor(int,int) {}
        void printf(const char*,...) {}
    } Display;
};
inline FakeBoard M5;
