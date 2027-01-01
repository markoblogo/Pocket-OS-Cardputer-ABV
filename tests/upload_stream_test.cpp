#include "upload_stream.h"
#include <cassert>
#include <cstring>

int main(int argc, char** argv) {
    using namespace upload_stream;
    assert(argc == 2);
    assert(media("/video/1234ABCD.PAV") && media("/gallery/ABCDEF12.JPG"));
    for (auto path : {"/video/INDEX.TXT", "/gallery/1234ABCD.PAV", "/gallery/1234ABCG.JPG",
                      "/video/X/12345678.PAV", "/video/1234567.PAV", "/video/12345678.PAV/"})
        assert(!media(path));
    assert(media("/music/M0001.MP3") && media("/books/B9999.TXT"));
    for (auto path : {"/books/BOOKS.IDX", "/music/INDEX.TXT", "/books/B01x1.TXT",
                      "/notes/B0001.TXT", "/music/M0001.TMP", "/music/M0001.MP3/"})
        assert(!media(path));
    unsigned char buf[block];
    const auto path = std::string(argv[1]) + "/ABVXUP.TMP";
    auto file = openPart(path.c_str(), 0);
    assert(file);
    size_t available = 2 * block + 123;
    auto read = [&](unsigned char* dest, size_t n) {
        n = std::min({n, available, size_t(313)});
        memset(dest, 7, n);
        available -= n;
        return int(n);
    };
    auto write = [&](size_t n) {
        return n <= block && fwrite(buf, 1, n, file) == n;
    };
    assert(receive(buf, batch, read, write) == Result::Interrupted);
    assert(!fclose(file));
    assert(!openPart(path.c_str(), block) && !openPart(path.c_str(), 3*block));
    file = openPart(path.c_str(), 2*block);
    assert(file);
    available = batch + 33;
    assert(receive(buf, available, read, write) == Result::Done);
    assert(ftell(file) == long(2*block + batch + 33));
    assert(!fclose(file));
    available = batch;
    assert(receive(buf, batch, read, [](size_t){return false;}) == Result::Rejected);
    assert(available == batch-block);
}
