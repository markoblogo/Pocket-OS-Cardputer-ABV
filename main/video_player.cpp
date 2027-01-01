#include "book_publish.h"
#include "video_player.h"
#include <M5Unified.hpp>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include "emulator_media.h"
#include "video_clock.h"
#include <esp_timer.h>
#ifndef POCKET_EMULATOR_MEDIA
#include "video_sd.h"
#endif

namespace video {
std::vector<Clip> clips;
int selected = 0;
const char* status = "";
static FILE* stream;
static uint32_t frames;
static bool paused, overlay;
static Clock timeline;
#ifdef POCKET_EMULATOR_MEDIA
static uint32_t due, pauseTime;
#else
static VideoBus bus;
static uint32_t lastProgress;
#endif
constexpr size_t maxJpeg = 16384, samples = 2000, chunk = samples * 2;

std::string folderTitle;
static int folder, parentSelection;

static bool loadList(bool boot) {
    selected = 0;
    clips.clear();
    status = "";
    if (!book_publish::recover("/sdcard/video/INDEX.TXT","/sdcard/video/ABVXIDX.BAK")) return false;
    FILE* f = fopen("/sdcard/video/INDEX.TXT", "rb");
    if (!f) return false;
    char line[128];
    int group = 0;
    while (clips.size() < 96 && fgets(line, sizeof(line), f)) {
        // Role, eight hex digits, then a short display title.
        line[strcspn(line, "\r\n")] = 0;
        if (strlen(line) < 12 || line[1] != '|' || line[10] != '|' ||
            strspn(line+2,"0123456789ABCDEF") != 8) continue;
        if (line[0] == 'F') {
            if (boot || ++group > 32) break;
            if (!folder) clips.push_back({"", line+11, group});
            continue;
        }
        if (line[0] != (boot ? 'B' : 'V') || group != folder) continue;
        clips.push_back({"/sdcard/video/" + std::string(line+2,8) + ".PAV", line+11});
        if (boot) break;
    }
    fclose(f);
    return !clips.empty();
}

bool scan(bool boot) {
    folder = 0;
    folderTitle.clear();
    return loadList(boot);
}

bool enterFolder() {
    if (selected < 0 || size_t(selected) >= clips.size() || !clips[selected].folder) return false;
    parentSelection = selected;
    folder = clips[selected].folder;
    folderTitle = clips[selected].title;
    loadList(false);
    return true;
}

bool leaveFolder() {
    if (!folder) return false;
    scan(false);
    selected = parentSelection < int(clips.size()) ? parentSelection : 0;
    return true;
}

static uint8_t* jpeg[2];
static uint32_t lengths[2];
static int16_t* audio;
static long offset;
struct Stats {
    uint32_t since=0, shown=0, fps10=0, peakRead=0, peakDraw=0;
    uint64_t bytes=0, readUs=0;
};
static Stats stats;

void toggleStats() { overlay=!overlay; }

static void report(unsigned depth) {
    ++stats.shown;
    auto now=M5.millis();
    auto elapsed=now-stats.since;
    if (elapsed>=1000) {
        stats.fps10=stats.shown*10000/elapsed;
        stats.shown=0;
        stats.since=now;
    }
    if (!overlay) return;
    auto& lcd=M5.Display;
    lcd.fillRect(0,0,240,20,0);
    lcd.setTextSize(1);
    lcd.setTextColor(0xffff,0);
    lcd.setCursor(2,2);
    lcd.printf("%u.%u fps Q%u GAP%u DROP%u",unsigned(stats.fps10/10),
               unsigned(stats.fps10%10),depth,unsigned(timeline.empty),unsigned(timeline.dropped));
    lcd.setCursor(2,11);
#ifdef POCKET_EMULATOR_MEDIA
    lcd.print("SIM ");
#else
    lcd.printf("%dkHz F%u ",bus.khz,bus.fallbacks);
#endif
    lcd.printf("%ukB/s R%u J%ums",unsigned(stats.readUs ? stats.bytes*1000/stats.readUs : 0),
               unsigned(stats.peakRead),unsigned(stats.peakDraw));
}

void stop() {
    if (stream) fclose(stream);
    stream=nullptr;
#ifdef POCKET_EMULATOR_MEDIA
    emulator_media::stop();
#else
    if (audio) {
        M5.Speaker.stop(0);
        for (int i=0; i<100 && M5.Speaker.isPlaying(0); ++i) M5.delay(2);
        if (M5.Speaker.isPlaying(0)) M5.Speaker.end();
    }
    if (!bus.restore()) status="SD reset required";
#endif
    for (auto& p:jpeg) { free(p); p=nullptr; }
    free(audio);
    audio=nullptr;
}

static bool fail(const char* reason) {
    status=reason;
    stop();
    return false;
}

static bool packet() {
    auto slot=timeline.loaded%2;
    auto& size=lengths[slot];
    auto* data=jpeg[slot];
    auto* pcm=audio+(timeline.loaded%3)*samples;
    const auto t=esp_timer_get_time();
    if (fread(&size,4,1,stream)!=1 || size<4 || size>maxJpeg ||
        fread(pcm,1,chunk,stream)!=chunk || fread(data,1,size,stream)!=size ||
        data[0]!=255 || data[1]!=216 || data[size-2]!=255 || data[size-1]!=217)
        return false;
    const auto us=esp_timer_get_time()-t;
    stats.readUs+=us;
    stats.peakRead=std::max(stats.peakRead,uint32_t(us/1000));
    stats.bytes+=size+chunk+4;
    offset+=size+chunk+4;
    ++timeline.loaded;
    return true;
}

static bool loadPacket() {
    if (packet()) return true;
#ifndef POCKET_EMULATOR_MEDIA
    // Reopen to discard stdio's buffered bytes. Retry the same packet only.
    while (bus.slower()) {
        fclose(stream);
        stream=fopen(clips[selected].path.c_str(),"rb");
        if (!stream) break;
        if (fseek(stream,offset,SEEK_SET)==0 && packet()) return true;
    }
#endif
    return fail("Video read error");
}

bool start(bool boot, sdmmc_card_t* card) {
    status="";
    if (selected<0 || size_t(selected)>=clips.size()) return false;
    stream=fopen(clips[selected].path.c_str(),"rb");
    char magic[4];
    if (!stream || fread(magic,1,4,stream)!=4 || memcmp(magic,"PAV1",4) ||
        fread(&frames,4,1,stream)!=1 || !frames || frames>(boot?120u:43200u))
        return fail("Invalid video");
    for (auto& p:jpeg) {
        p=static_cast<uint8_t*>(malloc(maxJpeg));
        if (!p) return fail("Low video memory");
    }
    audio=static_cast<int16_t*>(malloc(3*chunk));
    if (!audio) return fail("Low audio memory");
    timeline={};
    stats={};
    offset=8;
    paused=false;
#ifndef POCKET_EMULATOR_MEDIA
    M5.Mic.end();
    if (!M5.Speaker.begin()) return fail("Audio unavailable");
    if (M5.Speaker.isPlaying(0)) {
        M5.Speaker.stop(0);
        for (int i=0; i<100 && M5.Speaker.isPlaying(0); ++i) M5.delay(2);
        if (M5.Speaker.isPlaying(0)) return fail("Audio busy");
    }
    if (!bus.begin(card)) return fail("SD check failed");
#else
    (void)card;
#endif
    if (!loadPacket() || (frames>1 && !loadPacket())) return false;
    stats.since=M5.millis();
#ifdef POCKET_EMULATOR_MEDIA
    due=stats.since;
#else
    lastProgress=stats.since;
#endif
    return true;
}

void toggle() {
    paused=!paused;
#ifdef POCKET_EMULATOR_MEDIA
    if (paused) { pauseTime=M5.millis(); emulator_media::stop(); }
    else due+=M5.millis()-pauseTime;
#else
    lastProgress=M5.millis();
    if (!paused) timeline.starved=true;
#endif
    stats.since=M5.millis();
    stats.shown=0;
}

static bool draw(unsigned depth) {
    unsigned slot=timeline.nextDraw%2;
    const auto t=esp_timer_get_time();
    if (!M5.Display.drawJpg(jpeg[slot],lengths[slot],0,0,240,135)) return fail("Bad JPEG");
    stats.peakDraw=std::max(stats.peakDraw,uint32_t((esp_timer_get_time()-t)/1000));
    ++timeline.nextDraw;
    report(depth);
    return true;
}

bool update() {
    if (!stream) return false;
#ifdef POCKET_EMULATOR_MEDIA
    if (paused || int32_t(M5.millis()-due)<0) return true;
    if (timeline.nextDraw==frames) return false;
    char position[64];
    snprintf(position,sizeof(position),"%s.%lu",clips[selected].path.c_str(),static_cast<unsigned long>(timeline.nextDraw));
    emulator_media::play(position);
    if (!draw(0)) return false;
    due+=timeline.nextDraw%3==0 ? 84 : 83;
    return timeline.loaded==frames || loadPacket();
#else
    // Advance the picture only when the mixer has consumed a PCM block.
    // On pause let the queued tail drain; never reuse live PCM storage.
    unsigned depth=M5.Speaker.isPlaying(0);
    const auto active=timeline.observe(depth,frames,paused);
    if (!depth && timeline.sent==frames) return false;
    if (paused && !depth) return true;
    if (M5.millis()-lastProgress>1500) return fail("Audio stalled");
    while (!paused && depth<2 && timeline.sent<timeline.loaded) {
        auto* pcm=audio+(timeline.sent%3)*samples;
        if (!M5.Speaker.playRaw(pcm,samples,24000,false,1,0)) return fail("Audio unavailable");
        ++timeline.sent;
        ++depth;
        timeline.starved=false;
        lastProgress=M5.millis();
    }
    if (timeline.nextDraw==active && active<timeline.sent && !draw(depth)) return false;
    if (!paused && timeline.canRead(active,frames)) return loadPacket();
    return true;
#endif
}
} // namespace video
