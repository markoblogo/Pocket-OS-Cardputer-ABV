#pragma once
#include <cstdint>
inline int64_t esp_timer_get_time() { static int64_t us=0; return us+=100; }
