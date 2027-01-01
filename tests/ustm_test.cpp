#include "ustm/session.h"
#include "ustm/chat_view.h"
#include <string>
#include <cassert>
#include <cstdio>

int main() {
    using pocket_ai::ChatView;
    for (int word=1;word<=32;++word) {
        const std::string question(32,'q');
        std::string reply;
        while (reply.size()<192) reply+=std::string(word,'x')+" ";
        reply.resize(192);
        const ChatView view(question.c_str(),reply.c_str());
        assert(view.questions==2 && view.count==view.last()+ChatView::visible);
        std::string displayed;
        for (int i=0;i<view.count;++i) {
            const auto& line=view.lines[i];
            assert(line.length>0 && line.length<=19);
            displayed.append(line.text,line.length);
        }
        std::string expected;
        for(char c:question+reply) if(c!=' ') expected+=c;
        std::string actual;
        for(char c:displayed) if(c!=' ') actual+=c;
        assert(expected==actual);
    }
    assert(ChatView("Hi","A short reply").last()==0);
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
