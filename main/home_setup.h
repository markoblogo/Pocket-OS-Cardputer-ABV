#pragma once
namespace setupwifi {
void scan(bool ready);
int count();
const char* name(int i);
bool saved();
void choose(int i, bool retype);
bool forget();
bool remember();
bool usb();
void cancel();
bool poll();
}
