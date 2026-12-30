#include "home_setup.h"
#include "wireless.h"
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include <nvs.h>
#include <esp_random.h>
#include <esp_timer.h>
#include <mbedtls/platform_util.h>

namespace setupwifi {
using namespace wireless;
namespace {
struct Profile { char ssid[33], key[64]; };
struct Temporary {
    Profile data{};
    ~Temporary() { mbedtls_platform_zeroize(&data,sizeof(data)); }
};
bool load(Profile& p) {
    nvs_handle_t h;
    if (nvs_open("pocket_home",NVS_READONLY,&h)!=ESP_OK) return false;
    size_t n=sizeof(p);
    auto rc=nvs_get_blob(h,"profile",&p,&n);
    nvs_close(h);
    return rc==ESP_OK && n==sizeof(p) && p.ssid[0] && !p.ssid[32] &&
           !p.key[63] && strlen(p.key)>=8;
}
char names[25][33];
int total;
bool known;
char packet[208], token[9];
int flags=-1;
size_t used;
int64_t deadline, announce;
void closeUsb() {
    if (flags>=0) fcntl(STDIN_FILENO,F_SETFL,flags);
    flags=-1;
    used=0;
    mbedtls_platform_zeroize(packet,sizeof(packet));
}
bool decode(const char* hex,size_t n,char* out,size_t min,size_t max) {
    if (n%2 || n<2*min || n>2*max) return false;
    for (size_t i=0;i<n;i+=2) {
        unsigned x;
        if (sscanf(hex+i,"%2x",&x)!=1 || x<32 || x>126) return false;
        out[i/2]=char(x);
    }
    out[n/2]=0;
    return true;
}
bool receive() {
    if (used<28 || memcmp(packet,token,8) || packet[8]!=':') return false;
    char* sep=strchr(packet+9,':');
    if (!sep) return false;
    Temporary p;
    if (!decode(packet+9,sep-packet-9,p.data.ssid,1,32) ||
        !decode(sep+1,strlen(sep+1),p.data.key,8,63)) return false;
    strcpy(network,p.data.ssid);
    strcpy(password,p.data.key);
    return true;
}
}
bool remember() {
    Temporary p;
    if (load(p.data) && !strcmp(p.data.ssid,network) && !strcmp(p.data.key,password)) return true;
    if (!network[0] || strlen(password)<8) return false;
    memset(&p.data,0,sizeof(p.data));
    strcpy(p.data.ssid,network);
    strcpy(p.data.key,password);
    nvs_handle_t h;
    if (nvs_open("pocket_home",NVS_READWRITE,&h)!=ESP_OK) return false;
    bool ok=nvs_set_blob(h,"profile",&p.data,sizeof(p.data))==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    return ok;
}
bool forget() {
    nvs_handle_t h;
    if (nvs_open("pocket_home",NVS_READWRITE,&h)!=ESP_OK) return false;
    bool ok=nvs_erase_key(h,"profile")==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    return ok;
}
int count() { return total; }
const char* name(int i) { return names[i]; }
bool saved() { return known; }
void scan(bool ready) {
    clearCredentials();
    mode=Mode::List;
    Temporary p;
    known=load(p.data);
    total=0;
    if (known) strcpy(names[total++],p.data.ssid);
    if (!ready || esp_wifi_set_mode(WIFI_MODE_STA)!=ESP_OK || esp_wifi_start()!=ESP_OK) return;
    if (esp_wifi_scan_start(nullptr,true)==ESP_OK) {
        wifi_ap_record_t ap{};
        while (total<25 && esp_wifi_scan_get_ap_record(&ap)==ESP_OK) {
            if (ap.authmode!=WIFI_AUTH_WPA2_PSK && ap.authmode!=WIFI_AUTH_WPA_WPA2_PSK &&
                ap.authmode!=WIFI_AUTH_WPA2_WPA3_PSK && ap.authmode!=WIFI_AUTH_WPA3_PSK) continue;
            const char* s=reinterpret_cast<const char*>(ap.ssid);
            bool skip=!*s;
            for (int i=0;i<total;++i) if (!strcmp(names[i],s)) skip=true;
            if (!skip) strcpy(names[total++],s);
        }
    }
    esp_wifi_clear_ap_list();
    esp_wifi_stop();
}
void choose(int i,bool retype) {
    clearCredentials();
    if (i<0 || i>=total) { mode=Mode::Network; return; }
    strcpy(network,names[i]);
    Temporary p;
    if (!retype && !i && known && load(p.data) && !strcmp(network,p.data.ssid)) {
        strcpy(password,p.data.key);
        mode=Mode::Home;
    } else mode=Mode::Password;
}
void cancel() {
    closeUsb();
    clearCredentials();
}
bool usb() {
    cancel();
    flags=fcntl(STDIN_FILENO,F_GETFL);
    if (flags<0 || fcntl(STDIN_FILENO,F_SETFL,flags|O_NONBLOCK)<0) { closeUsb(); return false; }
    snprintf(token,sizeof(token),"%08x",unsigned(esp_random()));
    mode=Mode::Usb;
    deadline=esp_timer_get_time()+120000000;
    announce=0;
    return true;
}
bool poll() {
    if (mode!=Mode::Usb) return false;
    auto now=esp_timer_get_time();
    if (now>=deadline) { cancel(); return true; }
    if (now>=announce) {
        printf("ADV-HOME-1 %s\n",token);
        fflush(stdout);
        announce=now+1000000;
    }
    char c;
    for (int i=0;i<256 && read(STDIN_FILENO,&c,1)==1;++i) {
        if (c=='\n') {
            if (receive()) {
                closeUsb();
                mode=Mode::Review;
                puts("ADV-HOME-REVIEW");
                fflush(stdout);
                return true;
            }
            used=0;
            mbedtls_platform_zeroize(packet,sizeof(packet));
        } else if (used<sizeof(packet)-1 && (c==':' || (c>='0' && c<='9') || (c>='a' && c<='f'))) {
            packet[used++]=c;
        } else { cancel(); return true; }
    }
    return false;
}
}
