#pragma once
#include <cstdint>
#include <cstring>
constexpr int ESP_OK=0;
inline int rate=400, maxStable=10000;
struct sdmmc_card_t {
    struct Host {
        int slot=1;
        int (*set_card_clk)(int,int)=[](int,int n) { rate=n; return 0; };
        int (*get_real_freq)(int,int*)=[](int,int* out) { *out=rate; return 0; };
    } host;
    struct { int sector_size=512; } csd;
};
inline int sdmmc_read_sectors(sdmmc_card_t*,void* dst,int,int sectors) {
    std::memset(dst,rate>maxStable ? 1 : 0,512*sectors);
    return 0;
}
