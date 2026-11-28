# Any-Spacing Pair Sort in C++

[Algorithm guide](../README.md) · [Research paper](../Any-Spacing-Pair-Sort.pdf)

## Overview and API

This C++20 header-only library sorts a `std::vector<std::uint64_t>` in ascending order. `sorting_research::any_spacing_pair_sort(keys)` mutates the vector and returns the observed route.

## Source usage

Include the local header from your translation unit.

```cpp
#include "sort.hpp"

int main() {
    sorting_research::Keys keys{8, 0, 8};
    const auto route = sorting_research::any_spacing_pair_sort(keys);
    return keys == sorting_research::Keys{0, 8, 8} ? 0 : 1;
}
```

## Local package usage

Add this directory to the include path of a C++20 consumer, or copy its `.hpp` files together. The implementation is header-only. From this directory, build a consumer source file using

```sh
clang++ -std=c++20 -O2 -I . /path/to/app.cpp -o /tmp/algorithm-app
/tmp/algorithm-app
```

## Tests

Run the differential checks from this directory.

```sh
clang++ -std=c++20 -O2 test.cpp -o /tmp/algorithm-cpp-check && /tmp/algorithm-cpp-check
```

## Version and registry

Use the algorithm-specific version and installation instructions in the parent guide to pin the header source. Its release tag for version 0.1.0 is `any-spacing-pair-sort-v0.1.0`.

## Benchmarks

The [shared C++ sorting benchmark](../../exact-slot-sort/cpp/benchmarks/README.md) describes the workload, controls, timing protocol and results. Its independent rank-set oracle checks routes and unsigned boundary values.
