# Anchor Mask Counter in Python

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
