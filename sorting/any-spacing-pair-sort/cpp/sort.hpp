#pragma once
#include "pairs.hpp"
namespace sorting_research {
inline Route any_spacing_pair_sort(Keys& keys) {
    if (keys.size() < 2) return Route::trivial;
    const auto [lo, hi] = extrema(keys);
    const Key mean_plus_one = (hi-lo) / keys.size() + 1;
    const auto shift = static_cast<unsigned>(std::bit_width(mean_plus_one) - 1);
    const Grid g{shift, lo >> shift};
    const auto address = [g](Key x) { return g.bin(x); };
    return scatter_pairs(keys, address(hi) + 1, address);
}
} // namespace sorting_research
