# Peak Pair Profile in Python

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** For 32,768 NYC yellow-taxi pickups per date on a 300-second grid, the NumPy grid histogram finished first on all eight held-out dates in one worker. Python Peak Pair took 2.83× its time at the paired median. Use the NumPy grid histogram as the starting comparison for this workload.
>
> [NumPy grid histogram code](benchmarks/controls.py#L114) · [Timings](benchmarks/interpreted/summary.csv)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Paper](../Peak-Pair-Profile.pdf)

## Overview and API

For each integer origin p from zero through width−1, assign timestamp x to bin floor((x−p)/width). Return ascending (peak occupancy, number of origins) entries. Their counts sum to width. Input timestamps must be sorted unsigned 64-bit integers. Duplicate timestamps are separate events. The width must be a positive unsigned 64-bit integer. An empty input yields a peak of zero at every origin.

## Source usage

Run from this language directory.

```python
from peak_pair_profile import profile
assert profile([0, 0, 1, 3], 3) == [(2, 1), (3, 2)]
```

### Install from GitHub

Add this pinned source dependency to your project’s `requirements.txt`. The subdirectory selects the Python distribution for this algorithm.

```text
peak-pair-profile @ git+https://github.com/xdlbx/algorithms.git@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb#subdirectory=intervals/peak-pair-profile/python
```

From your project’s Python environment, install the requirement and call the public function.

```sh
python -m pip install -r requirements.txt
python -c 'import peak_pair_profile as m; assert m.profile([0, 1], 3) == [(1, 1), (2, 2)]'
```

## Local package usage

```sh
python -m pip install .
python -c "from peak_pair_profile import profile; print(profile([0, 0, 1, 3], 3))"
```

## Tests

```sh
python -m unittest discover -p "test_peak_pair_profile.py"
```

## Version and registry

Source package version 0.1.0. [Language-specific release status and installation](../README.md#version-and-installation). A full Git commit can pin a research revision.
