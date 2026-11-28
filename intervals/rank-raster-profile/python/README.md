# Rank Raster Profile in Python

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** With ordinary Python lists of 32,768 NYC yellow-taxi pickups and 900-second bins, a rolling or fused frequency count beat pure Rank Raster on every date in both PyPy JIT workers. Rank Raster used 11.7–18.2% more time across the four paired medians. Compare these two counters first for this caller.
>
> [Rolling and fused frequency counters](benchmarks/pypy-900/controls.py#L46) · [Timings](benchmarks/pypy-900/summary.csv) · [Fastest counter per date](benchmarks/pypy-900/pairs.csv)
<!-- /performance-verdict -->

For a burst report, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Paper](../Rank-Raster-Profile.pdf)

## Overview and API

For each integer origin p from zero through width−1, assign timestamp x to bin floor((x−p)/width). Return ascending (peak occupancy, number of origins) entries. Their counts sum to width. Input timestamps must be sorted unsigned 64-bit integers. Duplicate timestamps are separate events. The width must be a positive unsigned 64-bit integer. An empty input yields a peak of zero at every origin.

## Source usage

Run from this language directory.

```python
from rank_raster_profile import profile
assert profile([0, 0, 1, 3], 3) == [(2, 1), (3, 2)]
```

### Packed native input

Build the portable companion with CMake from the algorithm directory. The native library uses the host compiler and CPU. On macOS its suffix is .dylib, on Windows it is .dll. The Python loader uses ctypes. The Ruby loader uses Fiddle. Keep the timestamp buffer immutable during a query.

```sh
cmake -S cpp/native -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release
```

```python
from rank_raster_profile import NativeProfile
from array import array
solver = NativeProfile("/absolute/path/to/librank_raster_profile_v1.so")
print(solver.profile(array("Q", [0, 0, 1, 3]), 3))
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
rank-raster-profile @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=intervals/rank-raster-profile/python
```

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import rank_raster_profile as m; assert m.profile([0, 1], 3) == [(1, 1), (2, 2)]'
```

## Local package usage

```sh
python -m pip install .
python -c "from rank_raster_profile import profile; print(profile([0, 0, 1, 3], 3))"
```

## Tests

```sh
python -m unittest discover -p "test_rank_raster_profile.py"
```

## Version and registry

Source package version 0.1.0. [Language-specific release status and installation](../README.md#version-and-installation). A full Git commit can pin a research revision.

The 900-second PyPy follow-up used ordinary Python lists and 16 fresh yellow-taxi dates. The warmed Python function beat all nine compiled entry points on all dates in both workers when list conversion was charged. A rolling or fused Python frequency counter still won every comparison, so the Python implementation remains research-only. [PyPy results and chart](benchmarks/pypy-900/)
