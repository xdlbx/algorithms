#ifndef ALGORITHMS_SORT_GRID_HPP
#define ALGORITHMS_SORT_GRID_HPP

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <utility>
#include <vector>

namespace sorting_research {
using Key = std::uint64_t;
using Keys = std::vector<Key>;

inline std::pair<Key, Key> extrema(const Keys& keys) {
    Key lo = keys.front(), hi = keys.front();
    for (Key x : keys) {
        lo = std::min(lo, x);
        hi = std::max(hi, x);
    }
    return {lo, hi};
}

struct Grid {
    unsigned shift;
    Key first_bin;

    std::size_t bin(Key x) const { return (x >> shift) - first_bin; }
};

inline Grid fit_grid(Key lo, Key hi, std::size_t n) {
    // For n >= 2 on 64-bit hosts, bit_width here is at most 63.
    const auto shift = static_cast<unsigned>(std::bit_width((hi - lo) / n));
    return {shift, lo >> shift};
}

enum class Route { trivial, placed, range_fallback, collision_fallback, repaired, pairs };


} // namespace sorting_research

#endif
