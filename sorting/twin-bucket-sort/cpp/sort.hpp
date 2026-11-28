#pragma once
#include "pairs.hpp"
namespace sorting_research {
inline Route twin_bucket_sort(Keys& keys) {
    if (keys.size() < 2) return Route::trivial;
    const auto [lo, hi] = extrema(keys);
    const auto g = fit_grid(lo, hi, keys.size());
    const auto address = [g](Key x) { return g.bin(x); };
    return scatter_pairs(keys, address(hi) + 1, address);
}
} // namespace sorting_research
