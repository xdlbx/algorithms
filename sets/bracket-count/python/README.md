# Sorted set intersection in CPython

[![CC0 original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![No qualifying speed advantage](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](benchmarks/discovery/)

> [!IMPORTANT]
> **Research only. Bracket Count took 54–60% more time than the quickest measured one-shot control** at the paired median across two workers on 199 census list pairs. Four-lane SIMD was the most frequent winner. For callers with two existing Roaring bitmaps, PyRoaring’s `intersection_cardinality` beat Bracket Count on 198 of 199 inputs in each worker. [Native comparisons](benchmarks/discovery/counts.cpp#L100) · [PyRoaring cardinality](https://pyroaringbitmap.readthedocs.io/en/latest/) · [All measured methods](benchmarks/discovery/results/methods.csv)

A search interface can use the scalar result as the exact number of documents common to two already sorted filter lists. [What problem does this solve?](../README.md#what-problem-does-this-solve)

The experiment counts shared IDs in two sorted, duplicate-free buffers of unsigned 32-bit integers. Python passes the buffers to native C++ code. The study driver validates the full count on every call. For reproducibility, it includes the exact CPython, NumPy and PyRoaring versions used.

## Run the source experiment

From the discovery directory, replay the stored results with Python 3.9 or later.

```sh
cd benchmarks/discovery
python3 analyze.py results --verify
```

To repeat the benchmark, use the pinned installation and compiler commands in the study. The source is available from GitHub at the frozen implementation commit. The project issued no installable performance release. [Source at the measured revision](https://github.com/xdlbx/algorithms/tree/a133b0b87be714e0416b8b698035fd3c1f2c1543/sets/bracket-count/python/benchmarks/discovery) · [Inputs, build instructions and timings](benchmarks/discovery/) · [Technical note](../Bracket-Count.pdf) · [Lean certificate](../BracketCount.lean) · [CC0 reuse terms](../../../README.md#reuse)
