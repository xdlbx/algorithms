"""Any-Spacing Pair Sort for a list of unsigned 64-bit integer keys."""


def sort_in_place(keys: list[int]) -> str:
    """Sort the supplied list, preserving its identity, and return the selected route."""
    n = len(keys)
    if n < 2:
        return "trivial"
    lo, hi = min(keys), max(keys)
    shift = (((hi - lo) // n) + 1).bit_length() - 1
    first_bin = lo >> shift
    bins = (hi >> shift) - first_bin + 1
    first = [None] * bins
    second = [None] * bins
    has_pair = False
    for key in keys:
        slot = (key >> shift) - first_bin
        if first[slot] is None:
            first[slot] = key
        elif second[slot] is None:
            second[slot] = key
            has_pair = True
        else:
            keys.sort()
            return "collision_fallback"

    out = 0
    for a, b in zip(first, second):
        if a is None:
            continue
        if b is not None:
            if b < a:
                a, b = b, a
            keys[out] = a
            out += 1
            a = b
        keys[out] = a
        out += 1
    return "pairs" if has_pair else "placed"
