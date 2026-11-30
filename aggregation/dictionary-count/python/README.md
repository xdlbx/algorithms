# Dictionary Count for Python

Original work is dedicated to the public domain under [CC0 1.0](../../../LICENSE).

**Research only.** On three 65,536-row slices of January 2024 yellow-taxi data, the candidate required 1.01–1.59× the time of the fixed vector table with prepared dictionaries and 7.05–7.10× the time of the direct native scan with raw integers, measured at the three worker medians. There is no package release. [Compared C implementations](kernels.c) · [Measured comparisons](benchmarks/discovery/summary.csv)

## What does it count?

Given an Arrow column and a tuple of payment codes, `count_accepted` returns the number of matching, nonnull rows. Repeated requested codes count only once. A null dictionary entry represents a missing value. An analyst can use the result as the numerator of a payment-method share. [Problem and benchmark verdict](../README.md#what-problem-does-this-solve)

## Use from source

With PyArrow installed, compile the C kernels in this directory. The discovery build used Clang on ARM64 macOS. From this directory run the two commands below.

```sh
clang -O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared kernels.c -o kernels.so
python -m unittest -v
```

```python
import pyarrow as pa
from dictionary_count import count_accepted

payments = pa.array([2, None, 1, 2], type=pa.int64())
assert count_accepted(payments, (2,)) == 2
assert count_accepted(payments.dictionary_encode(), (2, 2)) == 2
```

The compiled research prototype accepts a single valid CPU Arrow int64 array or dictionary<int32, int64> array and a tuple of Python int64 values. `count_python` exposes a plain-Python decoded implementation. The source tests also run with `python -m pytest test_dictionary_count.py`. [Benchmark and environment](benchmarks/README.md) · [Lean model](../DictionaryCount.lean)

All timed public slices had zero null indices. Only the correctness suite covers nulls and poisoned inactive index payloads. The timing claim is confined to the measured ARM64 macOS machine. Linux, Windows, other architectures and other Python runtime modes have no measured speed result here.

The Python adapter reached **100% statement coverage (59/59)** and **100% branch coverage (12/12)** in the CPython 3.12 test run. The test cases exercise count semantics separately. The C implementation passed the same source suite under Clang’s undefined-behavior sanitizer. Native coverage percentages are unmeasured. [Refinement and verification record](benchmarks/REFINEMENTS.md)
