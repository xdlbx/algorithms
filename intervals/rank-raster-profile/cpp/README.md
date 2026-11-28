# Rank Raster Profile in C++

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```cpp
#include "rank_raster_profile.hpp"
#include <array>
int main() {
    std::array<std::uint64_t, 4> keys{0, 0, 1, 3};
    auto answer = research::algorithms::intervals::rank_raster_profile(keys, 3);
}
```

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
