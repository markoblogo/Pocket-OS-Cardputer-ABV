#pragma once

#include <stddef.h>
#include <stdint.h>

namespace speech {
// NUL-terminated English text. Synchronous, single task, non-reentrant.
// emit borrows 1..512 signed mono samples at 16000 Hz until it returns.
// Returning false aborts immediately. Null arguments or abort return false.
bool synthesize(const char* text, bool (*emit)(const int16_t*, size_t, void*), void* ctx);
} // namespace speech
