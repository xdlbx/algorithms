# Rank Raster Profile in C++

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Released for the documented workload](../../../sorting/exact-slot-sort/python/paper/badges/scoped-release.svg)](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0) [![Latest native tests of the released C++ and Rust packages](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml/badge.svg?branch=research%2Fplatform-checks)](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Aresearch%2Fplatform-checks) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Published for 300-second bins on Apple M1 Pro.** With 32,768 NYC yellow-taxi pickups per date, C++ beat the fastest tested time on all 16 dates in two workers. It saved 12.5–16.8% across four paired medians against controls including an eight-stream histogram. With 4,096 green-taxi pickups per date it lost all 32 comparisons. On Linux x86-64 it won 11 of 32 yellow-taxi comparisons.
>
> [Interleaved histogram code](../python/benchmarks/native/refined.hpp#L31) · [Timings](../python/benchmarks/native/packaged-reattest/results/summary.csv) · [Green-taxi timings](../python/benchmarks/green-taxi-transfer/results/summary.csv) · [Linux x86-64 timings](../python/benchmarks/linux-x86/summary.csv)
<!-- /performance-verdict -->

For a five-minute burst report, pickups at seconds `[299, 300, 301]` produce `[(2, 2), (3, 298)]` at width 300. Two clock alignments split these observations. The other 298 put all three in one bin. Each pair records the peak and the number of alignments with that peak. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

The runnable [reporting-boundary example](examples/reporting_boundary.cpp) checks the five-minute C++ case above.

```cpp
#include "rank_raster_profile.hpp"
#include <array>

int main() {
    using namespace research::algorithms::intervals;
    std::array<std::uint64_t, 4> keys{0, 0, 1, 3};
    return rank_raster_profile(keys, 3) == RasterProfile{{2, 1}, {3, 2}} ? 0 : 1;
}
```

### Install from GitHub

Save the example above as `app.cpp` in your consumer project. This `CMakeLists.txt` fetches the C++ v0.1.0 release tag, verifies the source archive and links the public C++20 interface target.

```cmake
cmake_minimum_required(VERSION 3.28)
project(consumer LANGUAGES CXX)
include(FetchContent)
FetchContent_Declare(
  rank_raster_profile_source
  URL https://codeload.github.com/xdlbx/algorithms/tar.gz/refs/tags/rank-raster-profile-cpp-v0.1.0
  URL_HASH SHA256=67024d86f9e02924de49ddccbf6b44d6a907ecf0a7c270ed8f09c07a82b18145
  SOURCE_SUBDIR intervals/rank-raster-profile/cpp
  EXCLUDE_FROM_ALL
)
FetchContent_MakeAvailable(rank_raster_profile_source)
add_executable(app app.cpp)
target_link_libraries(app PRIVATE algorithms::rank_raster_profile)
```

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target app
```

Run `build/app` with a single-configuration generator, or `build/Release/app.exe` with Visual Studio. The first configure needs internet access.

## Local package usage

Download `rank-raster-profile-cpp-v0.1.0.zip` from the tagged release. From the directory containing the download and your `example.cpp`, run the following commands. [C++ v0.1.0 release](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0)

```sh
unzip -q rank-raster-profile-cpp-v0.1.0.zip -d rank-raster-cpp
unzip -q rank-raster-cpp/packages/rank-raster-profile-0.1.0-headers.zip -d rank-raster-cpp
c++ -std=c++20 -O3 -I rank-raster-cpp/include example.cpp -o example
./example
```

## Tests

From a Git checkout, run CTest in the C++ directory.

```sh
cmake -S . -B build && cmake --build build && ctest --test-dir build -C Release --output-on-failure
```

The header ZIP carries the same differential test. Inside the extracted header package, run `c++ -std=c++20 -O2 -I include test.cpp -o package-test && ./package-test`.

## Measured behavior

The shipped header checks that every adjacent pair of input keys is in nondecreasing unsigned order before using timestamps as array indices. It throws `std::invalid_argument` for a zero width or an inversion. AArch64 NEON fills missing rank slots in blocks; the scalar path is portable C++20. More than 65,535 readings select 32-bit ranks. Sparse time spans use a general event sweep.

On 32,768 sorted NYC taxi pickups per date at a width of **300 seconds**, the safety-checked code took 12.5%–16.8% less median time than the fastest applicable comparator in each April/November arm across two workers on an Apple M1 Pro. All 32 paired observations in the final reattestation were faster. Other widths missed the study's complete release criterion. The scalar build passed the functional suite; the measured timing claim is for the AArch64 build. [Safety-checked evidence](../python/benchmarks/native/packaged-reattest/) · [Original and expanded control sets](../python/benchmarks/native/)

## Version and registry

Pin the Git tag `rank-raster-profile-cpp-v0.1.0` or the versioned ZIP. The bundled `SHA256SUMS` lists the package, proof and paper. [Language release decisions](../README.md#version-and-installation)
