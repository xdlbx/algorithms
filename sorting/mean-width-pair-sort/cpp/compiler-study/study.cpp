#include "../../../any-spacing-pair-sort/cpp/sort.hpp"
#include "../../../exact-slot-sort/cpp/benchmarks/baselines.hpp"
#include "../../../exact-slot-sort/cpp/benchmarks/third_party/ska_sort.hpp"
#include "../../../exact-slot-sort/cpp/sort.hpp"
#include "reciprocal.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>

using namespace compiler_study;
void external_sort(Keys &);
using Sort = Route (*)(Keys &);
struct Method {
  const char *name;
  Sort sort;
};
#ifdef STUDY_LIBDIVIDE
#include "libdivide.h"
template <bool branchfree> Route library_sort(Keys &keys) {
  if (keys.size() < 2)
    return Route::trivial;
  const auto [lo, hi] = sorting_research::extrema(keys);
  const Key range = hi - lo, w = range / keys.size() + 1;
  if constexpr (branchfree) {
    // The unsigned branchfree generator requires a divisor greater than one.
    if (w == 1)
      return sorting_research::scatter_pairs(
          keys, range + 1, [lo](Key key) { return key - lo; });
  }
  using Divider =
      std::conditional_t<branchfree, libdivide::branchfree_divider<Key>,
                         libdivide::divider<Key>>;
  const Divider divider(w);
  const auto address = [lo, divider](Key key) { return (key - lo) / divider; };
  return sorting_research::scatter_pairs(keys, address(hi) + 1, address);
}
constexpr int checked_methods = 5, routed_methods = 5;
#else
constexpr int checked_methods = 3, routed_methods = 5;
#endif
const std::array methods{
    Method{"mean-divide", sorting_research::mean_width_pair_sort},
    Method{"mean-lower", lower_sort}, Method{"mean-certified", certified_sort},
#ifdef STUDY_LIBDIVIDE
    Method{"libdivide", library_sort<false>},
    Method{"libdivide-branchfree", library_sort<true>}
#else
    Method{"exact-slot",sorting_research::grid_sort},
    Method{"any-spacing",sorting_research::any_spacing_pair_sort},
    Method{"std-sort",[](Keys& x){std::sort(x.begin(),x.end());return Route::trivial;}},
    Method{"ska-radix",[](Keys& x){ska_sort(x.begin(),x.end());return Route::trivial;}},
    Method{"vqsort",[](Keys& x){external_sort(x);return Route::trivial;}},
    Method{"compressed-count",[](Keys& x){gridbench::compressed_counting_sort(x);return Route::trivial;}},
    Method{"counting",[](Keys& x){gridbench::counting_sort(x);return Route::trivial;}},
    Method{"lsd-radix",[](Keys& x){gridbench::radix_sort(x);return Route::trivial;}}
#endif
};
const char *route_name(Route r) {
  switch (r) {
  case Route::trivial:
    return "trivial";
  case Route::placed:
    return "placed";
  case Route::range_fallback:
    return "range_fallback";
  case Route::collision_fallback:
    return "collision_fallback";
  case Route::repaired:
    return "repaired";
  case Route::pairs:
    return "pairs";
  }
  throw std::logic_error("bad route");
}
Route expected_route(const Keys &sorted, Key width) {
  Key previous = 0;
  unsigned occupancy = 0;
  bool pair = false;
  for (Key x : sorted) {
    const Key bin = (x - sorted.front()) / width;
    occupancy = bin == previous ? occupancy + 1 : 1;
    if (occupancy == 3)
      return Route::collision_fallback;
    pair |= occupancy == 2;
    previous = bin;
  }
  return pair ? Route::pairs : Route::placed;
}
struct Case {
  std::string family;
  std::size_t n;
  std::string filename;
};
int main(int argc, char **argv) {
  if (argc != 5)
    throw std::invalid_argument(
        "usage: bench fixture-directory profile rep seed");
  static_assert(std::endian::native == std::endian::little);
  const std::filesystem::path dir = argv[1];
  const std::string profile = argv[2];
  const int rep = std::stoi(argv[3]);
  std::mt19937_64 rng(std::stoull(argv[4]));
  std::ifstream file(dir / "manifest.csv");
  std::string line;
  std::vector<Case> cases;
  if (!std::getline(file, line))
    throw std::runtime_error("missing manifest");
  while (std::getline(file, line)) {
    std::istringstream row(line);
    std::string family, n, r, path;
    std::getline(row, family, ',');
    std::getline(row, n, ',');
    std::getline(row, r, ',');
    std::getline(row, path, ',');
    if (std::stoi(r) == rep)
      cases.push_back({family, std::stoul(n), path});
  }
  if (cases.size() != 14)
    throw std::runtime_error("incomplete study");
  std::shuffle(cases.begin(), cases.end(), rng);
  for (const auto &c : cases) {
    Keys input(c.n);
    std::ifstream in(dir / c.filename, std::ios::binary);
    if (!in.read(reinterpret_cast<char *>(input.data()), c.n * sizeof(Key)) ||
        in.peek() != EOF)
      throw std::runtime_error(c.filename);
    auto expected = input;
    std::sort(expected.begin(), expected.end());
    const Key range = expected.back() - expected.front(), w = range / c.n + 1;
    const auto want = expected_route(expected, w);
    const auto path = w == 1                                       ? "identity"
                      : UpperDivider(w, range, max_word / w).valid ? "upper"
                                                                   : "lower";
    std::array<std::size_t, methods.size()> order{};
    std::iota(order.begin(), order.end(), 0);
    std::shuffle(order.begin(), order.end(), rng);
    for (std::size_t pos = 0; pos < order.size(); ++pos) {
      const auto id = order[pos];
      auto copy = input;
      const auto start = std::chrono::steady_clock::now();
      const auto route = methods[id].sort(copy);
      const auto stop = std::chrono::steady_clock::now();
      const auto ns =
          std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
              .count();
      if (copy != expected || (id < checked_methods && route != want))
        throw std::logic_error(methods[id].name);
      if (rep)
        std::cout << profile << ',' << c.family << ',' << c.n << ',' << rep
                  << ',' << methods[id].name << ',' << ns << ','
                  << (id < routed_methods ? route_name(route) : "baseline")
                  << ',' << w << ',' << path << ',' << pos << '\n';
    }
  }
}
