#pragma once
#include <esp_http_server.h>
#include <esp_wifi.h>

namespace wireless {
using Handler = esp_err_t (*)(httpd_req_t*);
enum class Mode { Direct, List, Forget, Unlink, Usb, Review, Network, Password, Home };
extern Mode mode;
extern char network[33], password[64], fingerprint[13], pin[9];
bool home();
bool edit(char c, bool erase, bool next);
void clearCredentials();
esp_err_t serve(httpd_handle_t* server, httpd_config_t config);
void stop(httpd_handle_t server);
esp_err_t gate(httpd_req_t* req);
esp_err_t receive(httpd_req_t* req);
bool closeGate();
bool receiving();
bool staged();
bool work();
int progress();
const char* digest();
bool activate();
void cancel();
bool pending();
bool confirm();
void rollback();
}
