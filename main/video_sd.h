#pragma once
#include <sdmmc_cmd.h>
#include <cstring>
#include <initializer_list>

namespace video {
// Only entered on the main loop, before opening a stream or staged upload.
// Use a direct, read-only sector probe so FAT's cache cannot hide a bus error.
struct VideoBus {
    sdmmc_card_t* card=nullptr;
    int khz=0, original=0;
    unsigned fallbacks=0;
    bool set(int rate) {
        const auto& host=card->host;
        return host.set_card_clk(host.slot,rate)==ESP_OK &&
               host.get_real_freq(host.slot,&khz)==ESP_OK && khz>0 && khz<=rate;
    }
    bool restore() {
        if (!card) return true;
        bool ok=set(original);
        if (!ok) ok=set(400);
        card=nullptr;
        return ok;
    }
    bool begin(sdmmc_card_t* device, int ceiling=10000) {
        fallbacks=0;
        if (!device || !device->host.get_real_freq || !device->host.set_card_clk ||
            device->host.get_real_freq(device->host.slot,&original)!=ESP_OK || original<=0)
            return false;
        khz=original;
        alignas(4) unsigned char reference[1024], check[1024];
        if (device->csd.sector_size!=512 ||
            sdmmc_read_sectors(device,reference,0,2)!=ESP_OK) return false;
        card=device;
        for (int rate : {10000,5000,original}) {
            if (rate > ceiling && rate != original) continue;
            if (set(rate) && sdmmc_read_sectors(card,check,0,2)==ESP_OK &&
                !memcmp(reference,check,sizeof(check)) &&
                sdmmc_read_sectors(card,check,0,2)==ESP_OK &&
                !memcmp(reference,check,sizeof(check))) return true;
            ++fallbacks;
        }
        return false;
    }
    bool slower() {
        if (!card || khz<=original) return false;
        ++fallbacks;
        if (khz>5000 && set(5000)) return true;
        return set(original);
    }
};
}
