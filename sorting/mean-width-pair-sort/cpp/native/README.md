# Mean-Width Pair Sort native ABI 1

This C-compatible shared library runs the existing C++20 Mean-Width Pair Sort on unsigned 64-bit keys. The Python and Ruby source directories contain optional loaders. Both bindings are research-only following the [comparison with identically wrapped alternatives](../../../exact-slot-sort/python/benchmarks/strengthened-controls/). Build the native library and its loader from the same revision.

## Build from a pinned checkout

Use the commit SHA for the version of the repository you are integrating. These commands select the current source checkout and record its revision before building. Keep ALG_REV with the resulting library for replay.

~~~sh
git clone https://github.com/xdlbx/algorithms.git algorithms
ALG_REV=$(git -C algorithms rev-parse HEAD)
git -C algorithms checkout --detach "$ALG_REV"
cd algorithms/sorting/mean-width-pair-sort
cmake -S cpp/native -B build/native -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PWD/build/native-install"
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
cmake --install build/native --config Release
~~~

To rebuild a previous revision, substitute its saved SHA for ALG_REV before checkout. Use CMake 3.20 or newer for the commands above, a C++20 compiler and its matching standard library. The native package is named mean_width_pair_sort_v1. Select the installed shared library for the host.

| Host | Installed path relative to the algorithm directory |
|---|---|
| macOS | build/native-install/lib/libmean_width_pair_sort_v1.dylib |
| Linux | build/native-install/lib/libmean_width_pair_sort_v1.so |
| Windows with MSVC | build/native-install/bin/mean_width_pair_sort_v1.dll |

## Callers and data contract

- The [public C header](mean_width_pair_sort.h) exposes the ABI version and an in-place sort for native-endian unsigned 64-bit words. The caller supplies writable storage and a count and keeps the buffer exclusively owned for the call. Unaligned byte storage is supported. The native wrapper sorts a private vector and copies back on success.
- Route statuses distinguish trivial input, direct placement, pair placement and comparison-sort fallback. Negative statuses distinguish an invalid argument, an allocation failure and an internal failure. Storage validity and the stated buffer length are the caller’s responsibility.
- The optional [Python loader](../../python/README.md) and [Ruby loader](../../ruby/README.md) check the ABI version before sorting. Each validates or converts the caller’s keys into private storage and replaces the caller’s ordinary container after success.
- The [FFI diagnostic](../../python/benchmarks/native-binding/) measured a separate instrumentation bridge. Its Python path uses NumPy for object conversion. Use its raw timings for that research configuration.

## Checked builds and public timings

The arm64 macOS Release build passed CTest using Apple Clang 17 and CMake 3.22.1. The [Python test](test_python.py) and [Ruby test](test_ruby.rb) each exercise all 5,461 sequences of up to six keys drawn from four boundary values, compare routes and outputs to the pure port, and check rejected inputs. Run each with an installed language package, followed by the absolute shared-library path. The [public-wrapper benchmark](../../python/benchmarks/native-binding/package-results.md) reports elapsed times and losses for these versioned loaders.
