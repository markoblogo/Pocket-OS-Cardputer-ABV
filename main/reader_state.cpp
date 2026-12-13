#include "reader_state.h"
#include "persistence.h"
#include <cstdio>
#include <unistd.h>
namespace reader_state {
bool save(const char* path, const char* temp, const std::string& last,
          const Lines& lines, const Offsets& offsets) {
    if (!abvx::restoreMissing(path)) return false;
    FILE* f = fopen(temp, "wb");
    if (!f) return false;
    bool ok = last.empty() || fprintf(f, "LAST|%s\n", last.c_str()) > 0;
    for (const auto& item : lines)
        if (fprintf(f, "BMK|%s|%d\n", item.first.c_str(), item.second) < 0) ok = false;
    for (const auto& item : offsets)
        if (fprintf(f, "SBK2|%s|%lu\n", item.first.c_str(), static_cast<unsigned long>(item.second)) < 0) ok = false;
    if (fflush(f) != 0 || fsync(fileno(f)) != 0) ok = false;
    if (fclose(f) != 0) ok = false;
    return ok && abvx::commitStagedFile(path, temp);
}
}
