#pragma once
#include <string>
#include <sdmmc_cmd.h>
#include <vector>

namespace video {
struct Clip { std::string path, title; int folder = 0; };
extern std::string folderTitle;
bool enterFolder();
bool leaveFolder();
extern std::vector<Clip> clips;
extern int selected;
extern const char* status;
bool scan(bool boot);
bool start(bool boot, sdmmc_card_t* card);
void toggleStats();
void stop();
void toggle();
bool update();
}
