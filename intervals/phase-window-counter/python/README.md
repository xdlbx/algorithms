# Phase Window Counter in Python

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

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `phase-window-counter`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

The independent bitset baseline in the test suite uses Python 3.10 or newer. From this directory, run with Python 3.12 as used in the study.

```sh
python3.12 test_counter.py
```

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to PyPI, this section will identify its verified distribution name and version. The local-package instructions above are available now.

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
