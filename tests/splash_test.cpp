#include <cassert>
#include <cstddef>
#include "splash_runs.h"

int main() {
    size_t i = 0;
    for (const auto& run : splash::runs) {
        assert(run.count);
        for (size_t j = 0; j < run.count; ++j) {
            assert(i < splash::pixels && image_data_logo[i] == run.color);
            ++i;
        }
    }
    assert(i == splash::pixels);
    static_assert(sizeof(splash::runs) < sizeof(image_data_logo) / 8);
}
