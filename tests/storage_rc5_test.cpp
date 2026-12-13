#include "note_store.h"
#include "reader_state.h"
#include "library_page.h"
#include "reader_catalog.h"
#include <cassert>
#include <fstream>
int main(int argc, char** argv) {
    assert(argc == 2);
    std::string file = std::string(argv[1]) + "/note.txt", body;
    for (int n : {511,512,513}) {
        std::ofstream(file) << std::string(n, 'a') << "\r\n";
        assert(note_store::editable(file, body, nullptr) == (n <= 512));
    }
    for (auto text : {"POCKET_PLAUD_SESSION", "a\nb", "é"}) {
        std::ofstream(file) << text;
        assert(!note_store::editable(file, body, nullptr));
    }
    std::ofstream(file) << "before";
    assert(!note_store::replace(file,"other","bad",nullptr));
    assert(note_store::replace(file,"before","after",nullptr));
    assert(note_store::editable(file,body,nullptr) && body=="after");
    reader_catalog::Entry e;
    assert(reader_catalog::parseIndexLine("B0001.TXT|Title|en|Author|" + std::string(64,'a'), &e));
    assert(e.identity.size()==25);
    reader_state::Lines marks{{"B0001.TXT",42}};
    reader_state::migrate(marks,"B0001.TXT",e.identity);
    assert(marks.size()==1 && marks.at(e.identity)==42);
    assert(reader_state::save(file.c_str(),(file+".NEW").c_str(),"B0001.TXT",marks,{}));
    for (int count : {255,256,257,500}) {
        LibraryPage page;
        int seen=0;
        do {
            page.more=false;
            for(int i=0;i<count;++i) seen+=page.include(i,256);
        } while(page.move('n'));
        assert(seen==count && page.move('p')==(count>256));
    }
}
