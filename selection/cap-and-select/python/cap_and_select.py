"""Exact uint32 order statistics with an inclusive fixed cap of 255."""

import ctypes
from functools import lru_cache
from operator import index

import numpy as np

DTYPE = np.dtype(np.uint32)
CAP = 255


def checked(values, ranks):
    if (not isinstance(values, np.ndarray) or values.dtype != DTYPE or values.ndim != 1
            or not values.flags.c_contiguous or not values.flags.aligned):
        raise ValueError("expected a contiguous, aligned one-dimensional uint32 array")
    ranks = tuple(index(rank) for rank in ranks)
    if len(ranks) != 4 or any(not 0 <= rank < values.size for rank in ranks):
        raise ValueError("expected four valid zero-based ranks")
    return ranks


def select_counts(values, ranks):
    ranks = checked(values, ranks)
    bins = np.minimum(values, CAP + 1).astype(np.intp)
    cumulative = np.bincount(bins, minlength=CAP + 2).cumsum()
    slots = np.searchsorted(cumulative, ranks, side="right").astype(DTYPE)
    missing = slots == CAP + 1
    if missing.any():
        tail = values[values > CAP]
        adjusted = np.asarray(ranks, dtype=np.intp)[missing] - cumulative[CAP]
        tail.partition(adjusted)
        slots[missing] = tail[adjusted]
    return slots


def native_methods(path):
    library = ctypes.CDLL(str(path))
    word = ctypes.POINTER(ctypes.c_uint32)
    size = ctypes.c_size_t
    methods = {}
    for name in ("striped", "scalar", "nth", "radix"):
        function = getattr(library, "quantile_" + name)
        function.argtypes = [word, size, ctypes.POINTER(size), word]
        function.restype = ctypes.c_int

        def run(values, ranks, function=function):
            ranks = (size * 4)(*checked(values, ranks))
            out = np.empty(4, dtype=DTYPE)
            if function(values.ctypes.data_as(word), values.size, ranks, out.ctypes.data_as(word)):
                raise MemoryError("native selection could not allocate its scratch buffer")
            return out

        methods[name] = run
    return methods


@lru_cache(maxsize=1)
def _installed_kernel():
    from _cap_and_select_native import __file__ as path

    return native_methods(path)["striped"]


def select_native(values, ranks):
    """Return four exact ranks using the native kernel from the installed wheel."""
    return _installed_kernel()(values, ranks)
