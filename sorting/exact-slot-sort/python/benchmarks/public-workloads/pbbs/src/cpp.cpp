#include "sorting/exact-slot-sort/cpp/sort.hpp"
#include "sorting/one-spill-sort/cpp/sort.hpp"
#include "sorting/twin-bucket-sort/cpp/sort.hpp"
#include "sorting/any-spacing-pair-sort/cpp/sort.hpp"
#include "sorting/mean-width-pair-sort/cpp/sort.hpp"
#include "sorting/exact-slot-sort/cpp/benchmarks/baselines.hpp"
// Rename the otherwise identical public template names; both bodies are directly included upstream.
#define int_sort serial_pbbs
#include "benchmarks/integerSort/serialRadixSort/isort.h"
#undef int_sort
#define int_sort parallel_pbbs
#include "benchmarks/integerSort/parallelRadixSort/isort.h"
#undef int_sort
#include <chrono>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
using namespace sorting_research;
using Clock=std::chrono::steady_clock;
using Fn=std::string(*)(Keys&);
std::string label(Route r) {
  static const char* names[]={"trivial","placed","range_fallback","collision_fallback","repaired","pairs"};
  return names[static_cast<int>(r)];
}
template <auto algorithm> std::string candidate(Keys& xs) { return label(algorithm(xs)); }
template <bool parallel> std::string pbbs(Keys& xs) {
  auto input=parlay::make_slice(xs.data(),xs.data()+xs.size());
  const auto bits=std::bit_width(xs.size()-1); // Official 10M key-only runner passes -b 24.
  auto result=parallel ? parallel_pbbs(input,bits) : serial_pbbs(input,bits);
  std::copy(result.begin(),result.end(),xs.begin());
  return "copyback";
}
Keys read(const std::string& file, size_t n) {
  Keys xs(n);
  std::ifstream src(file,std::ios::binary);
  if (!src.read(reinterpret_cast<char*>(xs.data()),n*sizeof(Key)) || src.peek()!=EOF) throw std::runtime_error(file);
  return xs;
}
int main(int argc,char** argv) {
  if (argc!=6 || parlay::num_workers()!=1) throw std::runtime_error("expected source, sorted oracle, family, size, repetitions and one Parlay worker");
  static_assert(std::endian::native==std::endian::little);
  const auto n=std::stoull(argv[4]);const int repeats=std::stoi(argv[5]);
  const auto input=read(argv[1],n),expected=read(argv[2],n);
  const std::vector<std::pair<std::string,Fn>> methods={
    {"exact-slot-sort",candidate<grid_sort>},{"one-spill-sort",candidate<grid_one_spill>},
    {"twin-bucket-sort",candidate<twin_bucket_sort>},{"any-spacing-pair-sort",candidate<any_spacing_pair_sort>},
    {"mean-width-pair-sort",candidate<mean_width_pair_sort>},{"pbbs-serial-u64-copyback",pbbs<false>},
    {"pbbs-parallel-w1-u64-copyback",pbbs<true>},
    {"std-sort",[](Keys& a)->std::string{std::sort(a.begin(),a.end());return "builtin";}},
    {"counting-sort",[](Keys& a)->std::string{gridbench::counting_sort(a);return "histogram";}},
    {"byte-radix",[](Keys& a)->std::string{gridbench::radix_sort(a);return "radix";}}
  };
  std::vector<int> order(methods.size());std::iota(order.begin(),order.end(),0);std::mt19937_64 rng(20261128);
  for (int rep=0;rep<=repeats;++rep) {
    std::shuffle(order.begin(),order.end(),rng);
    for (int i=0;i<order.size();++i) {
      const auto& [name,fn]=methods[order[i]];
      auto xs=input;
      auto start=Clock::now();auto route=fn(xs);auto stop=Clock::now();
      if (xs!=expected) throw std::runtime_error(name+" disagrees with checker-verified PBBS output");
      auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(stop-start).count();
      std::cout<<"cpp,"<<argv[3]<<","<<n<<","<<rep<<","<<i<<","<<name<<","<<route<<","<<ns<<",yes\n";
    }
  }
}
