"""One-Spill Sort for a list of unsigned 64-bit integer keys."""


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
    double = None
    spill = None
    for key in keys:
        slot = (key >> shift) - first_bin
        if slots[slot] is None:
            slots[slot] = key
        elif double is None:
            double, spill = slot, key
        else:
            keys.sort()
            return "collision_fallback"

    if double is None:
        keys[:] = slots
        return "placed"
    # Exactly one double and n arrivals imply exactly one empty slot.
    hole = slots.index(None)
    slots.pop(hole)
    if hole < double:
        double -= 1
    first = slots[double]
    if spill < first:
        slots[double], spill = spill, first
    slots.insert(double + 1, spill)
    keys[:] = slots
    return "repaired"
