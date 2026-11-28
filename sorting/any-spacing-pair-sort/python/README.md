# Any-Spacing Pair Sort in Python

[Algorithm guide](../README.md) · [Research paper](../Any-Spacing-Pair-Sort.pdf)

## Overview and API

Pass a mutable Python list of integer keys in the inclusive range 0 through 2⁶⁴−1. The function mutates that list and returns the selected route. Signed 64-bit integer keys can be encoded by adding 2⁶³ to each mathematical value. Subtract 2⁶³ after sorting to recover the signed keys. The scalar API returns only sorted keys. Keep record identities with a separate, explicitly defined tie policy if you need to recover payload order. 

Run the commands from this language directory with Python 3.9 or newer.

## Source usage

Run the example in this directory with the source module on the import path.

```python
from any_spacing_pair_sort import sort_in_place
keys = [2**64 - 1, 8, 0, 8]
route = sort_in_place(keys)
assert keys == [0, 8, 8, 2**64 - 1]
```

## Local package usage

Install this checkout in an isolated environment, then use the same import from any working directory.

```sh
env_dir=$(mktemp -d)
python3 -m venv "$env_dir"
"$env_dir/bin/python" -m pip install .
```

The local distribution is `any-spacing-pair-sort`, version 0.1.0. The manifest is [pyproject.toml](pyproject.toml).

## Tests

Run the checks from this directory.

```sh
python3 test_any_spacing_pair_sort.py
```

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to PyPI, this section will identify its verified distribution name and version. The local-package instructions above are available now.

## Benchmarks

The [shared Python sorting benchmark](../../exact-slot-sort/python/benchmarks/README.md) describes the workload, controls, timing protocol and results.
