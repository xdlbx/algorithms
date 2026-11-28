# Anchor Mask Counter in Python

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Anchor Mask took 77.606 µs per query. The fastest tested alternative on that month, the bitset counter, took 43.693 µs. None of the eight public query settings qualified in Python.
>
> [Bitset counter code](../../phase-window-counter/python/baselines.py#L50) · [Timings](../../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a batch processor with bursty arrivals, this function counts clock offsets that keep every fixed-width batch within capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run the commands from this language directory with Python 3.9 or newer.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from anchor_mask_counter import count
assert count([0, 1], 4, 1) == 1
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
anchor-mask-counter @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=intervals/anchor-mask-counter/python
```

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import anchor_mask_counter as m; assert m.count([0, 1], 3, 1) == 1'
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `anchor-mask-counter`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

From this directory, the same 3 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='anchor_mask_counter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_counter.py` remains available. The suite includes 12,760 comparisons with an independent occupancy oracle, early-read termination, uint64 width extremes, invalid parameters, and a forced run through the Python 3.9 popcount fallback.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| anchor_mask_counter.py | 70/70 | 42/42 |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](../../../sorting/exact-slot-sort/python/benchmarks/python-coverage/coverage.csv)

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

See the [shared benchmark and reproduction guide](benchmarks/README.md) for the timed controls, input families and validation protocol.
