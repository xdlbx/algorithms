# CadenceFoldCounter for C++

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Across eight held-out PhysioNet ECG records (2,048 beats, width 1,280 ticks, capacity 15), the paired median was 1.021× the fastest alternative’s time in worker A. On the second record, the bitset counter was fastest and C++ Cadence Fold took 2.29× its time.
>
> [Bitset counter code](../python/benchmarks/native/controls.hpp#L77) · [Timings](../python/benchmarks/native/heldout/pairs.csv)
<!-- /performance-verdict -->

For a periodic event log, this counter measures how many reporting-grid offsets keep every bin within a chosen capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Include the header and pass a span of nondecreasing `std::uint64_t` keys and a positive width. The capacity must also be positive. The result is the number of admissible phases as an unsigned 64-bit integer.

## Source usage

```cpp
#include "cadence_fold_counter.hpp"
#include <array>

int main() {
    using namespace research::algorithms::intervals;
    std::array<std::uint64_t, 4> keys{0, 0, 1, 3};
    return cadence_fold_count(keys, 3, 2) == 1 ? 0 : 1;
}
```

### Install from GitHub

Save the example above as `app.cpp` in your consumer project. This `CMakeLists.txt` fetches an immutable, experiment-only source revision, verifies the source archive and links the public C++20 interface target.

```cmake
cmake_minimum_required(VERSION 3.28)
project(consumer LANGUAGES CXX)
include(FetchContent)
FetchContent_Declare(
  cadence_fold_counter_source
  URL https://codeload.github.com/xdlbx/algorithms/tar.gz/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
  URL_HASH SHA256=27eb1524b15815af9e8b272fab9547292530cbd345560ef0d5754dedfc5034bb
  SOURCE_SUBDIR intervals/cadence-fold-counter/cpp
  EXCLUDE_FROM_ALL
)
FetchContent_MakeAvailable(cadence_fold_counter_source)
add_executable(app app.cpp)
target_link_libraries(app PRIVATE algorithms::cadence_fold_counter)
```

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target app
```

Run `build/app` with a single-configuration generator, or `build/Release/app.exe` with Visual Studio. The first configure needs internet access.

## Local package usage

The package is header-only and uses C++20. Include this directory in your compiler search path. A CMake consumer may call `add_subdirectory` on this directory and link the interface target `algorithms::cadence_fold_counter`.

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
