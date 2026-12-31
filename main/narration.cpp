#include "narration.h"
#include "speech/synth.h"
#include <atomic>
#include <cstring>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#ifndef POCKET_EMULATOR_MEDIA
#include <M5Unified.hpp>
#endif

namespace narration {
namespace {
constexpr unsigned sampleRate = 16000;
constexpr size_t chunk = 512;
constexpr unsigned stackBytes = 6144; // ESP-IDF xTaskCreate uses bytes
std::atomic<State> phase{State::Idle};
std::atomic<bool> cancel{false};
char request[193]; // one USTM reply or one wrapped Reader word
bool shortPause;

#ifndef POCKET_EMULATOR_MEDIA
constexpr uint8_t channel = 0;
// M5 queues pointers to the playing and pending blocks. The third block
// stays writable even before playRaw has waited for the pending slot.
int16_t pcm[3][chunk];
unsigned nextBlock = 0;

bool waitForSpace(size_t limit)
{
    const TickType_t start = xTaskGetTickCount();
    while (M5.Speaker.isPlaying(channel) >= limit) {
        if (cancel.load() || xTaskGetTickCount() - start > pdMS_TO_TICKS(500)) return false;
        vTaskDelay(1);
    }
    return !cancel.load();
}
#endif

bool emit(const int16_t* samples, size_t count, void* ctx)
{
    if (cancel.load() || count > chunk || (!samples && count)) return false;
    if (!count) return true;
    // The synthesizer treats the end of each request as a sentence end.
    // Keep one silent block between words, preserving punctuation pauses.
    if (shortPause) {
        auto& wasSilent = *static_cast<bool*>(ctx);
        size_t i = 0;
        while (i < count && !samples[i]) ++i;
        if (i == count && wasSilent) return true;
        wasSilent = i == count;
    }
#ifdef POCKET_EMULATOR_MEDIA
    // QEMU's media bridge only plays named tracks, not guest I2S. Pace
    // the UI with real synthesis output without touching the SD mailbox.
    phase.store(State::Playing);
    vTaskDelay((count * configTICK_RATE_HZ + sampleRate - 1) / sampleRate);
#else
    if (!waitForSpace(2)) return false;
    auto* block = pcm[nextBlock];
    std::memcpy(block, samples, count * sizeof(*samples));
    if (!M5.Speaker.playRaw(block, count, sampleRate, false, 1, channel)) return false;
    nextBlock = (nextBlock + 1) % 3;
    phase.store(State::Playing);
#endif
    return !cancel.load();
}

void worker(void*)
{
    while (!cancel.load()) {
        if (phase.load() != State::Preparing) {
            vTaskDelay(1);
            continue;
        }
        bool wasSilent = false;
        bool ok = speech::synthesize(request, emit, &wasSilent);
        ok = ok && phase.load() == State::Playing;
#ifndef POCKET_EMULATOR_MEDIA
        if (ok) ok = waitForSpace(1); // advance only after the last block drains
        if (!ok || cancel.load()) {
            M5.Speaker.stop(channel);
            // stop() publishes a marker to the mixer asynchronously.
            const TickType_t start = xTaskGetTickCount();
            while (M5.Speaker.isPlaying() && xTaskGetTickCount() - start < pdMS_TO_TICKS(100))
                vTaskDelay(1);
        }
#endif
        phase.store(ok ? State::Done : State::Failed);
    }
    // No shared data or speaker access after acknowledging cancellation.
    phase.store(State::Idle);
    vTaskDelete(nullptr);
}
}

State state() { return phase.load(); }

bool speak(const char* text, uint8_t volume, bool singleWord)
{
    const State before = state();
    if ((before != State::Idle && before != State::Done) ||
        !volume || !text || !*text || std::strlen(text) >= sizeof(request)) return false;
    if (before == State::Idle) {
#ifndef POCKET_EMULATOR_MEDIA
        if (M5.Speaker.isPlaying() || !M5.Speaker.begin()) return false;
        M5.Speaker.setVolume(volume);
#endif
        cancel.store(false);
    }
    std::strcpy(request, text);
    shortPause = singleWord && !std::strpbrk(request, ".,;:!?");
    phase.store(State::Preparing);
    if (before == State::Idle &&
        xTaskCreate(worker, "narration", stackBytes, nullptr, 1, nullptr) != pdPASS) {
        phase.store(State::Idle);
        return false;
    }
    return true;
}

void stop()
{
    if (state() == State::Idle) return;
    cancel.store(true);
    while (state() != State::Idle) vTaskDelay(1);
    std::memset(request, 0, sizeof(request));
}
}
