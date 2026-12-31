#pragma once
#include <array>
#include <cstdint>
#include "assets/abvx_splash.h"

// Pack the original RGB565 pixels at compile time. No second framebuffer.
namespace splash {
struct Run { uint16_t count, color; };
constexpr size_t pixels = sizeof(image_data_logo) / sizeof(uint16_t);
static_assert(pixels == 240 * 135 && pixels <= UINT16_MAX);
constexpr size_t countRuns() {
    size_t count = 1;
    for (size_t i = 1; i < pixels; ++i)
        if (image_data_logo[i] != image_data_logo[i-1]) ++count;
    return count;
}
constexpr auto runs = [] {
    std::array<Run, countRuns()> result{};
    size_t i = 0;
    for (auto color : image_data_logo) {
        if (i && result[i-1].color == color) ++result[i-1].count;
        else result[i++] = {1, color};
    }
    return result;
}();
}
