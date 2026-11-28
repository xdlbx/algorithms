# PeakPairProfile for C++

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** For 32,768 NYC yellow-taxi pickups per date on a 300-second grid, the static histogram finished first on all eight held-out dates in one worker. C++ Peak Pair took 2.13× its time at the paired median. Use the static histogram as the starting comparison for this workload.
>
> [Static histogram code](../python/benchmarks/native/peak.hpp#L159) · [Timings](../python/benchmarks/native/results/summary.csv)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Include the header and pass a span of nondecreasing `std::uint64_t` keys and a positive width. The result is a vector of (peak occupancy, number of phases) pairs ordered by peak. Empty input returns (0, width).

## Source usage

```cpp
#include "peak_pair_profile.hpp"
#include <array>

int main() {
    using namespace research::algorithms::intervals;
    std::array<std::uint64_t, 4> keys{0, 0, 1, 3};
    return peak_pair_profile(keys, 3) == PeakProfile{{2, 1}, {3, 2}} ? 0 : 1;
}
```

### Install from GitHub

Save the example above as `app.cpp` in your consumer project. This `CMakeLists.txt` fetches an immutable, experiment-only source revision, verifies the source archive and links the public C++20 interface target.

```cmake
cmake_minimum_required(VERSION 3.28)
project(consumer LANGUAGES CXX)
include(FetchContent)
FetchContent_Declare(
  peak_pair_profile_source
  URL https://codeload.github.com/xdlbx/algorithms/tar.gz/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
  URL_HASH SHA256=27eb1524b15815af9e8b272fab9547292530cbd345560ef0d5754dedfc5034bb
  SOURCE_SUBDIR intervals/peak-pair-profile/cpp
  EXCLUDE_FROM_ALL
)
FetchContent_MakeAvailable(peak_pair_profile_source)
add_executable(app app.cpp)
target_link_libraries(app PRIVATE algorithms::peak_pair_profile)
```

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target app
```

Run `build/app` with a single-configuration generator, or `build/Release/app.exe` with Visual Studio. The first configure needs internet access.

## Local package usage

The package is header-only and uses C++20. Include this directory in your compiler search path. A CMake consumer may call `add_subdirectory` on this directory and link the interface target `algorithms::peak_pair_profile`.

## Tests

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
```

The executable checks 51,149 input/width pairs against an independent phase-by-phase occupancy oracle and includes maximum-coordinate, maximum-width, zero-parameter and million-key cases. [Native controls and observed timings](../python/benchmarks/native/)

## Version and registry

Version 0.1.0 is available from the research checkout.

[Packaged-entry timing check against the frozen kernels](../../peak-pair-profile/python/benchmarks/native/package-check/)
