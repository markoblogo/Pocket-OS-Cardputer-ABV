#pragma once
#include <M5Unified.hpp>
namespace pocket_ai {
bool enter();
void leave();
void key(char c);
void scroll(int direction);
bool update(uint8_t voiceVolume);
void draw(LGFX_Sprite& canvas, uint16_t bg, uint16_t fg, uint16_t accent);
}
