#pragma once
#include <cstddef>
struct LibraryPage {
    size_t number = 0;
    bool more = false;
    bool move(char key) {
        if (key == 'n' && more) ++number;
        else if (key == 'p' && number) --number;
        else return false;
        return true;
    }
    bool include(size_t ordinal, size_t limit) {
        if (ordinal >= (number + 1) * limit) more = true;
        return ordinal / limit == number;
    }
};
