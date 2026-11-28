"""Run with the locally installed wheel and a path to the locally built shared library."""
import itertools
import sys
from mean_width_pair_sort import sort_in_place
from mean_width_pair_sort_native import NativeMeanWidthPairSort

sorter = NativeMeanWidthPairSort.load(sys.argv[1])
for n in range(7):
    for values in itertools.product((0, 1, 3, 2**64-1),repeat=n):
        keys = list(values)
        alias = keys
        oracle = keys.copy()
        assert sorter.sort_in_place(keys) == sort_in_place(oracle)
        assert alias is keys and keys == oracle == sorted(values)
for inval in (-1, 2**64, 1.5, None):
    keys = [9, inval, 0]
    try:
        sorter.sort_in_place(keys)
    except (OverflowError, TypeError):
        assert keys == [9, inval, 0]
    else:
        raise AssertionError("invalid input accepted")
print("Python checked 5,461 value sequences, routes, aliasing and invalid calls")
