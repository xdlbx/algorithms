# Rank Raster Profile in Python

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
