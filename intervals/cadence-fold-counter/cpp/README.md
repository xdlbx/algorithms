# CadenceFoldCounter for C++

## Overview and API

Include the header and pass a span of nondecreasing `std::uint64_t` keys and a positive width. The capacity must also be positive. The result is the number of admissible phases as an unsigned 64-bit integer.

## Source usage

```cpp
#include "cadence_fold_counter.hpp"
#include <array>

using namespace research::algorithms::intervals;
std::array<std::uint64_t, 2> keys{0, 1};
auto count = cadence_fold_count(keys, 4, 1);
// count == 1
```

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
