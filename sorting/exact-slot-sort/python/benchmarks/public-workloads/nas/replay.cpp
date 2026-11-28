// Complete uint64 output on NASA NPB IS inputs. The reference score is
// separate.
#include "sorting/any-spacing-pair-sort/cpp/sort.hpp"
#include "sorting/exact-slot-sort/cpp/benchmarks/baselines.hpp"
#include "sorting/exact-slot-sort/cpp/benchmarks/third_party/ska_sort.hpp"
#include "sorting/exact-slot-sort/cpp/sort.hpp"
#include "sorting/mean-width-pair-sort/cpp/sort.hpp"
#include "sorting/one-spill-sort/cpp/sort.hpp"
#include "sorting/twin-bucket-sort/cpp/sort.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>

using sorting_research::Keys;
using sorting_research::Route;
using std::filesystem::path;
void external_sort(Keys &);

static void count32(Keys &x) {
  if (x.size() < 2)
    return;
  if (x.size() > UINT32_MAX)
    return gridbench::counting_sort(x);
  auto [lo, hi] = gridbench::extrema(x);
  if ((hi - lo) / x.size() >= 4) {
    std::sort(x.begin(), x.end());
    return;
  }
  std::vector<std::uint32_t> counts(hi - lo + 1);
  for (auto k : x)
    ++counts[k - lo];
  auto out = x.begin();
  for (std::size_t i = 0; i < counts.size(); ++i)
    out = std::fill_n(out, counts[i], lo + i);
}

struct Method {
  const char *name;
  Route (*call)(Keys &);
  bool candidate;
};
template <void (*sort)(Keys &)> Route control(Keys &a) {
  sort(a);
  return Route::trivial;
}
static void standard(Keys &a) { std::sort(a.begin(), a.end()); }
static void ska(Keys &a) {
  if (!a.empty())
    ska_sort(a.begin(), a.end());
}
const std::vector<Method> methods = {
    {"exact-slot-sort", sorting_research::grid_sort, true},
    {"one-spill-sort", sorting_research::grid_one_spill, true},
    {"twin-bucket-sort", sorting_research::twin_bucket_sort, true},
    {"any-spacing-pair-sort", sorting_research::any_spacing_pair_sort, true},
    {"mean-width-pair-sort", sorting_research::mean_width_pair_sort, true},
    {"std-sort", control<standard>, false},
    {"highway-vqsort", control<external_sort>, false},
    {"ska-radix", control<ska>, false},
    {"byte-radix", control<gridbench::radix_sort>, false},
    {"bounded-count", control<gridbench::counting_sort>, false},
    {"bounded-count32", control<count32>, false},
};
static const char *route_name(Route r) {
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
  throw std::runtime_error("bad route");
}
static Keys read_u32le(const path &file, std::size_t n) {
  std::ifstream in(file, std::ios::binary);
  if (!in || std::filesystem::file_size(file) != 4 * n)
    throw std::runtime_error("bad file " + file.string());
  Keys data(n);
  std::vector<std::uint8_t> buf(4 * 16384);
  for (std::size_t start = 0; start < n;) {
    const std::size_t size = std::min(n - start, buf.size() / 4);
    if (!in.read(reinterpret_cast<char *>(buf.data()), 4 * size))
      throw std::runtime_error("short file");
    for (std::size_t i = 0; i < size; i++) {
      std::uint64_t x = 0;
      for (int k = 0; k < 4; k++)
        x |= std::uint64_t(buf[i * 4 + k]) << (8 * k);
      data[start + i] = x;
    }
    start += size;
  }
  return data;
}
struct Probe {
  std::size_t index;
  std::uint64_t key;
  std::ptrdiff_t rank;
};
using Probes = std::map<std::pair<char, int>, std::vector<Probe>>;
static Probes read_probes(const path &f) {
  std::ifstream in(f);
  std::string line;
  std::getline(in, line);
  Probes probes;
  while (std::getline(in, line)) {
    std::replace(line.begin(), line.end(), ',', ' ');
    std::istringstream row(line);
    char c;
    int iter, id;
    Probe p;
    if (!(row >> c >> iter >> id >> p.index >> p.key >> p.rank))
      throw std::runtime_error("bad rank row");
    auto &v = probes[{c, iter}];
    if (id != static_cast<int>(v.size()))
      throw std::runtime_error("bad rank order");
    v.push_back(p);
  }
  return probes;
}
static void check(const Keys &x, const Keys &expected,
                  const std::vector<Probe> &probes) {
  if (x != expected || probes.size() != 5)
    throw std::runtime_error("full-vector mismatch or missing probes");
  for (const auto &p : probes)
    if (std::lower_bound(x.begin(), x.end(), p.key) - x.begin() != p.rank)
      throw std::runtime_error("NASA partial rank mismatch");
}
int main(int argc, char **argv) {
  if (argc < 6)
    throw std::runtime_error(
        "replay capture-dir expected-ranks.csv blocks output.csv classes...");
  const path captured = argv[1];
  auto probes = read_probes(argv[2]);
  const int blocks = std::stoi(argv[3]);
  if (blocks < 1)
    throw std::runtime_error("blocks must be positive");
  std::ofstream out(argv[4]);
  if (!out)
    throw std::runtime_error("cannot open output");
  out << "class,n,iteration,block,order,method,elapsed_ns,route,full_vector_"
         "checked,official_probes_checked\n";
  std::mt19937_64 rng(344196601);
  for (int arg = 5; arg < argc; arg++) {
    std::string cls = argv[arg];
    std::size_t n = std::map<std::string, std::size_t>{{"S", 1 << 16},
                                                       {"W", 1 << 20},
                                                       {"A", 1 << 23}}
                        .at(cls);
    const auto official_sorted =
        read_u32le(captured / (cls + "-official-sorted-10.u32le"), n);
    for (int iter = 1; iter <= 10; iter++) {
      const std::string suffix = (iter < 10 ? "0" : "") + std::to_string(iter);
      const auto input =
          read_u32le(captured / (cls + "-input-" + suffix + ".u32le"), n);
      Keys oracle = input;
      std::sort(oracle.begin(), oracle.end());
      if (iter == 10 && official_sorted != oracle)
        throw std::runtime_error("NASA final output mismatch");
      const auto &pp = probes.at({cls.at(0), iter});
      for (const auto &p : pp)
        if (input.at(p.index) != p.key)
          throw std::runtime_error("NASA indexed key mismatch");
      for (int block = (iter == 1 ? 0 : 1); block <= blocks; block++) {
        std::vector<std::size_t> order(methods.size());
        std::iota(order.begin(), order.end(), 0);
        std::shuffle(order.begin(), order.end(), rng);
        for (std::size_t k = 0; k < order.size(); k++) {
          auto m = methods[order[k]];
          Keys x = input;
          const auto start = std::chrono::steady_clock::now();
          auto route = m.call(x);
          const auto end = std::chrono::steady_clock::now();
          check(x, oracle, pp);
          if (block > 0)
            out << cls << ',' << n << ',' << iter << ',' << block << ','
                << k + 1 << ',' << m.name << ','
                << std::chrono::duration_cast<std::chrono::nanoseconds>(end -
                                                                        start)
                       .count()
                << ',' << (m.candidate ? route_name(route) : "control")
                << ",true,5\n";
        }
      }
      out.flush();
      std::cerr << cls << " iteration " << iter << " verified\n";
    }
  }
}
