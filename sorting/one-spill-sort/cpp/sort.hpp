#pragma once
#include "grid.hpp"
namespace sorting_research {
inline Route grid_one_spill(Keys& keys) {
    const std::size_t n = keys.size();
    if (n < 2) return Route::trivial;
    const auto [lo, hi] = extrema(keys);
    const Grid grid = fit_grid(lo, hi, n);
    if (grid.bin(hi) != n - 1) {
        std::sort(keys.begin(), keys.end());
        return Route::range_fallback;
    }
    std::vector<unsigned char> occupied(n, 0);
    auto placed = std::make_unique_for_overwrite<Key[]>(n);
    std::size_t double_cell = n;
    Key spill = 0;
    for (Key x : keys) {
        const auto slot = grid.bin(x);
        if (occupied[slot]) {
            if (double_cell != n) {
                std::sort(keys.begin(), keys.end());
                return Route::collision_fallback;
            }
            double_cell = slot;
            spill = x;
        } else {
            occupied[slot] = 1;
            placed[slot] = x;
        }
    }
    if (double_cell == n) {
        std::copy_n(placed.get(), n, keys.begin());
        return Route::placed;
    }

    const std::size_t hole = std::find(occupied.begin(), occupied.end(), 0) - occupied.begin();
    auto out = keys.begin();
    const auto copy_cells = [&](std::size_t begin, std::size_t end) {
        out = std::copy(placed.get() + begin, placed.get() + end, out);
    };
    const auto copy_pair = [&]() {
        *out++ = std::min(placed[double_cell], spill);
        *out++ = std::max(placed[double_cell], spill);
    };
    if (hole < double_cell) {
        copy_cells(0, hole);
        copy_cells(hole + 1, double_cell);
        copy_pair();
        copy_cells(double_cell + 1, n);
    } else {
        copy_cells(0, double_cell);
        copy_pair();
        copy_cells(double_cell + 1, hole);
        copy_cells(hole + 1, n);
    }
    return Route::repaired;
}


} // namespace sorting_research
