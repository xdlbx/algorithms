# C++ sorting benchmarks

[Algorithm guide](../../README.md) · [C++ implementation](../README.md) · [Research paper](../../Exact-Slot-Sort.pdf)

## Overview

The suite compares five sorting candidates and nine controls on shared unsigned 64-bit inputs.

## Reproduce

Run `python3 sorting/exact-slot-sort/python/benchmarks/fixtures/generate.py` then `sh sorting/exact-slot-sort/cpp/benchmarks/run.sh` at the repository root.

## Methods and verification

Apple M1 Pro, macOS 15.7.7, Apple Clang 17.0.0/libc++, C++20, -O3 -DNDEBUG and native tuning. The driver replays 264 inputs (44 workload/size groups, one warm-up and five measured seeds each), randomizes family order within size and replication and method order inside each fixture, times allocation and output copy-back, and checks output and candidate route outside timing. The output CSV stores 3,080 timings for five candidates and nine comparators. The standalone test also exhaustively enumerates 411,771 short inputs over three seven-value alphabets and checks 501 targeted or seeded arrays.

External sources are pinned. [Highway 1.4.0](https://github.com/google/highway/tree/1.4.0/hwy/contrib/sort) provides VQSort; [Ska Sort](https://github.com/skarupke/ska_sort/blob/2c14d4bf7b667032ed28a481065f721385e33849/ska_sort.hpp) and [C++ TimSort](https://github.com/timsort/cpp-TimSort/blob/3f5ebd06264297b8a754ac14b2ba9bad85b8c651/include/gfx/timsort.hpp) are vendored with their licenses. The rest of the panel includes std::sort, a prescan followed by std::sort, optimized byte LSD radix, direct counting bounded to 4n slots, low-bit-compressed counting and a histogram/scatter bucket sort with the same upper dyadic estimate. All methods mutate the caller's unsigned 64-bit vector. The two-slot kernel uses an occupancy byte and up to two uninitialized 64-bit words per physical bucket, reading only live entries.

## Recorded results

[Raw timing rows](timings.csv) record the input, repetition, method, elapsed nanoseconds and route.
