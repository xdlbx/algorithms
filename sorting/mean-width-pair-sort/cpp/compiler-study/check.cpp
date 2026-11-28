#include "reciprocal.hpp"
#include <array>
#include <iostream>
#include <random>
#include <stdexcept>

using namespace compiler_study;
static std::uint64_t checked = 0, certified = 0;
void check(Key x, Key w, Key range) {
  if (!w || x > range)
    throw std::logic_error("invalid test");
  const LowerDivider lower(w);
  if (lower(x) != x / w)
    throw std::logic_error("lower division");
  if (w > 1) {
    const UpperDivider upper(w, range, lower.multiplier);
    if (upper.valid) {
      ++certified;
      if (upper(x) != x / w)
        throw std::logic_error("certified division");
    }
  }
  ++checked;
}
void check_sort(Keys input) {
  auto want = input;
  std::sort(want.begin(), want.end());
  auto ref = input;
  const auto route = sorting_research::mean_width_pair_sort(ref);
  for (auto f : {lower_sort, certified_sort}) {
    auto a = input;
    if (f(a) != route || a != want || ref != want)
      throw std::logic_error("sorted output or route mismatch");
  }
}
int main() {
  for (Key w = 1; w <= 1024; ++w)
    for (Key x = 0; x < 4096; ++x)
      check(x, w, 4095);
  std::mt19937_64 rng(0x172138);
  for (int bit = 0; bit < 64; ++bit) {
    const Key center = Key{1} << bit;
    for (Key w : {center - 1, center, center + 1, max_word}) {
      if (!w)
        continue;
      const Key last = max_word / w * w;
      for (Key x : {Key{0}, Key{1}, w - 1, w, w + 1, last - 1, last, last + 1,
                    max_word})
        check(x, w, x);
      if (w > 1) {
        const Key excess = (max_word / w + 1) * w;
        if (excess) {
          const Key limit = max_word / excess;
          for (Key range : {limit - 1, limit, limit + 1}) {
            for (Key x : {Key{0}, range / 2, range})
              check(x, w, range);
          }
        }
      }
    }
  }
  for (int i = 0; i < 2000000; ++i) {
    Key w = rng(), range = rng(), x = std::min(rng(), range);
    if (i % 3 == 0)
      w >>= rng() % 64;
    check(x, w ? w : 1, range);
  }
  check_sort({});
  check_sort({max_word});
  check_sort({max_word, 0});
  for (int i = 0; i < 2000; ++i) {
    Keys x(rng() % 130);
    for (auto &v : x)
      v = i % 2 ? rng() : rng() % 11;
    check_sort(x);
  }
  std::cout
      << checked << " direct quotient checks, " << certified
      << " checks taking upper certificate, 2003 differential sort checks.\n";
}
