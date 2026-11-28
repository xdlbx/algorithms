#include "cadence_fold_counter.hpp"
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <map>
#include <random>
#include <stdexcept>
#include <vector>
using namespace research::algorithms::intervals;
using Word = std::uint64_t;
using Keys = std::vector<Word>;
void check(bool ok) {
  if (!ok)
    throw std::runtime_error("contract test failed");
}
std::vector<std::pair<std::size_t, Word>> direct(const Keys &keys, Word width) {
  std::map<std::size_t, Word> h;
  for (Word p = 0; p < width; ++p) {
    std::size_t peak = 0, run = 0;
    Word old = 0;
    bool prev_negative = false;
    for (Word x : keys) {
      bool negative = x < p;
      Word bin = negative ? 0 : (x - p) / width;
      run = run && old == bin && negative == prev_negative ? run + 1 : 1;
      peak = std::max(peak, run);
      old = bin;
      prev_negative = negative;
    }
    ++h[peak];
  }
  return {h.begin(), h.end()};
}
int main() {
  std::mt19937_64 random(973);
  std::size_t cases = 0;
  auto compare = [&](const Keys &keys, Word width) {
    auto expected = direct(keys, width);
    for (std::size_t capacity = 1; capacity <= 4; ++capacity) {
      std::uint64_t count = 0;
      for (auto [height, phases] : expected)
        if (height <= capacity)
          count += phases;
      check(cadence_fold_count(keys, width, capacity) == count);
    }
    ++cases;
  };
  for (unsigned n = 0; n <= 6; ++n)
    for (unsigned code = 0; code < (1u << (2 * n)); ++code) {
      Keys keys(n);
      for (unsigned i = 0; i < n; ++i)
        keys[i] = (code >> (2 * i)) & 3;
      std::sort(keys.begin(), keys.end());
      if (code % 2)
        for (auto &x : keys)
          x += ~Word(0) - 3;
      for (Word w = 1; w <= 9; w++)
        compare(keys, w);
    }
  for (int r = 0; r < 2000; r++) {
    Keys keys(random() % 80);
    for (auto &x : keys)
      x = random() % 600;
    std::sort(keys.begin(), keys.end());
    compare(keys, 1 + random() % 96);
  }
  const Word widest = ~Word(0);
  check(cadence_fold_count({}, widest, 1) == widest);
  check(cadence_fold_count(Keys{0, 1}, widest, 1) == 1);
  check(cadence_fold_count(Keys{widest - 1, widest}, widest, 1) == 1);
  Keys million(1 << 20);
  for (std::size_t i = 0; i < million.size(); i++)
    million[i] = Word(i) * 2;
  check(cadence_fold_count(million, 2, 1) == 2);
  for (auto [w, c] :
       std::vector<std::pair<Word, std::size_t>>{{0, 1}, {1, 0}}) {
    bool failed = false;
    try {
      cadence_fold_count({}, w, c);
    } catch (const std::invalid_argument &) {
      failed = true;
    }
    check(failed);
  }
  std::cout << cases
            << " complete small input/width cases plus boundary and "
               "million-key checks passed.\n";
}
