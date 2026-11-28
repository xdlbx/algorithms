#include "peak_pair_profile.hpp"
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
    check(peak_pair_profile(keys, width) == expected);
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
  check(peak_pair_profile({}, widest) == PeakProfile{{0, widest}});
  check(peak_pair_profile(Keys{0, 1}, widest) ==
        PeakProfile{{1, 1}, {2, widest - 1}});
  check(peak_pair_profile(Keys{widest - 1, widest}, widest) ==
        PeakProfile{{1, 1}, {2, widest - 1}});
  Keys million(1 << 20, 123);
  check(peak_pair_profile(million, 37) == PeakProfile{{million.size(), 37}});
  bool failed = false;
  try {
    peak_pair_profile({}, 0);
  } catch (const std::invalid_argument &) {
    failed = true;
  }
  check(failed);
  std::cout << cases
            << " complete small input/width cases plus boundary and "
               "million-key checks passed.\n";
}
