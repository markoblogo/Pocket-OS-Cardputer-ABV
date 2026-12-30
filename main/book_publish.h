#pragma once
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

namespace book_publish {
// Reserved exclusively for the interval between the two FAT renames.
// The card-reader mirror owns BOOKS.BAK independently.
inline std::string journal(const char* previous) {
    std::string name(previous);
    return name.substr(0, name.size()-3) + "TXN";
}

inline bool recover(const char* index, const char* previous) {
    struct stat st{};
    const auto marker = journal(previous);
    if (stat(marker.c_str(), &st) != 0) return errno == ENOENT;
    if (!S_ISREG(st.st_mode) || st.st_size != 0) return false;
    if (stat(previous, &st) != 0) return errno == ENOENT && unlink(marker.c_str()) == 0;
    if (!S_ISREG(st.st_mode)) return false;
    if (stat(index, &st) == 0) return S_ISREG(st.st_mode) && st.st_size > 0 && unlink(previous) == 0 && unlink(marker.c_str()) == 0;
    return errno == ENOENT && rename(previous, index) == 0 && unlink(marker.c_str()) == 0;
}

inline bool replace(const char* index, const char* previous, const char* staged) {
    struct stat st{};
    if (stat(previous, &st) == 0 || errno != ENOENT) return false;
    const auto marker = journal(previous);
    int fd = open(marker.c_str(), O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || close(fd) != 0) return false;
    if (rename(index, previous) != 0) {
        unlink(marker.c_str());
        return false;
    }
    if (rename(staged, index) != 0) {
        recover(index, previous);
        return false;
    }
    // A failed cleanup is retried at the next scan.
    recover(index, previous);
    return true;
}
}
