#include "reader_catalog.h"

#include <cassert>
#include <string>

int main()
{
    using namespace reader_catalog;
    Entry entry;
    assert(parseIndexLine("B0001.TXT|Pride and Prejudice|epub|Jane Austen\r\n", &entry));
    assert(entry.filename == "B0001.TXT");
    assert(entry.label == "Pride and Prejudice - Jane Austen");
    assert(parseIndexLine("b0002.txt|Kobzar|fb2|Тарас Шевченко", &entry));
    assert(entry.filename == "B0002.TXT");
    assert(entry.label == "Kobzar - Taras Shevchenko");
    assert(parseIndexLine("B0003.TXT|Майстер і Маргарита|txt|", &entry));
    assert(entry.label == "Mayster i Margarita");
    assert(parseIndexLine("B0004.TXT||txt|", &entry));
    assert(entry.label == "B0004");
    assert(!parseIndexLine("B0005.TXT|truncated", &entry));
    assert(!parseIndexLine("../evil.txt|Title|txt|Author", &entry));
    assert(asciiLabel("Émile Zola — L'Étranger") == "Emile Zola - L'Etranger");
    assert(marquee("Long book title", 6, 0) == "Long b");
    assert(marquee("Long book title", 6, 799) == "Long b");
    assert(marquee("Long book title", 6, 980) == "ong bo");
    assert(marquee("Short", 6, 10000) == "Short");
    assert(keepAwake(true, false));
    assert(!keepAwake(true, true));
    assert(!keepAwake(false, false));
}
