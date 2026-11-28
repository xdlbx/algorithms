# Cadence Fold Counter in Python

[Algorithm guide](../README.md) · [Research paper](../Cadence-Fold-Counter.pdf)

## Overview and API

`count(keys, w, c)` returns the number of integer origins from 0 through w−1 for which each half-open bin [p+kw, p+(k+1)w) contains at most c events. Supply a nondecreasing indexable sequence of unsigned 64-bit event ticks, a positive unsigned 64-bit width, and a positive integer capacity. The function reads the input, preserving duplicate events. An empty sequence or at most c events admits all w origins. A capacity-spaced pair of equal ticks rules out all origins.

The implementation scans every c-th event in each lane, summarizes excursion depths and accumulates excluded residues. Widths through 4,096 use a Python integer mask. Larger widths use sparse interval union. Run the examples from this directory with Python 3.10 or newer.

## Source usage

```python
from cadence_fold_counter import count

assert count([5, 9], 7, 1) == 4
assert count([(1 << 64) - 1] * 2, 7, 1) == 0
```

## Local package usage

Build or install the local project in an isolated environment. The import name is `cadence_fold_counter`. A wheel contains the public Python module and package metadata.

```sh
python3 -m venv /tmp/cadence-fold-python
/tmp/cadence-fold-python/bin/pip install .
(cd /tmp && /tmp/cadence-fold-python/bin/python -c 'from cadence_fold_counter import count; assert count([5, 9], 7, 1) == 4')
```

[Python package metadata](pyproject.toml)

## Tests

```sh
python3 -m unittest -v test_cadence_fold_counter
python3 benchmarks/recorded-holdout/test_controls.py
```

The public API suite checks the count against physical bins on small multisets, large coordinates and widths at the mask cutoff, and includes million-event cases. The comparator suite checks all applicable study methods independently.

## Version and registry

Version 0.1.0 is a source and local-package research version. The two-worker CPython study qualified 0 of 12 recorded source/width/capacity settings. A public registry release has not been made. [Scope and decisions](benchmarks/recorded-holdout/README.md)

## Benchmarks

The primary measurements use CPython; the preselected PyPy and Cython subsets use one fresh process per stage. Data selection, competitors, runtime modes and per-query output are documented in the [reproduction guide](benchmarks/recorded-holdout/README.md).
