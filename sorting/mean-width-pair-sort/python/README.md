# Mean-Width Pair Sort in Python

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#mean-width-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Mean-Width Pair Sort was slower than NumPy histogram with list conversion (**170.19&nbsp;ms** versus **49.12&nbsp;ms**). The NumPy time includes converting the list and writing the result back. The compiled binding took 77.29 ms on the same input. [Tested implementation](../../exact-slot-sort/python/benchmarks/benchmark.py) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

When a meter reports once a minute at varying seconds, `sort_in_place(keys)` can reconstruct the timestamp order from the batch. The times `[180, 61, 297, 58, 165]` use five fitted 48-second buckets and sort to `[58, 61, 165, 180, 297]`. [How meter times fit into five buckets](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Mean-Width-Pair-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

With Python 3.9+, pass a mutable Python `list` of integers from 0 through 2⁶⁴−1. `sort_in_place(keys)` sorts it in place, preserves duplicates and returns the route taken. Run the examples from this directory.

<details>
<summary>Signed keys and record order</summary>

For signed 64-bit order, add 2⁶³ to each key before sorting and subtract it afterward. To retain associated records, carry their identities separately and define how to order ties.

</details>

## Source usage

Run the example in this directory with the source module on the import path.

```python
from mean_width_pair_sort import sort_in_place
keys = [2**64 - 1, 8, 0, 8]
route = sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
mean-width-pair-sort @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=sorting/mean-width-pair-sort/python
```

<details>
<summary>Install and check the pinned requirement</summary>

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import mean_width_pair_sort as m; keys = [7, 1, 7, 0]; m.sort_in_place(keys); assert keys == [0, 1, 7, 7]'
```

</details>

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `mean-width-pair-sort`, version 0.1.1. The manifest is [pyproject.toml](pyproject.toml).

## Tests

Run `python3 -m unittest discover -v` in this directory.

<details>
<summary>Coverage, independent checks and reproduction</summary>

From this directory, the same 9 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='mean_width_pair_sort.py,mean_width_pair_sort_native.py,sorter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_mean_width_pair_sort.py` remains available. The shared differential suite checks 20,168 inputs against independent ordering and route references. The compatibility test also calls the source entry point with duplicates and unsigned extrema while a second reference points to the caller’s list. A C++20 compiler builds the real ABI-1 shared library for the native integration cases. Set `PUBLIC_MWPS` to test an existing build. Missing or incompatible ABI symbols, native error returns and a simulated non-eight-byte storage width are exercised with test doubles. Valid routes and invalid-key rejection also run against the actual library.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| mean_width_pair_sort.py | 32/32 | 16/16 |
| mean_width_pair_sort_native.py | 41/41 | 12/12 |
| sorter.py | 2/2 | None |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](../../exact-slot-sort/python/benchmarks/python-coverage/coverage.csv)

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Optional compiled Mean-Width sort

Use the optional C++20 library when you want to test the native binding. The default call uses the pure-language implementation.

<details>
<summary>Build, load and test the optional native library</summary>

The 0.1.1 package also includes an explicit loader for the version-1 native library. From this language directory, build with CMake and a C++20 compiler.

~~~sh
cmake -S ../cpp/native -B build/mwps-native -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PWD/build/mwps-install"
cmake --build build/mwps-native --config Release && cmake --install build/mwps-native --config Release
~~~

The following example uses the macOS filename and an ordinary Python list. The loader uses standard-library ctypes and array. Keys must fit unsigned 64-bit words. Each call converts to private storage and writes its result back into the supplied list.

~~~python
from mean_width_pair_sort_native import NativeMeanWidthPairSort

sorter = NativeMeanWidthPairSort.load("build/mwps-install/lib/libmean_width_pair_sort_v1.dylib")
keys = [2**64 - 1, 8, 0, 8]
route = sorter.sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
~~~

Use the [.so or .dll path and pinned-checkout instructions](../cpp/native/README.md) for other platforms or a reader installing from a standalone language package. The [shared-library source](https://github.com/xdlbx/algorithms/tree/main/sorting/mean-width-pair-sort/cpp/native) lives in the repository. Pass a trusted, locally built library of the same process architecture. Time measurements of the earlier instrumented bindings are available in the [FFI diagnostic](../python/benchmarks/native-binding/).

</details>

## Benchmarks

The [shared Python sorting benchmark](../../exact-slot-sort/python/benchmarks/README.md) describes the workload, controls, timing protocol and results. The [native binding study](benchmarks/native-binding/README.md) measures Python-to-C++ costs and the [missing-cells study](benchmarks/missing-cells/README.md) tests the sparse-strata guarantee.
