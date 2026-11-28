# Mean-Width Pair Sort in Python

[Algorithm guide](../README.md) · [Research paper](../Mean-Width-Pair-Sort.pdf)

## Overview and API

Pass a mutable Python list of integer keys in the inclusive range 0 through 2⁶⁴−1. The function mutates that list and returns the selected route. Signed 64-bit integer keys can be encoded by adding 2⁶³ to each mathematical value. Subtract 2⁶³ after sorting to recover the signed keys. The scalar API returns only sorted keys. Keep record identities with a separate, explicitly defined tie policy if you need to recover payload order. 

Run the commands from this language directory with Python 3.9 or newer.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from mean_width_pair_sort import sort_in_place
keys = [2**64 - 1, 8, 0, 8]
route = sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `mean-width-pair-sort`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

Run the checks from this directory.

```sh
python3 test_mean_width_pair_sort.py
```

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to PyPI, this section will identify its verified distribution name and version. The local-package instructions above are available now.

## Optional compiled Mean-Width sort

The 0.1.0 package also includes an explicit loader for the version-1 native library. From this language directory, build with CMake and a C++20 compiler. The default API above continues to use the pure-language implementation.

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

## Benchmarks

The [shared Python sorting benchmark](../../exact-slot-sort/python/benchmarks/README.md) describes the workload, controls, timing protocol and results. The [native binding study](benchmarks/native-binding/README.md) measures Python-to-C++ costs and the [missing-cells study](benchmarks/missing-cells/README.md) tests the sparse-strata guarantee.
