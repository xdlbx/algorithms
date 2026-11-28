# Cap and Select in Python

**Discovery lead.** The C-backed kernel passed the January screen. A stronger histogram control and July confirmation remain pending. [Comparison and scope](../README.md#performance-comparisons)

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

## Version and registry

Use a pinned repository revision for research. The candidate is pending further qualification.
