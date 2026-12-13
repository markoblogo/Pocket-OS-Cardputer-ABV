#include "note_store.h"
#include "persistence.h"
#include <cstdio>
#include <unistd.h>

namespace note_store {
static bool fail(std::string* err, const char* message) {
    if (err) *err = message;
    return false;
}

bool editable(const std::string& path, std::string& body, std::string* err) {
    if (path.empty()) return fail(err, "No note");
    FILE* f = fopen(path.c_str(), "rb");
    if (!f) return fail(err, "Read failed");
    char bytes[515];
    size_t n = fread(bytes, 1, sizeof(bytes), f);
    bool ok = feof(f) && !ferror(f);
    if (fclose(f) != 0 || !ok) return fail(err, "Long or unreadable");
    if (n && bytes[n-1] == '\n') {
        --n;
        if (n && bytes[n-1] == '\r') --n;
    }
    std::string value(bytes, n);
    if (n > 512 || value.rfind("POCKET_PLAUD_SESSION", 0) == 0)
        return fail(err, "View only");
    for (unsigned char c : value)
        if (c < 32 || c > 126) return fail(err, "View only");
    body = value;
    return true;
}

bool replace(const std::string& path, const std::string& original, const std::string& body, std::string* err) {
    std::string current;
    if (!editable(path, current, err) || current != original) return fail(err, "Note changed");
    if (body.empty() || body.size() > 512) return fail(err, "Invalid length");
    const auto temp = path + ".NEW";
    FILE* f = fopen(temp.c_str(), "wb");
    if (!f) return fail(err, "SD open failed");
    bool ok = fwrite(body.data(), 1, body.size(), f) == body.size() &&
              fputc('\n', f) != EOF && fflush(f) == 0 && fsync(fileno(f)) == 0;
    if (fclose(f) != 0 || !ok || !editable(temp, current, err) || current != body)
        return fail(err, "Verify failed");
    return abvx::commitStagedFile(path.c_str(), temp.c_str(), err);
}
}
