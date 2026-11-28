#pragma once
#include "pairs.hpp"
namespace sorting_research {
inline Route mean_width_pair_sort(Keys& keys) {
    if (keys.size() < 2) return Route::trivial;
    const auto [lo, hi] = extrema(keys);
    const Key width = (hi-lo) / keys.size() + 1;
    const auto address = [lo,width](Key x) { return (x-lo) / width; };
    return scatter_pairs(keys, address(hi) + 1, address);
}
} // namespace sorting_research
