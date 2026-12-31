#pragma once
#include <esp_http_server.h>
#include <cstddef>
namespace pairing {
struct Identity {
    uint16_t certSize, keySize;
    unsigned char cert[512], key[192];
    char token[65];
    ~Identity();
};
bool load(Identity& id);
bool save(Identity& id);
bool forget();
void begin(const unsigned char* hash, const char* token);
void stop();
void poll();
bool trusted(httpd_req_t* req);
esp_err_t pair(httpd_req_t* req);
}
