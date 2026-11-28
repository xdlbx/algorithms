#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <utility>
#include <vector>

namespace gridbench {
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

// LSD radix, skipping digits that are constant across all keys.
inline void radix_sort(Keys& keys) {
    if (keys.size() < 2) return;
    Key different = 0;
    const Key first = keys.front();
    for (Key x : keys) different |= x ^ first;
    if (!different) return;

    auto scratch = std::make_unique_for_overwrite<Key[]>(keys.size());
    Key* in = keys.data();
    Key* out = scratch.get();
    for (unsigned shift = 0; shift < 64; shift += 8) {
        if (!((different >> shift) & 255)) continue;
        std::array<std::size_t, 256> offsets{};
        for (std::size_t i = 0; i < keys.size(); ++i)
            ++offsets[(in[i] >> shift) & 255];
        std::size_t start = 0;
        for (auto& offset : offsets) {
            auto count = offset;
            offset = start;
            start += count;
        }
        for (std::size_t i = 0; i < keys.size(); ++i) {
            const Key x = in[i];
            out[offsets[(x >> shift) & 255]++] = x;
        }
        std::swap(in, out);
    }
    if (in != keys.data()) std::copy_n(in, keys.size(), keys.begin());
}

// Direct histogram for raw ranges up to 4n, including duplicates.
inline void counting_sort(Keys& keys) {
    if (keys.size() < 2) return;
    const auto [lo, hi] = extrema(keys);
    if ((hi - lo) / keys.size() >= 4) {
        std::sort(keys.begin(), keys.end());
        return;
    }
    std::vector<std::size_t> counts(hi - lo + 1);
    for (Key x : keys) ++counts[x - lo];
    auto next = keys.begin();
    for (std::size_t i = 0; i < counts.size(); ++i)
        next = std::fill_n(next, counts[i], lo + i);
}

// Direct counting after removing common low bits, so fixed-stride inputs
// have the same effective histogram range as dense integers.
inline void compressed_counting_sort(Keys& keys) {
    if (keys.size() < 2) return;
    Key lo = keys.front(), hi = keys.front(), different = 0;
    const Key first = keys.front();
    for (Key x : keys) {
        lo = std::min(lo, x);
        hi = std::max(hi, x);
        different |= x ^ first;
    }
    if (!different) return;
    const auto shift = std::countr_zero(different);
    const auto span = (hi - lo) >> shift;
    if (span / keys.size() >= 4) {
        std::sort(keys.begin(), keys.end());
        return;
    }
    std::vector<std::size_t> counts(span + 1);
    for (Key x : keys) ++counts[(x-lo) >> shift];
    auto next = keys.begin();
    for (std::size_t i = 0; i < counts.size(); ++i)
        next = std::fill_n(next, counts[i], lo + (Key(i) << shift));
}

// A conventional histogram/scatter bucket sort with the very same inferred
// bucket map, including the cost of sorting all non-singleton buckets.
inline void bucket_sort(Keys& keys) {
    if (keys.size() < 2) return;
    const auto [lo, hi] = extrema(keys);
    const Grid grid = fit_grid(lo, hi, keys.size());
    std::vector<std::size_t> offsets(grid.bin(hi) + 1);
    for (Key x : keys) ++offsets[grid.bin(x)];
    std::size_t prefix = 0;
    for (auto& offset : offsets) {
        auto count = offset;
        offset = prefix;
        prefix += count;
    }
    auto placed = std::make_unique_for_overwrite<Key[]>(keys.size());
    for (Key x : keys) placed[offsets[grid.bin(x)]++] = x;
    std::size_t begin = 0;
    for (auto end : offsets) {
        if (end - begin > 1) std::sort(placed.get() + begin, placed.get() + end);
        begin = end;
    }
    std::copy_n(placed.get(), keys.size(), keys.begin());
}
} // namespace gridbench
