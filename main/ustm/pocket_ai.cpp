#include "pocket_ai.h"
#include "session.h"
#include "narration.h"
#include <nvs.h>
#include <nvs_flash.h>

namespace pocket_ai {
static std::unique_ptr<Session> chat;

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

void key(char c) {
    if (c == '\t') {
        autoSpeak = !autoSpeak;
        if (!autoSpeak) narration::stop();
        unsaved = !preference(true);
        voiceFailed = false;
        return;
    }
    if (c == '\n') {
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
    c.setTextColor(accent,bg);
    c.setTextSize(1);
    c.setCursor(6,5);
    c.printf("POCKET AI / USTM-1  TAB Voice %s", autoSpeak ? "ON" : "OFF");
    c.setTextColor(fg,bg);
    c.setCursor(6,20);
    c.printf("> %s", s.question[0] ? s.question : "Try: How are you doing today?");
    const char* text = s.answer;
    if (!*text) text = s.busy ? "Thinking..." : s.question[0] ? "(no reply)" : "English chat / one turn at a time";
    // Use large print when the complete answer fits three rows.
    const char* lines[16]{};
    auto wrap = [&](int width) {
        const char* line = text;
        int rows = 0;
        while (*line && rows < 16) {
            lines[rows++] = line;
            if (strlen(line) <= size_t(width)) break;
            int split = width;
            while (split > 0 && line[split] != ' ') --split;
            line += split ? split+1 : width;
        }
        return rows;
    };
    int rows = wrap(19);
    const bool large = s.question[0] && rows <= 3;
    if (!large) rows = wrap(38);
    const int columns = large ? 19 : 38;
    c.setTextSize(large ? 2 : 1);
    int start = rows > 5 ? rows-5 : 0;
    for (int i=start; i<rows; ++i) {
        c.setCursor(6,34+(i-start)*(large ? 17 : 10));
        int width = i+1 < rows ? int(lines[i+1]-lines[i]) : columns;
        c.printf("%.*s", width > columns ? columns : width, lines[i]);
    }
    c.setTextSize(1);
    c.setTextColor(accent,bg);
    c.drawFastHLine(6,88,228,accent);
    c.setTextSize(2);
    c.setCursor(6,95);
    // 19 cells at 2x, including prompt and cursor. Keep all 32 input
    // characters in the session even when only the tail is visible.
    const size_t len = strlen(s.input);
    const bool scroll = len > 16;
    c.printf("%s %s%s", scroll ? "<" : ">", s.input + (scroll ? len-16 : 0), s.busy ? "" : "_");
    c.setTextSize(1);
    c.setTextColor(fg,bg);
    c.setCursor(6,118);
    c.print(unsaved ? "Voice not saved   TAB Toggle  GO Exit" :
            voiceFailed ? "Voice failed    ENTER Send  GO Exit" :
            s.busy ? "ENTER Stop                  GO Exit" :
            narration::state() != narration::State::Idle ? "ENTER Stop/send   DEL Edit    GO Exit" :
            s.limited ? "Limit reached   ENTER Send  GO Exit" :
                        "ENTER Send      DEL Edit    GO Exit");
    c.pushSprite(0,0);
}
}
