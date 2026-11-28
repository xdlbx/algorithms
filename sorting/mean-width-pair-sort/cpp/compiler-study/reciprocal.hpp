#pragma once
#include "../sort.hpp"
#include <limits>

namespace compiler_study {
using sorting_research::Key;
using sorting_research::Keys;
using sorting_research::Route;
using Wide = unsigned __int128;
constexpr Key max_word = std::numeric_limits<Key>::max();

inline Key high_product(Key x, Key y) {
  return static_cast<Key>((Wide{x} * y) >> 64);
}

struct LowerDivider {
  Key width, multiplier;

  explicit LowerDivider(Key w) : width(w), multiplier(max_word / w) {}

  Key operator()(Key x) const {
    const Key estimate = high_product(x, multiplier);
    return estimate + (x - estimate * width >= width);
  }
};

struct UpperDivider {
  Key multiplier;
  bool valid;

  // Requires w > 1. Unsigned wrap computes M*w - 2^64 exactly.
  UpperDivider(Key w, Key range, Key floor_reciprocal)
      : multiplier(floor_reciprocal + 1),
        valid(high_product(range, multiplier * w) == 0) {}
  Key operator()(Key x) const { return high_product(x, multiplier); }
};

inline Route lower_sort(Keys &keys) {
  if (keys.size() < 2)
    return Route::trivial;
  const auto [lo, hi] = sorting_research::extrema(keys);
  const Key range = hi - lo;
  const LowerDivider divide(range / keys.size() + 1);
  const auto address = [lo, divide](Key key) { return divide(key - lo); };
  return sorting_research::scatter_pairs(keys, divide(range) + 1, address);
}

inline Route certified_sort(Keys &keys) {
  if (keys.size() < 2)
    return Route::trivial;
  const auto [lo, hi] = sorting_research::extrema(keys);
  const Key range = hi - lo;
  const Key w = range / keys.size() + 1;
  if (w == 1) {
    const auto address = [lo](Key key) { return key - lo; };
    return sorting_research::scatter_pairs(keys, range + 1, address);
  }
  const LowerDivider lower(w);
  const UpperDivider upper(w, range, lower.multiplier);
  if (upper.valid) {
    const auto address = [lo, upper](Key key) { return upper(key - lo); };
    return sorting_research::scatter_pairs(keys, upper(range) + 1, address);
  }
  const auto address = [lo, lower](Key key) { return lower(key - lo); };
  return sorting_research::scatter_pairs(keys, lower(range) + 1, address);
}
} // namespace compiler_study
