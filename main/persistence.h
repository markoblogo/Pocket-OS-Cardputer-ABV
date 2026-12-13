#pragma once

#include <cstddef>
#include <string>
#include <vector>

namespace abvx {

constexpr size_t kEventLogMaxEntries = 64;

// FAT/SPIFFS rename may not replace an existing destination. Keep the previous
// committed generation in .BAK until the verified staged file is installed.
bool restoreMissing(const char* path);
bool commitStagedFile(const char* path, const char* temp_path, std::string* err = nullptr);

// POSIX-only event log helpers. The caller owns filesystem mounting and
// decides when writes are safe relative to audio and removable SD activity.
bool loadEventLog(const char* path, std::vector<std::string>* events, std::string* err = nullptr);
bool mergeEventLog(const char* path, const char* temp_path,
                   const std::vector<std::string>& pending,
                   std::vector<std::string>* merged,
                   std::string* err = nullptr);

}  // namespace abvx
