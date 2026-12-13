#pragma once
#include <map>
#include <string>
namespace reader_state {
using Lines = std::map<std::string, int>;
using Offsets = std::map<std::string, size_t>;
bool save(const char* path, const char* temp, const std::string& last,
          const Lines& lines, const Offsets& offsets);
template<class Map>
void migrate(Map& marks, const std::string& name, const std::string& key) {
    if (name == key) return;
    auto old = marks.find(name);
    if (old == marks.end()) return;
    marks.emplace(key, old->second);
    marks.erase(old);
}
}
