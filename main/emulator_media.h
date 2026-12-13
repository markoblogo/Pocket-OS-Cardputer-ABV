#pragma once
#ifdef POCKET_EMULATOR_MEDIA
namespace emulator_media { bool mount(const char* path); void play(const char* path); void stop(); void volume(unsigned value); void ui(unsigned screen, unsigned launcher, bool display_off); }
#endif
