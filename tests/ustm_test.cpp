#include "ustm/session.h"
#include <cassert>
#include <cstdio>

int main() {
    pocket_ai::Session s;
    assert(s.ready());
    auto type = [&](const char* text) { while (*text) s.key(*text++); };
    auto finish = [&] {
        for (int i = 0; i < 66 && s.busy; ++i) s.tick();
        assert(!s.busy);
    };
    type(" \n\b");
    assert(!s.busy && !s.input[0]);
    type("How are you doing today?x\b\n");
    finish();
    assert(!strcmp(s.answer, "I am fine. Why do you care?"));
    type("hi\n");
    s.tick();
    s.key('\n');
    assert(!s.busy);
    for (int i=0; i<50; ++i) s.key('z');
    assert(strlen(s.input)==32);
    s.key('\n');
    finish();
    for (int i=0; i<2; ++i) {
        type("hi\n");
        finish();
        assert(*s.answer && !strstr(s.answer, "<|"));
        assert(!strcmp(s.answer, "Don't just say things like that!"));
    }
    puts("Pocket AI offline inference: PASS");
}
