#include "transfer_security.h"

#include <cassert>
#include <cstring>
#include <cstdio>

int main()
{
    char ssid[20] = {};
    assert(generateTransferSSID(ssid, sizeof(ssid), 0x1234abcd));
    assert(std::strcmp(ssid, "ABVX-Cardputer-ABCD") == 0);
    assert(generateTransferSSID(ssid, sizeof(ssid), 1));
    assert(std::strcmp(ssid, "ABVX-Cardputer-0001") == 0);
    assert(!generateTransferSSID(ssid, 19, 1));
    assert(!generateTransferSSID(nullptr, 20, 1));
    char password[16] = {};
    assert(generateTransferPassword(password, sizeof(password), 0x12ab34cd));
    assert(std::strcmp(password, "abvx12ab34cd") == 0);

    char too_small[12] = {};
    assert(!generateTransferPassword(too_small, sizeof(too_small), 1));
    assert(too_small[0] == '\0');

    assert(!generateTransferPassword(nullptr, 0, 1));
    std::puts("Transfer security: OK");
}
