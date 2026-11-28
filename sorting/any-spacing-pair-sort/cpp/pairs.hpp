#ifndef ALGORITHMS_SORT_PAIRS_HPP
#define ALGORITHMS_SORT_PAIRS_HPP
#include "grid.hpp"
namespace sorting_research {
// The callable maps every input key into [0, bins). Only occupied words are read.
template <typename Address>
Route scatter_pairs(Keys& keys, std::size_t bins, const Address& address) {
    std::vector<unsigned char> counts(bins, 0);
    auto first = std::make_unique_for_overwrite<Key[]>(bins);
    auto second = std::make_unique_for_overwrite<Key[]>(bins);
    bool has_pair = false;
    for (Key x : keys) {
        const std::size_t b = address(x);
        switch (counts[b]) {
        case 0:
            first[b] = x;
            counts[b] = 1;
            break;
        case 1:
            second[b] = x;
            counts[b] = 2;
            has_pair = true;
            break;
        default:
            std::sort(keys.begin(), keys.end());
            return Route::collision_fallback;
        }
    }
    // With n distinct occupied addresses and n available bins, every slot is full.
    if (!has_pair && bins == keys.size()) {
        std::copy_n(first.get(), bins, keys.begin());
        return Route::placed;
    }
    auto out = keys.begin();
    for (std::size_t b = 0; b < bins; ++b) {
        if (counts[b] == 1) {
            *out++ = first[b];
        } else if (counts[b] == 2) {
            *out++ = std::min(first[b], second[b]);
            *out++ = std::max(first[b], second[b]);
        }
    }
    return has_pair ? Route::pairs : Route::placed;
}
} // namespace sorting_research

#endif
