"""Count the integer grid origins that respect a capacity on presorted event ticks."""

from itertools import islice

# A Python integer is an efficient set of phase residues for a small grid.
# Large widths use sparse half-open intervals, independent of the magnitude of w.
_BITMAP_WIDTH = 4096


def _excursions(keys, width, capacity):
    """Yield (absolute peak timestamp, largest deficit) for each busy period."""
    n = len(keys)
    for start in range(min(capacity, n - capacity)):
        origin = deadline = keys[start]
        depth = 0
        # A lane contains every capacity-th event. Once its shifted position
        # sets a new record, its previous drawdowns are captured by one interval.
        lane = islice(keys, 1, None) if capacity == 1 else (
            keys[i] for i in range(start + capacity, n, capacity)
        )
        for timestamp in lane:
            deadline += width
            if timestamp >= deadline:
                if depth:
                    yield origin, depth
                    depth = 0
                origin = deadline = timestamp
            else:
                lag = deadline - timestamp
                if lag >= width:
                    yield origin, width
                    return
                if lag > depth:
                    depth = lag
        if depth:
            yield origin, depth


def _sparse_count(arcs, width):
    spans = []
    for origin, depth in arcs:
        if depth == width:
            return 0
        stop = origin % width + 1
        start = stop - depth
        if start < 0:
            spans.append((width + start, width))
            start = 0
        spans.append((start, stop))
    spans.sort()
    uncovered = width
    covered_to = 0
    for start, stop in spans:
        if stop > covered_to:
            uncovered -= stop - max(start, covered_to)
            covered_to = stop
    return uncovered


def count(keys, w, c):
    """Count p in [0, w) such that each floor((key-p)/w) bin has at most c events.

    Supply presorted, nondecreasing unsigned 64-bit integer ticks. Equal ticks
    represent distinct events. The function reads the input without modifying it.
    """
    if not 1 <= w < 1 << 64 or c < 1:
        raise ValueError("w must be a positive uint64 and c must be positive")
    if len(keys) <= c:
        return w
    arcs = _excursions(keys, w, c)
    if w > _BITMAP_WIDTH:
        return _sparse_count(arcs, w)
    all_phases = (1 << w) - 1
    forbidden = 0
    for origin, depth in arcs:
        if depth == w:
            return 0
        stop = origin % w + 1
        start = stop - depth
        if start >= 0:
            forbidden |= ((1 << depth) - 1) << start
        else:
            forbidden |= ((1 << stop) - 1) | (all_phases ^ ((1 << (w + start)) - 1))
        if forbidden == all_phases:
            return 0
    return w - forbidden.bit_count()
