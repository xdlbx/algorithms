# Calling compiled Mean-Width Pair Sort from Python and Ruby

[Algorithm guide](../../../README.md) · [Python implementation](../../README.md) · [Research paper](../../../Mean-Width-Pair-Sort.pdf)

## Overview

On 262,144 shuffled meter timestamps, a single compiled call sorted an ordinary Python list in **39.97 ns/key** and a Ruby Array in **44.27 ns/key**. The median paired speedups over the fastest same-container library control were **1.55×** and **2.37×**. On measured voltages from the same source, NumPy’s bounded histogram and Ruby’s tally-based sort were faster. Their paired times divided by the binding’s times were **0.56×** and **0.34×**. The candidate took the collision fallback on these duplicate-rich inputs. [All 40 comparisons](results.md) · [Exact numeric summary](summary.csv)

| 262,144-key ordinary input | Python library time / binding | Ruby library time / binding |
|---|---:|---:|
| Meter timestamps, seconds | 1.55× | 2.37× |
| Meter voltage, centivolts | 0.56× | 0.34× |
| Shuffled keys spaced by three | 1.28× | 1.83× |
| Uniform unsigned integers | 0.72× | 1.10× |
| Skewed keys with extreme outliers | 0.79× | 0.59× |

At this size the ordinary-container timestamps ran **3.58×** faster than the pure Python port and **4.07×** faster than the pure Ruby port. Switching the same compiled bridge from Mean-Width to C++ standard sorting increased its paired end-to-end time by **2.17×** in Python and **2.04×** in Ruby. The two compiled paths share input and output copies. On measured voltage, the Ruby binding also lost to pure Ruby, with a pure/binding ratio of **0.82×**. [Raw Python observations](python.csv) · [Raw Ruby observations](ruby.csv)

## Public 0.1.0 loaders

A separate same-input experiment measures the checked, developer-facing [ABI 1 library and language loaders](../../../cpp/native/). The Python package uses standard-library ctypes and array instead of the diagnostic’s NumPy encoding. The Ruby package validates every key before conversion. The [package results](package-results.md) compare the actual public methods with a full panel of controls on the same 50 measured inputs per language. The accompanying [summary](package-summary.csv) and [Python](package-python.csv) and [Ruby](package-ruby.csv) raw files contain 800 timed calls.

## Where the time went

The median share of end-to-end timestamp time spent outside the FFI invocation was **87.8%** in Python and **88.6%** in Ruby at 262,144 keys. This includes encoding, decoding, in-place replacement and wrapper work. The C++ API accepts a vector, so the timed FFI invocation still includes copies into and out of native storage. With an already allocated uint64 NumPy array, Mean-Width ran in **4.91 ns/key**, a paired **5.41×** over the fastest NumPy control on these timestamps. A mutable Ruby byte string took **4.59 ns/key**. Array and binary-storage timings answer different caller questions. The CSV separately gives Numo sorting costs when the caller already owns a native NArray. [Binding implementation](bridge.cpp) · [Measured splits](summary.csv)

## Inputs, methods and verification

