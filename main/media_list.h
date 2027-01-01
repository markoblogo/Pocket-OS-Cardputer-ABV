#pragma once
#include <M5Unified.hpp>
#include <algorithm>
#include <string>
#include <vector>
#include "reader_catalog.h"

namespace media_list {
// The 240 x 135 panel fits 19 double-size characters with 6 px margins.
inline uint32_t started = 0;
inline bool scrolling = false;
inline void reset() { started = M5.millis(); scrolling = false; }

template<class Row, class Folder>
void draw(LGFX_Sprite& c, uint16_t bg, uint16_t fg, uint16_t accent,
          const std::string& heading, const std::vector<Row>& rows, int selected,
          Folder isFolder, const char* empty, const char* hint)
{
    c.fillScreen(bg);
    c.setTextSize(2);
    c.setTextColor(accent,bg);
    c.setCursor(6,4);
    c.printf("%.19s",heading.c_str());
    c.setTextColor(fg,bg);
    scrolling = false;
    if (rows.empty()) {
        c.setCursor(6,57);
        c.printf("%.19s",empty);
    }
    const int count = int(rows.size());
    const int first = std::max(0,std::min(selected-1,count-3));
    for (int i=first; i<std::min(first+3,count); ++i) {
        const auto& row = rows[i];
        const bool active = i==selected;
        const bool folder = isFolder(row);
        const size_t width = folder ? 17 : 19;
        const int y = 31 + (i-first)*26;
        if (active) {
            scrolling = row.title.size()>width;
            c.fillRect(3,y-3,234,22,fg);
        }
        c.setTextColor(active ? bg : fg,active ? fg : bg);
        c.setCursor(6,y);
        if (folder) c.print("+ ");
        const auto label = active ? reader_catalog::marquee(row.title,width,M5.millis()-started)
                                  : row.title.substr(0,width);
        c.print(label.c_str());
    }
    c.setTextColor(fg,bg);
    c.setCursor(6,113);
    c.printf("%.19s",rows.empty() ? "GO BACK" : hint);
    c.pushSprite(0,0);
}
}
