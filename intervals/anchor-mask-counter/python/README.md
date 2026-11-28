# Anchor Mask Counter in Python

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run the commands from this language directory with Python 3.9 or newer.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from anchor_mask_counter import count
assert count([0, 1], 4, 1) == 1
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `anchor-mask-counter`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

Run the checks from this directory.

```sh
python3 test_counter.py
```

The differential suite performs 12,760 comparisons with an independent bin-occupancy oracle. It includes duplicate keys, positive witness gaps of 1, 63, 64 and 65, unsigned extremes, and invalid parameters.

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to PyPI, this section will identify its verified distribution name and version. The local-package instructions above are available now.


## Benchmarks

See the [shared benchmark and reproduction guide](benchmarks/README.md) for the timed controls, input families and validation protocol.
