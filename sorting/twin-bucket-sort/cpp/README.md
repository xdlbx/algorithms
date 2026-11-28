# Twin-Bucket Sort in C++

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#twin-bucket-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Twin-Bucket Sort took **55.00 ms**. The fastest method tested was CMU PBBS radix sort (one worker) at **5.04 ms**. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/cpp.cpp) · [PBBS radix source](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To restore playback order for per-frame audio peaks, `sorting_research::twin_bucket_sort(keys)` can handle several pairs caused by a clip offset. For 8-sample frames starting at 4, `[42, 14, 30, 10, 46, 24]` sorts to `[10, 14, 24, 30, 42, 46]` by ordering three pairs. [How a clip offset produces several pairs](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Twin-Bucket-Sort.pdf)

## Overview and API

This C++20 header-only library sorts a `std::vector<std::uint64_t>` in ascending order. `sorting_research::twin_bucket_sort(keys)` mutates the vector and returns the observed route.

## Source usage

Include the local header from your translation unit.

```cpp
#include "sort.hpp"

int main() {
    sorting_research::Keys keys{8, 0, 8};
    const auto route = sorting_research::twin_bucket_sort(keys);
    return keys == sorting_research::Keys{0, 8, 8} ? 0 : 1;
}
```

### Install from GitHub

Save the example above as `app.cpp` in your consumer project. This `CMakeLists.txt` fetches an immutable, experiment-only source revision, verifies the source archive and links the public C++20 interface target.

```cmake
cmake_minimum_required(VERSION 3.28)
project(consumer LANGUAGES CXX)
include(FetchContent)
FetchContent_Declare(
  twin_bucket_sort_source
  URL https://codeload.github.com/xdlbx/algorithms/tar.gz/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
  URL_HASH SHA256=27eb1524b15815af9e8b272fab9547292530cbd345560ef0d5754dedfc5034bb
  SOURCE_SUBDIR sorting/twin-bucket-sort/cpp
  EXCLUDE_FROM_ALL
)
FetchContent_MakeAvailable(twin_bucket_sort_source)
add_executable(app app.cpp)
target_link_libraries(app PRIVATE algorithms::twin_bucket_sort)
```

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target app
```

Run `build/app` with a single-configuration generator, or `build/Release/app.exe` with Visual Studio. The first configure needs internet access.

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

The same differential suite is available through CTest.

```sh
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

## Version and registry

This implementation is available from this repository for source use and local packaging. On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.142x. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared C++ sorting benchmark](../../exact-slot-sort/cpp/benchmarks/README.md) describes the workload, controls, timing protocol and results. Its independent rank-set oracle checks routes and unsigned boundary values.
