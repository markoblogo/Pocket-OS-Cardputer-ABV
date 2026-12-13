#include "persistence.h"

#include <cerrno>
#include <cstdio>
#include <cstring>
#include <unistd.h>

namespace abvx {
namespace {

void setError(std::string* err, const char* stage)
{
    if (err) *err = std::string(stage) + ": " + std::to_string(errno);
}

void keepNewest(std::vector<std::string>* events)
{
    if (events->size() <= kEventLogMaxEntries) return;
    events->erase(events->begin(), events->end() - kEventLogMaxEntries);
}

}  // namespace

bool loadEventLog(const char* path, std::vector<std::string>* events, std::string* err)
{
    if (!path || !events) {
        errno = EINVAL;
        setError(err, "args");
        return false;
    }
    events->clear();
    const std::string backup = std::string(path) + ".BAK";
    if (access(path, F_OK) != 0 && errno == ENOENT && access(backup.c_str(), F_OK) == 0) {
        if (std::rename(backup.c_str(), path) != 0) {
            setError(err, "recover");
            return false;
        }
    }
    FILE* file = std::fopen(path, "rb");
    if (!file) {
        if (errno == ENOENT) return true;
        setError(err, "open");
        return false;
    }
    char line[192];
    while (std::fgets(line, sizeof(line), file)) {
        size_t len = std::strlen(line);
        while (len && (line[len - 1] == '\n' || line[len - 1] == '\r')) line[--len] = '\0';
        if (len) events->emplace_back(line, len);
        keepNewest(events);
    }
    const bool read_ok = !std::ferror(file);
    const int read_errno = errno;
    const bool close_ok = std::fclose(file) == 0;
    if (!read_ok || !close_ok) {
        errno = read_errno ? read_errno : EIO;
        setError(err, read_ok ? "close" : "read");
        return false;
    }
    return true;
}

bool mergeEventLog(const char* path, const char* temp_path,
                   const std::vector<std::string>& pending,
                   std::vector<std::string>* merged, std::string* err)
{
    if (!path || !temp_path || !merged) {
        errno = EINVAL;
        setError(err, "args");
        return false;
    }
    if (!loadEventLog(path, merged, err)) return false;
    merged->insert(merged->end(), pending.begin(), pending.end());
    keepNewest(merged);

    FILE* file = std::fopen(temp_path, "wb");
    if (!file) {
        setError(err, "temp open");
        return false;
    }
    bool ok = true;
    for (const std::string& event : *merged) {
        if (std::fwrite(event.data(), 1, event.size(), file) != event.size() ||
            std::fwrite("\n", 1, 1, file) != 1) {
            ok = false;
            break;
        }
    }
    if (ok && std::fflush(file) != 0) ok = false;
    if (ok && fsync(fileno(file)) != 0) ok = false;
    if (std::fclose(file) != 0) ok = false;
    if (!ok) {
        setError(err, "temp write");
        std::remove(temp_path);
        return false;
    }
    return commitStagedFile(path, temp_path, err);
}

bool restoreMissing(const char* path)
{
    if (access(path, F_OK) == 0) return true;
    if (errno != ENOENT) return false;
    const auto backup = std::string(path) + ".BAK";
    if (access(backup.c_str(), F_OK) != 0) return errno == ENOENT;
    return std::rename(backup.c_str(), path) == 0;
}

bool commitStagedFile(const char* path, const char* temp_path, std::string* err)
{
    if (!restoreMissing(path)) return false;
    // Keep the last committed generation through the FAT/SPIFFS rename gap.
    const std::string backup = std::string(path) + ".BAK";
    if (std::remove(backup.c_str()) != 0 && errno != ENOENT) {
        setError(err, "backup remove");
        return false;
    }
    if (std::rename(path, backup.c_str()) != 0 && errno != ENOENT) {
        setError(err, "backup");
        return false;
    }
    if (std::rename(temp_path, path) != 0) {
        setError(err, "rename");
        restoreMissing(path);
        return false; // Keep both backup and staged data for recovery.
    }
    return true;
}

}  // namespace abvx
