# Python sorting benchmarks

[Algorithm guide](../../README.md) · [Python implementation](../README.md) · [Research paper](../../Exact-Slot-Sort.pdf)

## Overview

Five standalone Python implementations sort an existing list of unsigned 64-bit integers. Their public function, `sort_in_place(keys)`, mutates the supplied list and returns the route taken. Keys in the documented domain are a precondition. Python's arbitrary-precision integer arithmetic preserves all 64 bits. The candidates call CPython's `list.sort` on fallback.

To see a placement or repair, start with a generated case. `aligned_jitter` puts one random key in every aligned interval, `one_late` creates one collision, `half_shift` moves the interval boundaries, and `nondyadic_triple` tests a five-unit interval. These inputs isolate how each route works. [Fixture definitions](fixtures/generate.py) · [Input sizes and seeds](fixtures/)

To compare on recorded measurements, use `trace_seconds` and `trace_voltage`. Both use values from the UCI household electricity dataset, shuffled for this sorting experiment. The timestamps in this excerpt form an exact one-minute progression. The voltage keys can repeat. For workloads defined by independent benchmark authors, use the PBBS, NASA and Sort Benchmark runs. [UCI sample and extraction](fixtures/source/) · [Controls for regular timestamps](strengthened-controls/) · [Public benchmark runs and timing boundaries](public-workloads/)

## Reproduce

The recorded run used arm64 CPython 3.12.13 and the NumPy 2.5.5 macOS arm64 wheel on an Apple M1 Pro. From the repository root, with Python 3.12 available.

```sh
python3.12 -m venv sorting/exact-slot-sort/python/benchmarks/.venv
sorting/exact-slot-sort/python/benchmarks/.venv/bin/python -m pip install -r sorting/exact-slot-sort/python/benchmarks/requirements.txt
sorting/exact-slot-sort/python/benchmarks/.venv/bin/python sorting/exact-slot-sort/python/benchmarks/check.py
python3 sorting/exact-slot-sort/python/benchmarks/fixtures/generate.py
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py sorting/exact-slot-sort/python/benchmarks/.venv/bin/python sorting/exact-slot-sort/python/benchmarks/benchmark.py --output /tmp/python-sorting-replay.csv
```

The checks compare results and execution routes with independent reference calculations on 20,168 inputs per implementation. They cover exhaustive short arrays, zero and maximal uint64 values, duplicate keys, both hole positions for one-spill repair, multiple collisions, and translated strata with non-power-of-two widths. Each algorithm directory contains a standalone test entry.

## Methods and verification

`python-list-sort` calls the installed CPython's adaptive stable list sorter. NumPy's named quicksort, heapsort and stable modes run on contiguous uint64 arrays. The NumPy documentation describes integer stable sorting with radix sort. `numpy-bounded-histogram-or-stable` is a study baseline, using a count array when the integer range has at most 4n entries, otherwise NumPy stable sort. The histogram subtracts the uint64 minimum before conversion to signed relative counts. [CPython sorting notes](https://github.com/python/cpython/blob/v3.12.13/Objects/listsort.txt) · [NumPy sort kinds](https://numpy.org/doc/stable/reference/generated/numpy.sort.html)

- **List contract.** The five candidate names, `python-list-sort`, and all methods ending in `-list-roundtrip` start and end with an ordinary mutable Python list. NumPy round-trip times include list-to-uint64 conversion, sort, conversion of all keys back to Python integers, and replacement of list contents.
- **Typed-array contract.** Methods ending in `-ndarray-native` start and end with a contiguous uint64 ndarray. Times measure the sort after preparing the array. These rows answer a different end-to-end question from converting a Python list.

The benchmark checks each fixture's SHA-256, permutes block order within each repetition, and randomizes algorithm order inside each block. Every algorithm receives the same values in the same order. Fixture reads, initial copies, and comparison with a fully sorted reference occur outside the timed method call. Scratch allocation, fallback and write-back inside the sort are included. Python uses `perf_counter_ns`. Repetition zero warms all methods and is discarded. Each reported result has an exact key-for-key output check. The CSV records five measured repetitions per family and size. Runs used the shared experiment lock on the desktop host, without affinity pinning or deliberate cache flushing.

## Recorded results

At least one candidate had a lower median than Python list.sort in 21 of the 44 family-size cells. The best conversion-inclusive comparator beat all five candidates in each cell. On shuffled aligned jitter at 262,144 keys, the one-spill candidate took 103.4 ns/key, Python list.sort 220.4 ns/key, and the quickest NumPy list-to-list result 67.5 ns/key. The separately timed typed-array comparator reached 26.4 ns/key. These are medians of five runs per method on one machine.

The CSV retains the original experiment method IDs. The source directories are mapped as follows.

| Timing ID | Source directory |
| --- | --- |
| `dyadic-strict` | `sorting/exact-slot-sort/python` |
| `dyadic-one-spill` | `sorting/one-spill-sort/python` |
| `dyadic-pair-buckets` | `sorting/twin-bucket-sort/python` |
| `spacing-pair-sort` | `sorting/any-spacing-pair-sort/python` |
| `mean-width-pair-sort` | `sorting/mean-width-pair-sort/python` |
