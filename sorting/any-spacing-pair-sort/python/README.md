# Any-Spacing Pair Sort in Python

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#any-spacing-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Any-Spacing Pair Sort was slower than NumPy histogram with list conversion (**174.12&nbsp;ms** versus **49.12&nbsp;ms**). The NumPy time includes converting the list and writing the result back. [Tested implementation](../../exact-slot-sort/python/benchmarks/benchmark.py) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To order survey locations collected one per five-metre section, `sort_in_place(keys)` can use narrower power-of-two buckets. The distances `[15, 8, 22, 0, 11]` contain one pair on the fitted grid and sort to `[0, 8, 11, 15, 22]`. [Why the fitted 4-metre buckets work](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Any-Spacing-Pair-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

With Python 3.9+, pass a mutable Python `list` of integers from 0 through 2⁶⁴−1. `sort_in_place(keys)` sorts it in place, preserves duplicates and returns the route taken. Run the examples from this directory.

<details>
<summary>Signed keys and record order</summary>

For signed 64-bit order, add 2⁶³ to each key before sorting and subtract it afterward. To retain associated records, carry their identities separately and define how to order ties.

</details>

## Source usage

Run the example in this directory with the source module on the import path.

```python
from any_spacing_pair_sort import sort_in_place
keys = [2**64 - 1, 8, 0, 8]
route = sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
any-spacing-pair-sort @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=sorting/any-spacing-pair-sort/python
```

<details>
<summary>Install and check the pinned requirement</summary>

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import any_spacing_pair_sort as m; keys = [7, 1, 7, 0]; m.sort_in_place(keys); assert keys == [0, 1, 7, 7]'
```

</details>

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `any-spacing-pair-sort`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

Run `python3 -m unittest discover -v` in this directory.

<details>
<summary>Coverage, independent checks and reproduction</summary>

From this directory, the same 2 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='any_spacing_pair_sort.py,sorter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_any_spacing_pair_sort.py` remains available. The shared differential suite checks 20,168 inputs against independent ordering and route references. The compatibility test also calls the source entry point with duplicates and unsigned extrema while a second reference points to the caller’s list.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| any_spacing_pair_sort.py | 33/33 | 16/16 |
| sorter.py | 2/2 | None |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](../../exact-slot-sort/python/benchmarks/python-coverage/coverage.csv)

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Python sorting benchmark](../../exact-slot-sort/python/benchmarks/README.md) describes the workload, controls, timing protocol and results.
