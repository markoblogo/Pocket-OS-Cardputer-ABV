#pragma once

#include <cctype>
#include <cstdint>
#include <string>

namespace reader_catalog {

struct Entry {
    std::string filename;
    std::string label;
    std::string identity;
};

inline std::string asciiLabel(const std::string& input)
{
    static const char* const cyrillic[] = {
        "A", "B", "V", "G", "D", "E", "Zh", "Z", "I", "Y", "K", "L", "M", "N", "O", "P",
        "R", "S", "T", "U", "F", "Kh", "Ts", "Ch", "Sh", "Sch", "", "Y", "", "E", "Yu", "Ya",
        "a", "b", "v", "g", "d", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p",
        "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"
    };
    std::string out;
    for (size_t i = 0; i < input.size();) {
        const auto first = static_cast<unsigned char>(input[i++]);
        uint32_t cp = first;
        if ((first & 0xe0) == 0xc0 && i < input.size()) {
            const auto second = static_cast<unsigned char>(input[i]);
            if ((second & 0xc0) != 0x80) continue;
            ++i;
            cp = ((first & 0x1f) << 6) | (second & 0x3f);
        } else if ((first & 0xf0) == 0xe0 && i + 1 < input.size()) {
            const auto second = static_cast<unsigned char>(input[i]);
            const auto third = static_cast<unsigned char>(input[i + 1]);
            if ((second & 0xc0) != 0x80 || (third & 0xc0) != 0x80) continue;
            i += 2;
            cp = ((first & 0x0f) << 12) | ((second & 0x3f) << 6) | (third & 0x3f);
        } else if (first >= 0x80) {
            continue;
        }
        if (cp >= 0x410 && cp <= 0x44f) out += cyrillic[cp - 0x410];
        else if (cp >= 32 && cp < 127 && cp != '|') out.push_back(static_cast<char>(cp));
        else switch (cp) {
            case 0x401: out += "Yo"; break; case 0x451: out += "yo"; break;
            case 0x404: out += "Ye"; break; case 0x454: out += "ye"; break;
            case 0x406: out += "I"; break; case 0x456: out += "i"; break;
            case 0x407: out += "Yi"; break; case 0x457: out += "yi"; break;
            case 0x490: out += "G"; break; case 0x491: out += "g"; break;
            case 0xc0: case 0xc1: case 0xc2: case 0xc4: out += "A"; break;
            case 0xc7: out += "C"; break;
            case 0xc8: case 0xc9: case 0xca: case 0xcb: out += "E"; break;
            case 0xce: case 0xcf: out += "I"; break;
            case 0xd4: case 0xd6: out += "O"; break;
            case 0xd9: case 0xdb: case 0xdc: out += "U"; break;
            case 0xe0: case 0xe1: case 0xe2: case 0xe4: out += "a"; break;
            case 0xe7: out += "c"; break;
            case 0xe8: case 0xe9: case 0xea: case 0xeb: out += "e"; break;
            case 0xee: case 0xef: out += "i"; break;
            case 0xf4: case 0xf6: out += "o"; break;
            case 0xf9: case 0xfb: case 0xfc: out += "u"; break;
            case 0x2013: case 0x2014: out += "-"; break;
            case 0x2019: out += "'"; break;
            case 0xa0: out += ' '; break;
            default: break;
        }
    }
    const auto start = out.find_first_not_of(' ');
    return start == std::string::npos ? "" : out.substr(start, out.find_last_not_of(' ') - start + 1);
}

inline std::string filenameKey(std::string filename)
{
    for (char& c : filename) c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    return filename;
}

inline bool parseIndexLine(const std::string& line, Entry* entry)
{
    if (!entry) return false;
    const size_t a = line.find('|');
    const size_t b = a == std::string::npos ? a : line.find('|', a + 1);
    const size_t c = b == std::string::npos ? b : line.find('|', b + 1);
    if (a == std::string::npos || b == std::string::npos || c == std::string::npos) return false;
    const std::string name = line.substr(0, a);
    if (name.empty() || name.size() > 255 || name.find_first_of("/\\\r\n") != std::string::npos ||
        name == "." || name == "..") return false;
    const std::string key = filenameKey(name);
    if (key.size() < 5 || key.substr(key.size() - 4) != ".TXT") return false;
    std::string title = asciiLabel(line.substr(a + 1, b - a - 1));
    const size_t d = line.find('|', c + 1);
    const std::string author = asciiLabel(line.substr(c + 1, d - c - 1));
    entry->identity.clear();
    if (d != std::string::npos) {
        const auto id = line.substr(d + 1, line.find_first_of("\r\n", d + 1) - d - 1);
        if (id.size() == 64 && id.find_first_not_of("0123456789abcdef") == std::string::npos)
            entry->identity = "#" + id.substr(0, 24);
    }
    if (title.empty()) title = asciiLabel(name.substr(0, name.size() - 4));
    if (title.empty()) title = name;
    entry->filename = key;
    entry->label = title + (author.empty() ? "" : " - " + author);
    return true;
}

inline std::string marquee(const std::string& text, size_t width, uint32_t elapsed_ms)
{
    if (text.size() <= width) return text;
    const std::string loop = text + "   ";
    const size_t offset = elapsed_ms < 800 ? 0 : ((elapsed_ms - 800) / 180) % loop.size();
    std::string result;
    result.reserve(width);
    for (size_t i = 0; i < width; ++i) result.push_back(loop[(offset + i) % loop.size()]);
    return result;
}

inline bool keepAwake(bool on_speed_screen, bool paused)
{
    return on_speed_screen && !paused;
}
} // namespace reader_catalog
