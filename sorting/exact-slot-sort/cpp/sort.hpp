#pragma once
#include "grid.hpp"
namespace sorting_research {
inline Route grid_sort(Keys& keys) {
    const std::size_t n = keys.size();
    if (n < 2) return Route::trivial;
    const auto [lo, hi] = extrema(keys);
    const Grid grid = fit_grid(lo, hi, n);
    if (grid.bin(hi) != n - 1) {
        std::sort(keys.begin(), keys.end());
        return Route::range_fallback;
    }

    // Until success, the input remains intact for the comparison fallback.
    std::vector<unsigned char> occupied(n, 0);
    auto placed = std::make_unique_for_overwrite<Key[]>(n);
    for (Key x : keys) {
        const auto slot = grid.bin(x);
        if (occupied[slot]) {
            std::sort(keys.begin(), keys.end());
            return Route::collision_fallback;
        }
        occupied[slot] = 1;
        placed[slot] = x;
    }
    std::copy_n(placed.get(), n, keys.begin());
    return Route::placed;
}


} // namespace sorting_research
