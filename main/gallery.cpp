#include "media_list.h"
#include "book_publish.h"
#include "gallery.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <string>
#include <vector>

namespace gallery {
namespace {
struct Row {
    std::string id, title;
    int album, width=0, height=0;
};
std::vector<Row> rows;
int selected, album, parent;
bool viewing;
int zoom, panX, panY;
std::string title;

void load() {
    rows.clear();
    selected = 0;
    if (!book_publish::recover("/sdcard/gallery/INDEX.TXT","/sdcard/gallery/ABVXIDX.BAK")) return;
    FILE* file = fopen("/sdcard/gallery/INDEX.TXT", "rb");
    if (!file) return;
    char line[96];
    int group = 0;
    for (int i=0; i<160 && fgets(line,sizeof(line),file); ++i) {
        line[strcspn(line,"\r\n")] = 0;
        if (strlen(line)<10 || line[8]!='|') continue;
        if (!strncmp(line,"@ALBUM@@",8)) {
            if (++group>32) break;
            if (!album) rows.push_back({"", line+9, group});
        } else if (group==album && strspn(line,"0123456789ABCDEF")==8) {
            int width=0, height=0, pos=0;
            if (sscanf(line+9,"%3dx%3d|%n",&width,&height,&pos)==2 && pos>0 &&
                width>0 && width<=960 && height>0 && height<=540 && line[9+pos])
                rows.push_back({std::string(line,8),line+9+pos,0,width,height});
        }
    }
    fclose(file);
}

// Feed the decoder from FAT. Only the screen-sized sprite lives in RAM.
struct Stream final : lgfx::DataWrapper {
    FILE* file=nullptr;
    bool open(const char* path) override { file=fopen(path,"rb"); return file!=nullptr; }
    int read(uint8_t* buf,uint32_t n) override { return fread(buf,1,n,file); }
    void skip(int32_t n) override { fseek(file,n,SEEK_CUR); }
    bool seek(uint32_t pos) override { return fseek(file,pos,SEEK_SET)==0; }
    int32_t tell() override { return ftell(file); }
    void close() override { if (file) fclose(file); file=nullptr; }
};

int extent(int size) { return (size*zoom+3)/4; }

void setZoom(int level) {
    zoom=level;
    panX=std::max(0,(extent(rows[selected].width)-240)/2);
    panY=std::max(0,(extent(rows[selected].height)-135)/2);
}

bool display(LGFX_Sprite& canvas) {
    const auto& row=rows[selected];
    const auto path="/sdcard/gallery/" + row.id + ".JPG";
    Stream data;
    const int x=std::max(0,(240-extent(row.width))/2);
    const int y=std::max(0,(135-extent(row.height))/2);
    return canvas.drawJpgFile(&data,path.c_str(),x,y,240,135,panX,panY,zoom*0.25f,zoom*0.25f);
}
}

void enter() {
    viewing=false;
    album=parent=0;
    title="GALLERY";
    load();
}

bool handle(Action action) {
    if (action==Action::Back) {
        if (viewing && zoom>1) setZoom(1);
        else if (viewing) viewing=false;
        else if (album) {
            const int pos=parent;
            enter();
            selected=std::min(pos,std::max(0,int(rows.size())-1));
        } else {
            std::vector<Row>().swap(rows);
            return true;
        }
    } else if (!rows.empty()) {
        if (action==Action::Open) {
            if (rows[selected].album) {
                parent=selected;
                album=rows[selected].album;
                title=rows[selected].title;
                load();
            } else {
                setZoom(!viewing || zoom==4 ? 1 : zoom*2);
                viewing=true;
            }
        } else if (viewing && zoom>1) {
            const auto& row=rows[selected];
            panX=std::clamp(panX+48*((action==Action::Right)-(action==Action::Left)),0,
                            std::max(0,extent(row.width)-240));
            panY=std::clamp(panY+32*((action==Action::Down)-(action==Action::Up)),0,
                            std::max(0,extent(row.height)-135));
        } else {
            const int count=int(rows.size());
            // With the ADV turned clockwise, physical Up points to the right.
            // Panning already follows the pre-rotated JPEG in screen coordinates.
            const bool next=action==Action::Right || action==(viewing?Action::Up:Action::Down);
            const int delta=next ? 1 : -1;
            do selected=(selected+count+delta)%count;
            while (viewing && rows[selected].album);
        }
    }
    return false;
}

void draw(LGFX_Sprite& c, uint16_t bg, uint16_t fg, uint16_t accent) {
    if (!viewing) {
        media_list::draw(c,bg,fg,accent,title,rows,selected,
                         [](const Row& row){ return row.album != 0; },
                         "Sync via Companion","OK OPEN/ZOOM GO OUT");
        return;
    }
    media_list::scrolling = false;
    c.fillScreen(TFT_BLACK);
    if (!display(c)) {
        c.fillScreen(bg);
        c.setTextSize(2);
        c.setTextColor(fg,bg);
        c.setCursor(6,54);
        c.print("Cannot open photo");
        c.setCursor(6,113);
        c.print("GO BACK");
    }
    c.pushSprite(0,0);
}
}
