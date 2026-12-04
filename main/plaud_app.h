#pragma once
#include <M5Unified.hpp>
#include "plaud_session.h"
namespace plaud {
enum class Input { Other, Ok, Back, Home, Backspace };
struct Palette { uint16_t background,foreground,dim,accent; };
void enter();
bool handle(Input input,char character,uint32_t now,const char* directory);
void draw(LGFX_Sprite& canvas,const Palette& palette,uint32_t now);
bool update(uint32_t now);
}