- Two sizes, 65,536 and 262,144, cover all five families. The real traces use the first available civil timestamps in seconds since 1970 and the first observed voltages in centivolts, shuffled reproducibly. The stride-three grid supplies an accepted placement case. Uniform full-width values and a skewed family with the unsigned extremes exercise rejection. The 36 fixtures shared with the primary suite have byte-identical SHA-256 hashes. The remaining 24 are larger instances of four existing families. [Fixture manifest](fixture-manifest.csv) · [Generator](fixtures.py) · [UCI data and CC BY 4.0 attribution](../../../../exact-slot-sort/python/benchmarks/fixtures/source/)
- A fixed seed shuffles family and method order in each language. Each family/size has one excluded warm-up and five measured fixtures. Every method gets a fresh mutable input outside the clock. Every full output is compared to an independent language-sorted result after timing, and the pure and compiled Mean-Width routes must agree. The shared advisory lock serializes participating benchmark processes. Desktop load, garbage collection and CPU frequency can still vary. Five observations per cell give descriptive ratios from this machine.
- The ordinary contracts start and finish with the caller’s list or Array and preserve its identity. Python converts through a contiguous NumPy uint64 ndarray, calls ctypes, converts to Python integers and assigns the entire slice. Ruby packs unsigned native-endian words into a fresh string, calls Fiddle, unpacks, and replaces the original Array. The measured Ruby host is little-endian. The prepacked input contracts perform allocation and fixture copying before timing.
- Python controls include list.sort, NumPy quicksort, heapsort, stable sort, and bounded histogram with stable fallback. Each NumPy method also has a prebuilt-ndarray timing. Ruby controls include Array#sort!, tally-based sorting, Numo with a round trip from Array, Numo with a byte-string round trip and Numo on a prebuilt NArray. A standard C++ sort behind the identical C ABI provides a matched control for both runtimes. The fastest library is chosen by median elapsed time per family and container. Summaries use median paired control/candidate times. [Python harness](bench.py) · [Ruby harness](bench.rb) · [Analysis](summarize.py)

## Reproduce

The measured host was an Apple M1 Pro with 16 GiB, macOS 15.7.7, Apple Clang 17.0.0 (clang-1700.0.13.5), arm64 libc++, CPython 3.12.13, NumPy 2.5.5, CRuby 4.0.6 without YJIT, Fiddle 1.1.8 and numo-narray-alt 0.12.0. The build below uses the measured optimized flags. The archive linked above has SHA-256 9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff.

Run from this directory with Python, NumPy, Ruby, Fiddle and Numo installed. Set UCI_ZIP to the downloaded UCI archive. This writes the new raw timings and summaries into the current directory.

~~~sh
study_tmp=$(mktemp -d)
c++ -std=c++20 -O3 -DNDEBUG -fPIC -shared bridge.cpp -o "$study_tmp/mean-width.so"
python3 fixtures.py "$UCI_ZIP" "$study_tmp/fixtures"
cmp fixture-manifest.csv "$study_tmp/fixtures/manifest.csv"
lock=../../../../exact-slot-sort/python/benchmarks/with_timing_lock.py
python3 "$lock" python3 bench.py "$study_tmp/mean-width.so" "$study_tmp/fixtures/manifest.csv" python.csv
python3 "$lock" ruby bench.rb "$study_tmp/mean-width.so" "$study_tmp/fixtures/manifest.csv" ruby.csv
python3 summarize.py
~~~

The experiment compiles the published C++ header unchanged. The SHA-256 of sort.hpp was 1daa5169e20d8898468b2847debd5e763bae03725de7bb19eaec15c9aa1cc57c, pairs.hpp was 0a56555a0797022ecb43ccdeeea88ac2a6073d72910d78f6c3a8925f2a4579b5, and grid.hpp was 001ca214d94adda5f48966645359f31f80852a294e07a447a0c71866d6d05cc7. Lean verifies the mathematical sorting model. These runs check the two diagnostic bindings and their machine-level data movement empirically.

To reproduce the additional ordinary-container package experiment, first build the [versioned native library](../../../cpp/native/) and make the [local Python package](../../README.md) and [local Ruby gem](../../../ruby/README.md) available to the same interpreters. Set PUBLIC_MWPS to the absolute path to the compiled ABI 1 library. Reuse the fixture directory, timing lock and diagnostic library from the earlier commands. Each harness adds the public loader as a timed method and selects ordinary-container comparisons.

~~~sh
python3 "$lock" python3 bench.py "$study_tmp/mean-width.so" "$study_tmp/fixtures/manifest.csv" package-python.csv "$PUBLIC_MWPS"
python3 "$lock" ruby bench.rb "$study_tmp/mean-width.so" "$study_tmp/fixtures/manifest.csv" package-ruby.csv "$PUBLIC_MWPS"
python3 summarize_package.py
~~~
