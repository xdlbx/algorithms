# Cap and Select in Python

**Python v0.1.0 is available.** The installed native entry point used 16.4% less median time than the fastest measured control on eight Wikipedia pageview hours on Apple M1 Pro. The package passed clean-install correctness tests on Linux, Windows and macOS, on x64 and Arm64. [Release](https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0) · [Comparison and scope](../README.md#performance-comparisons)

## Overview and API

Pass an aligned, contiguous NumPy uint32 vector and four valid zero-based order-statistic ranks. The returned uint32 vector follows the caller's rank order, including repetitions. The input stays read-only. [Worked example](../README.md#what-problem-does-this-solve)

## Source usage

```python
import numpy as np
from cap_and_select import select_counts

counts = np.array([20, 4, 1, 2, 1], dtype=np.uint32)
assert select_counts(counts, (2, 3, 3, 3)).tolist() == [2, 4, 4, 4]
```

The example uses the NumPy implementation. To try the measured native variant, compile the library and use `native_methods(path)["striped"]` with the same arguments. [Native build and executable tests](benchmarks/)

## Local package usage

From a pinned checkout, enter this directory and install the package in a clean virtual environment. Building requires a C++17 compiler.

```sh
python -m pip install .
```

The installed native entry point accepts the same arrays and ranks.

```python
import numpy as np
from cap_and_select import select_native

counts = np.array([20, 4, 1, 2, 1], dtype=np.uint32)
assert select_native(counts, (2, 3, 3, 3)).tolist() == [2, 4, 4, 4]
```

## Tests

The wheel check builds from the source distribution, installs into an isolated virtual environment, and tests native rank selection, boundary values and invalid inputs. [Consumer test](benchmarks/consumer.py) · [Native platform jobs](https://github.com/xdlbx/algorithms/actions/workflows/cap-and-select-python.yml)

## Version and registry

The source build uses version `0.1.0`. The package is built with C++17 and tested with CPython 3.12 and NumPy 2.3.5. Pin the repository release or its source distribution. [Study and release status](../README.md)
