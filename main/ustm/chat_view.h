#pragma once
#include <cstddef>
#include <cstring>

namespace pocket_ai {
// ASCII only. At 19 columns, each pair of wrapped lines consumes at least
// 20 bytes (including a separator). The question and reply are capped at 32/192.
struct ChatView {
    static constexpr int columns = 19, visible = 4;
    struct Line { const char* text; int length; };
    Line lines[26]{};
    int count = 0, questions = 0;

    void append(const char* p) {
        while (*p && count < 26) {
            while (*p == ' ') ++p;
            if (!*p) break;
            int n = int(std::strlen(p));
            if (n > columns) {
                n = columns;
                while (n && p[n] != ' ') --n;
                if (!n) n = columns;
            }
            lines[count++] = {p,n};
            p += n;
        }
    }

    ChatView(const char* question, const char* reply) {
        append(question);
        questions = count;
        append(reply);
    }

    int last() const { return count > visible ? count - visible : 0; }
};
}
