#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <string>

namespace upload_stream {
constexpr size_t block = 4096;
constexpr size_t batch = 8 * block;

inline bool visual(const std::string& path) {
    return path.rfind("/video/", 0)==0 || path.rfind("/gallery/", 0)==0;
}

inline bool prepared(const std::string& path) {
    const bool video = path.rfind("/video/", 0)==0;
    const size_t start = video ? 7 : 9;
    return visual(path) && path.size()==start+12 &&
           path.compare(start+8,4,video ? ".PAV" : ".JPG")==0 &&
           path.find_first_not_of("0123456789ABCDEF",start)==start+8;
}

inline bool media(const std::string& path) {
    // Only Companion-managed data files, never indexes, notes or arbitrary paths.
    if (prepared(path)) return true;
    if (path.size() != 16) return false;
    const bool song = path.compare(0, 8, "/music/M") == 0 && path.compare(12, 4, ".MP3") == 0;
    const bool book = path.compare(0, 8, "/books/B") == 0 && path.compare(12, 4, ".TXT") == 0;
    return (song || book) && path.find_first_not_of("0123456789", 8) == 12;
}

inline FILE* openPart(const char* path, size_t offset) {
    if (!offset) return fopen(path, "wb");
    // Never create a sparse file or truncate a different checkpoint.
    FILE* file = fopen(path, "r+b");
    if (file && (fseek(file, 0, SEEK_END) != 0 || ftell(file) != static_cast<long>(offset))) {
        fclose(file);
        return nullptr;
    }
    return file;
}

enum class Result { Done, Interrupted, Rejected };

// One HTTP body, multiple synchronous main-loop handoffs. No second payload buffer.
template<class Read, class Commit>
Result receive(unsigned char* buffer, size_t count, Read read, Commit commit) {
    while (count) {
        const size_t n = std::min(count, block);
        size_t used = 0;
        while (used < n) {
            const int got = read(buffer + used, n - used);
            if (got <= 0 || static_cast<size_t>(got) > n - used) return Result::Interrupted;
            used += got;
        }
        if (!commit(n)) return Result::Rejected;
        count -= n;
    }
    return Result::Done;
}
}
