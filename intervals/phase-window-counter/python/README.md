# Phase Window Counter in Python

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#phase-window-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Phase Window took 120.53 µs per query. The fastest tested alternative on that month, the bitset counter, took 43.693 µs. None of the eight public query settings qualified in Python.
>
> [Bitset counter code](baselines.py#L50) · [Timings](benchmarks/public-workloads/results/paired.csv) · [All eight settings](benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a meter report with a per-bin cap, this function counts how many clock offsets work across all recorded readings. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Phase-Window-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run the commands from this language directory with Python 3.9 or newer.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from phase_window_counter import count
assert count([0, 1], 4, 1) == 1
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
phase-window-counter @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=intervals/phase-window-counter/python
```

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import phase_window_counter as m; assert m.count([0, 1], 3, 1) == 1'
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `phase-window-counter`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

From this directory, the same 2 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='counter.py,phase_window_counter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_counter.py` remains available. The direct-binning reference checks 22,876 cases, seven uint64-width extremes and three invalid parameter combinations. The differential tests use Python 3.10 or newer for the bitset reference. A separate check preserves the caller’s original sequence.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| counter.py | 2/2 | None |
| phase_window_counter.py | 43/43 | 28/28 |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](../../../sorting/exact-slot-sort/python/benchmarks/python-coverage/coverage.csv)

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

`counter.count(keys, w, c)` accepts a sorted ascending sequence of unsigned 64-bit keys, a positive uint64 width, and a positive capacity. The function returns an exact Python integer and leaves the input untouched. Keys and endpoints use integer arithmetic, including when translated phases would place a key in a negative-numbered bin. The first scan intersects the nonwrapping allowed intervals. The second stores only clipped forbidden intervals from wrapping windows, then sorts and merges those intervals.

From the repository root, using CPython 3.12.

```sh
python3.12 intervals/phase-window-counter/python/test_counter.py
python3 intervals/phase-window-counter/python/benchmarks/fixtures/generate.py
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py python3.12 intervals/phase-window-counter/python/benchmark.py
```

The test suite checks four methods against direct per-phase binning on 22,876 cases, followed by seven exact large-width cases and three rejected parameter cases. The recorded harness uses CPython 3.12.13 without third-party packages. It verifies fixture hashes, array lengths, sortedness, and equality with a separately computed event-sweep count. One warm-up and four measured repetitions use the shared fixtures. Family order within a repetition and method order within an input are randomized. The timed operation includes method-internal allocation and computation. Input loading and checking the return value are excluded.

The full event sweep builds and sorts signed endpoints for all forbidden intervals. Dense difference accumulates coverage in an array indexed by the phase, up to width 262,144. The integer bitset masks forbidden phases using Python integer operations and popcount. It runs when width ≤262,144 and width × max(1,n−c) ≤2³¹. The direct comparator assigns each key to its translated floor-division bin for each phase and can stop at the first overloaded bin. It runs when width ≤16,384 and width × max(1,n) ≤4,000,000. Both the candidate and full event sweep run on every input. Counts with wide phase domains can exceed 32 bits.

### Recorded result

The candidate had the lowest median of the eligible methods in 8 of 24 family-size cells and beat the full event sweep in 8 of 24. At 32,768 keys with a shared admissible interval, its median was 6.29 ms versus 10.25 ms for the best baseline, the dense difference array. In the dense-exclusion family, the difference array was faster. Cell counts compare four-trial medians and include narrow differences.

The [million-key correctness study](benchmarks/large-inputs/README.md) exercises all four implementations.
