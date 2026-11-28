# Clock Repair in Python

**Research only.** The grouped Python-to-C prototype lost every discovery month against compiled linear merge controls. [Comparison and outcome](../README.md#performance-comparisons)

## Overview and API

Input arrays contain sorted timestamps in seconds as aligned, contiguous, one-dimensional NumPy int64 arrays. The return is a new int64 array of zero-based indices or −1. The API assumes sorted inputs. Tolerance is inclusive and nonnegative. [Problem and checked example](../README.md#what-problem-does-this-solve)

## Source usage

From this directory with NumPy installed:

```python
import numpy as np
from clock_repair import asof_indices

reports = np.array([36_000, 39_600], dtype=np.int64)  # 10:00, 11:00
wind = np.array([38_700, 43_500], dtype=np.int64)    # 10:45, 12:05
assert asof_indices(reports, wind, 3600).tolist() == [0, -1]
```

The [benchmark guide](benchmarks/) builds the C-backed variants and runs the exact-output suite.

## Version and registry

Use a pinned repository revision for research. No versioned package qualified.
