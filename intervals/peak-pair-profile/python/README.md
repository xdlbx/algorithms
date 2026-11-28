# Peak Pair Profile in Python

[Algorithm guide](../README.md) · [Paper](../Peak-Pair-Profile.pdf)

## Overview and API

For each integer origin p from zero through width−1, assign timestamp x to bin floor((x−p)/width). Return ascending (peak occupancy, number of origins) entries. Their counts sum to width. Input timestamps must be sorted unsigned 64-bit integers. Duplicate timestamps are separate events. The width must be a positive unsigned 64-bit integer. An empty input yields a peak of zero at every origin.

## Source usage

Run from this language directory.

```python
from peak_pair_profile import profile
assert profile([0, 0, 1, 3], 3) == [(2, 1), (3, 2)]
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
