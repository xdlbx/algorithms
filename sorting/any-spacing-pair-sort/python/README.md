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

From this directory, the same 2 unit tests run with standard-library unittest or pytest. To measure the implementation files, install pytest and coverage.py in a test environment and run:

```sh
python3 -m unittest discover -v
python3 -m pytest -q
python3 -m coverage run --branch --include='any_spacing_pair_sort.py,sorter.py' -m unittest discover
python3 -m coverage report -m
```

The standalone command `python3 test_any_spacing_pair_sort.py` remains available. The shared differential suite checks 20,168 inputs against independent ordering and route references. The compatibility test also calls the source entry point with duplicates and unsigned extrema while a second reference points to the caller’s list.

| Measured source | Executable lines | Branch outcomes |
|---|---:|---:|
| any_spacing_pair_sort.py | 33/33 | 16/16 |
| sorter.py | 2/2 | None |

CPython 3.12.13 with coverage.py 7.17.5 and pytest 9.2.0 recorded all listed lines and branch outcomes. [Per-file coverage data](../../exact-slot-sort/python/benchmarks/python-coverage/coverage.csv)

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.314x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Python sorting benchmark](../../exact-slot-sort/python/benchmarks/README.md) describes the workload, controls, timing protocol and results.
