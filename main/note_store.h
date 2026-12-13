#pragma once
#include <string>
namespace note_store {
bool editable(const std::string& path, std::string& body, std::string* err);
bool replace(const std::string& path, const std::string& original, const std::string& body, std::string* err);
}
