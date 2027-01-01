#pragma once
#include <M5Unified.hpp>

namespace gallery {
enum class Action { Back, Open, Left, Right, Up, Down };
void enter();
bool handle(Action action); // true returns to Launcher
void draw(LGFX_Sprite& canvas, uint16_t bg, uint16_t fg, uint16_t accent);
}
