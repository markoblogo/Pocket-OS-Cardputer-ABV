#include "home_pair.h"
#include <cstdio>
#include <cstring>
#include <esp_random.h>
#include <esp_timer.h>
#include <lwip/sockets.h>
#include <mbedtls/platform_util.h>
extern "C" {
#include <mbedtls/constant_time.h>
}
#include <nvs.h>

namespace pairing {
namespace {
int fd=-1;
int64_t nextPoll;
char digest[65], bearer[65];
void hex(char* dest, const unsigned char* bytes) {
    for (int i=0;i<32;++i) snprintf(dest+2*i,3,"%02x",bytes[i]);
}
}
Identity::~Identity() { mbedtls_platform_zeroize(this,sizeof(*this)); }
bool load(Identity& id) {
    nvs_handle_t h;
    if (nvs_open("pocket_home",NVS_READONLY,&h)!=ESP_OK) return false;
    size_t n=sizeof(id);
    auto rc=nvs_get_blob(h,"pair_v1",&id,&n);
    nvs_close(h);
    return rc==ESP_OK && n==sizeof(id) && id.certSize && id.certSize<=sizeof(id.cert)
        && id.keySize && id.keySize<=sizeof(id.key) && strnlen(id.token,65)==64;
}
bool save(Identity& id) {
    nvs_handle_t h;
    if (nvs_open("pocket_home",NVS_READWRITE,&h)!=ESP_OK) return false;
    unsigned char bytes[32];
    esp_fill_random(bytes,sizeof(bytes));
    hex(id.token,bytes);
    mbedtls_platform_zeroize(bytes,sizeof(bytes));
    bool ok=nvs_set_blob(h,"pair_v1",&id,sizeof(id))==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    return ok;
}
bool forget() {
    nvs_handle_t h;
    auto rc=nvs_open("pocket_home",NVS_READWRITE,&h);
    if (rc!=ESP_OK) return false;
    rc=nvs_erase_key(h,"pair_v1");
    bool ok=rc==ESP_ERR_NVS_NOT_FOUND || (rc==ESP_OK && nvs_commit(h)==ESP_OK);
    nvs_close(h);
    return ok;
}
void begin(const unsigned char* hash,const char* token) {
    hex(digest,hash);
    strcpy(bearer,token);
    fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
    if (fd<0) return;
    sockaddr_in local{};
    local.sin_family=AF_INET;
    local.sin_port=htons(43821);
    if (bind(fd,reinterpret_cast<sockaddr*>(&local),sizeof(local))<0) {
        close(fd);
        fd=-1;
    }
}
void stop() {
    if (fd>=0) close(fd);
    fd=-1;
    mbedtls_platform_zeroize(bearer,sizeof(bearer));
}
// This is an address hint only. Trust comes from the full TLS certificate pin.
void poll() {
    if (fd<0) return;
    auto now=esp_timer_get_time();
    if (now<nextPoll) return;
    nextPoll=now+50000;
    sockaddr_in peer{};
    socklen_t len=sizeof(peer);
    char request[48]{};
    int n=recvfrom(fd,request,sizeof(request)-1,MSG_DONTWAIT,reinterpret_cast<sockaddr*>(&peer),&len);
    if (n!=27 || memcmp(request,"POCKET-ADV ",11) ||
        strspn(request+11,"0123456789abcdef")!=16) return;
    char reply[96];
    int size=snprintf(reply,sizeof(reply),"%s %s",request,digest);
    sendto(fd,reply,size,MSG_DONTWAIT,reinterpret_cast<sockaddr*>(&peer),len);
}
bool trusted(httpd_req_t* req) {
    char value[65]{};
    bool ok=bearer[0] && httpd_req_get_hdr_value_str(req,"X-Pocket-Link",value,sizeof(value))==ESP_OK
        && mbedtls_ct_memcmp(value,bearer,64)==0;
    mbedtls_platform_zeroize(value,sizeof(value));
    return ok;
}
esp_err_t pair(httpd_req_t* req) {
    if (!bearer[0]) return httpd_resp_send_err(req,HTTPD_500_INTERNAL_SERVER_ERROR,"Pairing unavailable");
    httpd_resp_set_hdr(req,"Cache-Control","no-store");
    return httpd_resp_send(req,bearer,64);
}
}
