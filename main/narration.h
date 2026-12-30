#pragma once
#include <cstdint>

// Main-loop API. A session owns one worker until stop(), including between
// Reader words. Only submit from Idle or Done. Text is copied before return.
namespace narration {
enum class State { Idle, Preparing, Playing, Done, Failed };
State state();
bool speak(const char* text, uint8_t volume, bool singleWord = false);
void stop();
}
