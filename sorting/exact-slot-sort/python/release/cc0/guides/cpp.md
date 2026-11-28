# C++ source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

The public interface is a header-only C++20 library. Sorting headers are named `sort.hpp`. Interval headers use the module's underscored name. Keep the headers together. From this directory, use `cmake -S . -B build`, `cmake --build build --config Release` and `ctest --test-dir build -C Release --output-on-failure`. A consuming CMake project can also use `add_subdirectory` with this source folder and link the `algorithms::` interface target named in CMakeLists.txt.

Mean Width Pair Sort and Rank Raster Profile also supply C ABI sources in their respective `native/` folders. Build one with `cmake -S native -B native-build -DCMAKE_BUILD_TYPE=Release` and `cmake --build native-build --config Release`. Their Python and Ruby wrappers can load the resulting local shared library.
