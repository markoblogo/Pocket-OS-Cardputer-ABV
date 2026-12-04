#include "plaud_app.h"
#include <cassert>
int main(){
 LGFX_Sprite canvas;plaud::Palette p={0xffff,0,0x4444,0x07e0};
 plaud::enter();plaud::draw(canvas,p,0);assert(canvas.overflow.empty());
 assert(!plaud::handle(plaud::Input::Ok,0,1000,""));
 plaud::handle(plaud::Input::Other,'N',2000,"");plaud::draw(canvas,p,2200);assert(canvas.overflow.empty());
 assert(!plaud::handle(plaud::Input::Home,0,3000,"")); // retains unsaved RAM, including typed N
 plaud::draw(canvas,p,3100);assert(canvas.overflow.empty());
 assert(!plaud::handle(plaud::Input::Home,0,3200,"")); // cannot silently exit unsaved session
 assert(!plaud::handle(plaud::Input::Back,0,3300,""));
 assert(plaud::handle(plaud::Input::Back,0,3400,"")); // explicit second discard
}
