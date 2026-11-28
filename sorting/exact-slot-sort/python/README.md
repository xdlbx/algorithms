# Exact Slot Sort in Python

[![CC0 1.0 Universal for original work](paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](paper/badges/native-platforms.svg)](release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Exact Slot Sort took **164.73 ms**. The fastest method tested was NumPy histogram with list conversion at **49.12 ms**. The NumPy time includes converting the list and writing the result back. [Tested implementation](benchmarks/benchmark.py) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [Measured times](benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

For a parallel file comparison, `sort_in_place(keys)` can put the first differing byte of each consecutive aligned block back in file order. The offsets `[27, 3, 17, 12]` occupy four different 8-byte blocks and sort to `[3, 12, 17, 27]` by direct placement. [Why one offset per block helps](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Exact-Slot-Sort.pdf)

## Overview and API

Pass a mutable Python list of integer keys in the inclusive range 0 through 2⁶⁴−1. The function mutates that list and returns the selected route. Signed 64-bit integer keys can be encoded by adding 2⁶³ to each mathematical value. Subtract 2⁶³ after sorting to recover the signed keys. The scalar API returns only sorted keys. Keep record identities with a separate, explicitly defined tie policy if you need to recover payload order. 

Run the commands from this language directory with Python 3.9 or newer.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from exact_slot_sort import sort_in_place
keys = [2**64 - 1, 8, 0, 8]
route = sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
exact-slot-sort @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=sorting/exact-slot-sort/python
```

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import exact_slot_sort as m; keys = [7, 1, 7, 0]; m.sort_in_place(keys); assert keys == [0, 1, 7, 7]'
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `exact-slot-sort`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

From this directory, the same 2 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='exact_slot_sort.py,sorter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_exact_slot_sort.py` remains available. The shared differential suite checks 20,168 inputs against independent ordering and route references. The compatibility test also calls the source entry point with duplicates and unsigned extrema while a second reference points to the caller’s list.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| exact_slot_sort.py | 19/19 | 8/8 |
| sorter.py | 2/2 | None |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](benchmarks/python-coverage/coverage.csv)

## Version and registry

This implementation is available from this repository for source use and local packaging. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.322x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Python sorting benchmark](benchmarks/README.md) describes the workload, controls, timing protocol and results.
