#include "checked_repair.hpp"
#include <iostream>
#include <map>
#include <random>

namespace {
using Ticks = std::vector<std::uint64_t>;
using research::algorithms::intervals::RasterProfile;

// Count physical bins for each phase, distinguishing the negative edge bin.
RasterProfile oracle(std::span<const std::uint64_t> keys, std::uint64_t w) {
    std::map<std::size_t, std::uint64_t> histogram;
    for (std::uint64_t phase = 0; phase < w; ++phase) {
        std::map<std::pair<bool, std::uint64_t>, std::size_t> bins;
        std::size_t best = 0;
        for (auto key : keys) {
            const bool left = key < phase;
            best = std::max(best, ++bins[{left, left ? 0 : (key - phase) / w}]);
        }
        ++histogram[best];
    }
    return {histogram.begin(), histogram.end()};
}

void check(const Ticks& keys, std::uint64_t width, const RasterProfile* expected = nullptr) {
    Ticks storage{UINT64_MAX};
    storage.insert(storage.end(), keys.begin(), keys.end());
    storage.push_back(0);
    const Ticks before = storage;
    const auto input = std::span<const std::uint64_t>(storage).subspan(1, keys.size());
    const bool valid = width > 0 && std::is_sorted(keys.begin(), keys.end());
    try {
        const auto actual = checked_repair::profile(input, width);
        if (!valid) throw std::logic_error("accepted invalid input");
        if (actual != (expected ? *expected : oracle(keys, width)))
            throw std::logic_error("histogram mismatch");
    } catch (const std::invalid_argument&) {
        if (valid) throw;
    }
    if (before != storage) throw std::logic_error("input mutation");
}
}

int main() {
    std::size_t count = 0;
    for (unsigned n = 0; n <= 6; ++n) {
        for (unsigned code = 0; code < (1u << (2 * n)); ++code) {
            Ticks keys(n);
            for (unsigned i = 0; i < n; ++i) keys[i] = (code >> (2 * i)) & 3u;
            if (code % 2) for (auto& key : keys) key += UINT64_MAX - 3;
            for (unsigned w = 0; w <= 8; ++w) { check(keys, w); ++count; }
        }
    }
    std::mt19937_64 rng(29447);
    for (unsigned i = 0; i < 512; ++i) {
        Ticks keys(rng() % 512);
        for (auto& k : keys) k = rng() % 997;
        std::sort(keys.begin(), keys.end());
        check(keys, rng() % 50 + 1);
    }
    for (unsigned n : {65534u, 65535u, 65536u, 65537u, 1000000u}) {
        Ticks xs(n, UINT64_MAX - 1024);
        xs.back() += 1000;
        const RasterProfile expected{{n - 1, 300}};
        check(xs, 300, &expected);
        xs[n / 2] = 0;
        check(xs, 300);
    }
    check({0, 4096, 64}, 8);
    check({0, 0, 17, UINT64_MAX}, 17);
    const RasterProfile widest{{1, 1}, {2, UINT64_MAX - 1}};
    check({0, 1}, UINT64_MAX, &widest);
    std::cout << count << " exhaustive input/width cases, 512 random cases, "
                 "subspans, width and dispatch boundary cases passed\n";
}
