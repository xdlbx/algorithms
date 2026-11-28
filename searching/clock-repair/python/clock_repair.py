"""Clock-guided predecessor search with a sorted-array precondition."""

import ctypes as C
from operator import index

import numpy as np

INT64 = np.dtype(np.int64)
INT64_MAX = np.iinfo(np.int64).max


def checked(observed, queries, tolerance):
    for value in (observed, queries):
        if (not isinstance(value, np.ndarray) or value.dtype != INT64 or value.ndim != 1
                or not value.flags.c_contiguous or not value.flags.aligned):
            raise ValueError("expected an aligned contiguous one-dimensional int64 array")
    tolerance = index(tolerance)
    if not 0 <= tolerance <= INT64_MAX:
        raise ValueError("tolerance must be a nonnegative int64")
    return tolerance


def _filter(observed, queries, predecessors, tolerance):
    if not observed.size:
        return np.full(queries.size, -1, dtype=INT64)
    chosen = observed[np.maximum(predecessors, 0)]
    # For a valid predecessor, modular subtraction equals the exact unsigned age.
    ages = queries.view(np.uint64) - chosen.view(np.uint64)
    return np.where((predecessors >= 0) & (ages <= np.uint64(tolerance)), predecessors, -1)


def searchsorted(observed, queries, tolerance):
    tolerance = checked(observed, queries, tolerance)
    ranks = np.searchsorted(observed, queries, side="right") - 1
    return _filter(observed, queries, ranks, tolerance)


def asof_indices(observed, queries, tolerance):
    tolerance = checked(observed, queries, tolerance)
    n = observed.size
    if not n:
        return np.full(queries.size, -1, dtype=INT64)
    active = queries >= observed[0]
    delta = queries.view(np.uint64) - observed.view(np.uint64)[0]
    rank = np.minimum(delta // np.uint64(3600), n - 1).astype(INT64)

    def bracket(slots, q):
        successor = observed[np.minimum(slots + 1, n - 1)]
        return (observed[slots] <= q) & ((slots == n - 1) | (successor > q))

    missed = np.flatnonzero(active & ~bracket(rank, queries))
    here = rank[missed]
    target = queries[missed]
    repaired = np.clip(here + np.where(observed[here] > target, -1, 1), 0, n - 1)
    valid = bracket(repaired, target)
    rank[missed[valid]] = repaired[valid]
    rank[missed[~valid]] = np.searchsorted(observed, target[~valid], side="right") - 1
    rank[~active] = -1
    return _filter(observed, queries, rank, tolerance)


def native_methods(path):
    library = C.CDLL(str(path))
    pointer = C.POINTER(C.c_int64)
    methods = {}
    for name in ("clock_point", "clock_group", "merge_point", "merge_group"):
        function = getattr(library, name)
        function.argtypes = [pointer, C.c_size_t, pointer, C.c_size_t, C.c_uint64, pointer]
        function.restype = None

        def invoke(observed, queries, tolerance, function=function):
            tolerance = checked(observed, queries, tolerance)
            out = np.empty(queries.size, dtype=INT64)
            function(observed.ctypes.data_as(pointer), observed.size, queries.ctypes.data_as(pointer),
                     queries.size, tolerance, out.ctypes.data_as(pointer))
            return out

        methods[name] = invoke

    count = library.clock_routes
    count.argtypes = [pointer, C.c_size_t, pointer, C.c_size_t, C.POINTER(C.c_size_t)]
    count.restype = None

    def routes(observed, queries):
        checked(observed, queries, 0)
        counts = (C.c_size_t * 4)()
        count(observed.ctypes.data_as(pointer), observed.size, queries.ctypes.data_as(pointer), queries.size, counts)
        return tuple(counts)

    return methods, routes
