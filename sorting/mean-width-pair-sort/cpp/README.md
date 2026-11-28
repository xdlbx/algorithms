# Mean-Width Pair Sort in C++

[Algorithm guide](../README.md) · [Research paper](../Mean-Width-Pair-Sort.pdf)

## Overview and API

This C++20 header-only library sorts a `std::vector<std::uint64_t>` in ascending order. `sorting_research::mean_width_pair_sort(keys)` mutates the vector and returns the observed route.

## Source usage

Include the local header from your translation unit.

```cpp
#include "sort.hpp"

int main() {
    sorting_research::Keys keys{8, 0, 8};
    const auto route = sorting_research::mean_width_pair_sort(keys);
    return keys == sorting_research::Keys{0, 8, 8} ? 0 : 1;
}
```

## Local package usage

Add this directory to the include path of a C++20 consumer, or copy its `.hpp` files together. The implementation is header-only. From this directory, build a consumer source file using

```sh
clang++ -std=c++20 -O2 -I . /path/to/app.cpp -o /tmp/algorithm-app
/tmp/algorithm-app
```

The optional [version-1 C ABI](native/) exposes this implementation to C, Python and Ruby clients through a separately built shared library.

## Tests

Run the differential checks from this directory.

```sh
clang++ -std=c++20 -O2 test.cpp -o /tmp/algorithm-cpp-check && /tmp/algorithm-cpp-check
```

The same differential suite is available through CTest.

```sh
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

## Version and registry

Version **0.1.1** has its own private [GitHub release](https://github.com/xdlbx/algorithms/releases/tag/mean-width-pair-sort-cpp-v0.1.1). Pin the annotated tag `mean-width-pair-sort-cpp-v0.1.1`. The release ZIP contains the offline package, usage instructions, proof, paper and checksums.

## Benchmarks

The [shared C++ sorting benchmark](../../exact-slot-sort/cpp/benchmarks/README.md) describes the workload, controls, timing protocol and results. Its independent rank-set oracle checks routes and unsigned boundary values. The [compiler study](compiler-study/README.md) compares exact reciprocal and native division.
