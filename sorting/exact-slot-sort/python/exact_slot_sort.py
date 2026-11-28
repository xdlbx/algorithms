"""Exact Slot Sort for a list of unsigned 64-bit integer keys."""


def sort_in_place(keys: list[int]) -> str:
    """Sort the supplied list, preserving its identity, and return the selected route."""
    n = len(keys)
    if n < 2:
        return "trivial"
    lo, hi = min(keys), max(keys)
    shift = ((hi - lo) // n).bit_length()
    first_bin = lo >> shift
    if (hi >> shift) - first_bin != n - 1:
        keys.sort()
        return "range_fallback"

    slots = [None] * n
    for key in keys:
        slot = (key >> shift) - first_bin
        if slots[slot] is not None:
            keys.sort()
            return "collision_fallback"
        slots[slot] = key
    keys[:] = slots
    return "placed"
