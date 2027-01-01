#include "chat_view.h"
#include "pocket_ai.h"
#include "session.h"
#include "narration.h"
#include <nvs.h>
#include <nvs_flash.h>

namespace pocket_ai {
static std::unique_ptr<Session> chat;

static int firstLine = 0;
static bool autoSpeak = true;
static bool unsaved = false;
static bool voiceFailed = false;

// Only this preference reaches flash. Never erase or reinitialize a
// damaged partition to recover it. Keep a failed toggle for this boot.
static bool preference(bool write) {
    if (nvs_flash_init() != ESP_OK) return false;
    nvs_handle_t handle;
    if (nvs_open("pocket_ai", write ? NVS_READWRITE : NVS_READONLY, &handle) != ESP_OK)
        return false;
    uint8_t value = autoSpeak;
    bool ok;
    if (write) {
        ok = nvs_set_u8(handle, "voice", value) == ESP_OK && nvs_commit(handle) == ESP_OK;
    } else {
        ok = nvs_get_u8(handle, "voice", &value) == ESP_OK && value <= 1;
        if (ok) autoSpeak = value != 0;
    }
    nvs_close(handle);
    return ok;
}

bool enter() {
    firstLine = 0;
    if (!unsaved) preference(false);
    voiceFailed = false;
    chat.reset(new(std::nothrow) Session);
    if (chat && chat->ready()) return true;
    chat.reset();
    return false;
}
void leave() {
    narration::stop();
    chat.reset();
}

void scroll(int direction) {
    if (chat->busy) return;
    const int next = firstLine + direction;
    if (next >= 0 && next <= ChatView(chat->question,chat->answer).last()) firstLine = next;
}

void key(char c) {
    if (c == '\t') {
        autoSpeak = !autoSpeak;
        if (!autoSpeak) narration::stop();
        unsaved = !preference(true);
        voiceFailed = false;
        return;
    }
    if (c == '\n') {
        firstLine = 0;
        narration::stop();
        voiceFailed = false;
    }
    chat->key(c);
}

bool update(uint8_t voiceVolume) {
    if (chat->busy) {
        chat->tick();
        // Only a completed inference reaches here. Enter cancellation
        // clears busy in key() and must never voice a partial answer.
        if (!chat->busy && autoSpeak && chat->answer[0] && voiceVolume)
            voiceFailed = !narration::speak(chat->answer, voiceVolume);
        return true;
    }
    auto state = narration::state();
    if (state != narration::State::Done && state != narration::State::Failed) return false;
    voiceFailed = state == narration::State::Failed;
    narration::stop();
    return true;
}

void draw(LGFX_Sprite& c, uint16_t bg, uint16_t fg, uint16_t accent) {
    const auto& s = *chat;
    c.fillScreen(bg);
    c.setTextSize(2);
    c.setTextColor(accent,bg);
    c.setCursor(6,2);
    c.printf("POCKET AI   VOX %s",autoSpeak ? "ON" : "OFF");
    const char* answer = *s.answer ? s.answer : s.busy ? "Thinking..." :
                         *s.question ? "(no reply)" : "Try: How are you doing today?";
    const ChatView view(s.question,answer);
    // Follow output during generation, then start at the beginning for reading.
    const int top = s.busy ? view.last() : firstLine;
    for (int i=top; i<view.count && i<top+ChatView::visible; ++i) {
        c.setCursor(6,21+(i-top)*17);
        c.setTextColor(i<view.questions ? accent : fg,bg);
        c.printf("%.*s",view.lines[i].length,view.lines[i].text);
    }
    c.setTextColor(fg,bg);
    c.drawFastHLine(6,90,228,accent);
    c.setCursor(6,94);
    // 19 cells at 2x, including prompt and cursor. Keep all 32 input
    // characters in the session even when only the tail is visible.
    const size_t len = strlen(s.input);
    const bool scroll = len > 16;
    c.printf("%s %s%s", scroll ? "<" : ">", s.input + (scroll ? len-16 : 0), s.busy ? "" : "_");
    c.setTextSize(1);
    c.setTextColor(fg,bg);
    c.setCursor(6,114);
    if (unsaved || voiceFailed) {
        c.setTextSize(2);
        c.print(unsaved ? "Voice not saved" : "Voice failed");
    } else {
        if (view.last() && !s.busy) c.printf("Fn Up/Down %d/%d   ",top+1,view.last()+1);
        c.print("TAB Voice");
        c.setCursor(6,125);
        c.print(s.busy ? "ENTER Stop   GO Exit" :
                s.limited ? "Limit reached   ENTER Send  GO Exit" :
                "ENTER Send/Stop   DEL Edit   GO Exit");
    }
    c.pushSprite(0,0);
}
}
