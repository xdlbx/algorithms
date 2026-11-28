# Exact Slot Sort in C++

[![CC0 1.0 Universal for original work](../python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../python/paper/badges/native-platforms.svg)](../python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Exact Slot Sort was slower than CMU PBBS radix sort (one worker) (**54.82&nbsp;ms** versus **5.04&nbsp;ms**). [Tested implementation](../python/benchmarks/public-workloads/pbbs/src/cpp.cpp) · [PBBS radix source](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Measured times](../python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

For a parallel file comparison, `sorting_research::grid_sort(keys)` can put the first differing byte of each consecutive aligned block back in file order. The offsets `[27, 3, 17, 12]` occupy four different 8-byte blocks and sort to `[3, 12, 17, 27]` by direct placement. [Why one offset per block helps](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Exact-Slot-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

This C++20 header-only library sorts a `std::vector<std::uint64_t>` in ascending order. `sorting_research::grid_sort(keys)` mutates the vector and returns the observed route.

## Source usage

Include the local header from your translation unit.

```cpp
#include "sort.hpp"

int main() {
    sorting_research::Keys keys{8, 0, 8};
    const auto route = sorting_research::grid_sort(keys);
    return keys == sorting_research::Keys{0, 8, 8} ? 0 : 1;
}
```

### Install from GitHub

<details>
<summary>CMake FetchContent and consumer build</summary>

Save the example above as `app.cpp` in your consumer project. This `CMakeLists.txt` fetches an immutable, experiment-only source revision, verifies the source archive and links the public C++20 interface target.

```cmake
cmake_minimum_required(VERSION 3.28)
project(consumer LANGUAGES CXX)
include(FetchContent)
FetchContent_Declare(
  exact_slot_sort_source
  URL https://codeload.github.com/xdlbx/algorithms/tar.gz/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
  URL_HASH SHA256=27eb1524b15815af9e8b272fab9547292530cbd345560ef0d5754dedfc5034bb
  SOURCE_SUBDIR sorting/exact-slot-sort/cpp
  EXCLUDE_FROM_ALL
)
FetchContent_MakeAvailable(exact_slot_sort_source)
add_executable(app app.cpp)
target_link_libraries(app PRIVATE algorithms::exact_slot_sort)
```

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target app
```

Run `build/app` with a single-configuration generator, or `build/Release/app.exe` with Visual Studio. The first configure needs internet access.

</details>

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

<details>
<summary>Run the same checks with CTest</summary>

The same differential suite is available through CTest.

```sh
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared C++ sorting benchmark](benchmarks/README.md) describes the workload, controls, timing protocol and results. Its independent rank-set oracle checks routes and unsigned boundary values.
