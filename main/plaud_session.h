#pragma once
#include <cstdint>
#include <string>
#include <vector>
namespace plaud {
struct Entry { uint32_t offset_ms; std::string text; bool marker; };
class Session {
 public:
  bool start(uint32_t now, const std::string& title);
  bool add(uint32_t now, const std::string& text);
  void stop(uint32_t now);
  bool save(const std::string& directory);
  std::string serialize() const;
  uint32_t elapsed(uint32_t now) const { return running ? now-start_ms : duration_ms; }
  bool running=false, exists=false, dirty=false;
  std::string title, id, filename, error;
  std::vector<Entry> entries;
 private:
  uint32_t start_ms=0, duration_ms=0;
  std::string saved_snapshot;
};
}
