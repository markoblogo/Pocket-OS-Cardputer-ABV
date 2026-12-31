#include "book_publish.h"
#include <cassert>
#include <fstream>
#include <string>
int main(int argc, char** argv) {
    assert(argc == 2 && chdir(argv[1]) == 0);
    const char *idx = "BOOKS.IDX", *prev = "ABVXIDX.BAK", *stage = "ABVXUP.TMP";
    auto read = [&]() { std::string s; std::ifstream(idx) >> s; return s; };
    std::ofstream(idx) << "old";
    assert(!book_publish::replace(idx, prev, stage) && read()=="old");
    std::ofstream(stage) << "new";
    assert(book_publish::replace(idx, prev, stage) && read()=="new");
    std::ofstream(prev) << "old";
    assert(book_publish::recover(idx, prev) && access(prev,F_OK)==0);
    assert(!book_publish::replace(idx, prev, stage));
    std::ofstream("ABVXIDX.TXN").close();
    unlink(idx);
    assert(book_publish::recover(idx, prev) && read()=="old");
    std::ofstream("ABVXIDX.TXN").close();
    std::ofstream(prev) << "previous";
    assert(book_publish::recover(idx, prev) && read()=="old" && access(prev,F_OK)!=0);
}
