"""Exact histogram of peak equal-width bin loads over integer grid origins."""

from bisect import bisect_left, bisect_right
from collections import Counter

_MAX_WIDTH = (1 << 64) - 1


def _load_floor(ticks, width):
    """Every m observations in span d use at most 1+ceil(d/width) bins."""
    n = len(ticks)
    best = 1
    for j in range(min(17, n)):
        x = ticks[j * (n - 1) // max(1, min(17, n) - 1)]
        origin = x - x % width
        aligned = bisect_left(ticks, origin + width) - bisect_left(ticks, origin)
        copies = bisect_right(ticks, x) - bisect_left(ticks, x)
        best = max(best, (aligned + 1) // 2, copies)
    interval = 4
    while interval < n:
        last_start = n - interval
        for j in range(17):
            lo = (j * last_start) // 16
            span = ticks[lo + interval - 1] - ticks[lo]
            bins = 1 + (span + width - 1) // width
            best = max(best, (interval + bins - 1) // bins)
        interval *= 4
    bins = 1 + (ticks[-1] - ticks[0] + width - 1) // width
    return max(best, (n + bins - 1) // bins)


def _pair_ranges(ticks, width, starts, floor):
    # Sorted-rank intervals for the left and right halves at phase zero.
    # b=-1 represents the part of the first aligned bin that moves left.
    bounds = {}
    pairs = []
    for b in starts:
        for j in (b, b + 1, b + 2):
            if j not in bounds:
                bounds[j] = bisect_left(ticks, j * width)
        lo, mid, hi = bounds[b], bounds[b + 1], bounds[b + 2]
        if hi - lo <= floor:
            continue
        origin = b * width
        # To exceed floor, enough right events must have entered, and
        # sufficiently few left events can already have left.
        enter = floor - (mid - lo)
        lower = ticks[mid + enter] - origin - width + 1 if enter >= 0 else 0
        spare = hi - lo - floor - 1
        upper = ticks[lo + spare] - origin if spare < mid - lo else width - 1
        if lower <= upper:
            pairs.append((origin, lo, mid, hi, lower, upper))
    return pairs


def _dense(ticks, width, floor, pairs, start, end):
    peaks = [floor] * (end - start)
    for origin, lo, mid, hi, lower, upper in pairs:
        for p in range(lower, upper + 1):
            a = bisect_left(ticks, origin + p, lo, mid)
            b = bisect_left(ticks, origin + width + p, mid, hi)
            if b - a > peaks[p - start]:
                peaks[p - start] = b - a
    return sorted(Counter(peaks).items())


def _sparse(ticks, width, floor, pairs, start, end):
    # Events carry a replacement height or +/-1 delta for one pair. Group
    # coincident phase changes before charging area at the new peak.
    events = []
    heights = [floor] * len(pairs)
    for i, (origin, lo, mid, hi, lower, upper) in enumerate(pairs):
        a = bisect_left(ticks, origin + lower, lo, mid)
        b = bisect_left(ticks, origin + width + lower, mid, hi)
        if b - a != floor:
            events.append((lower, i, b - a - floor))
        a_end = bisect_left(ticks, origin + upper, a, mid)
        b_end = bisect_left(ticks, origin + width + upper, b, hi)
        events.extend((ticks[j] - origin + 1, i, -1) for j in range(a, a_end))
        events.extend((ticks[j] - origin - width + 1, i, 1) for j in range(b, b_end))
        if upper + 1 < end and b_end - a_end != floor:
            events.append((upper + 1, i, floor - (b_end - a_end)))
    if not events:
        return [(floor, end - start)]
    events.sort()
    frequencies = Counter({floor: len(pairs)})
    areas = Counter()
    peak = floor
    last = start
    for phase, i, delta in events:
        if phase != last:
            while peak > floor and frequencies[peak] == 0:
                peak -= 1
            areas[peak] += phase - last
            last = phase
        old = heights[i]
        new = old + delta
        heights[i] = new
        frequencies[old] -= 1
        frequencies[new] += 1
        if new > peak:
            peak = new
    while peak > floor and frequencies[peak] == 0:
        peak -= 1
    areas[peak] += end - last
    return sorted(areas.items())


def _slab(ticks, width, floor, pairs, start, end):
    if not pairs:
        return [(floor, end - start)]
    if end - start <= 4096:
        phases = sum(hi - lo + 1 for *_, lo, hi in pairs)
        entries = sum(hi - lo for _, lo, _, hi, _, _ in pairs)
        if phases <= 2 * entries:
            return _dense(ticks, width, floor, pairs, start, end)
    return _sparse(ticks, width, floor, pairs, start, end)


def _envelope(ticks, width, floor, pairs):
    if len(pairs) < 3 or width < 8:
        return _slab(ticks, width, floor, pairs, 0, width)
    # In a phase interval [a,b], R(a)-L(b) <= load <= R(b)-L(a).
    # A large lower bound from any one pair certifies that quieter pairs
    # cannot change the envelope anywhere in that interval.
    totals = Counter()
    for part in range(8):
        start = width * part // 8
        end = width * (part + 1) // 8
        candidates = []
        local_floor = floor
        for origin, lo, mid, hi, first, last in pairs:
            first, last = max(first, start), min(last, end - 1)
            if first > last:
                continue
            left_lo = bisect_left(ticks, origin + first, lo, mid)
            right_hi = bisect_left(ticks, origin + width + last, mid, hi)
            ceiling = right_hi - left_lo
            if ceiling <= local_floor:
                continue
            if first == start and last == end - 1:
                left_hi = bisect_left(ticks, origin + last, left_lo, mid)
                right_lo = bisect_left(ticks, origin + width + first, mid, right_hi)
                local_floor = max(local_floor, right_lo - left_hi)
            candidates.append((ceiling, (origin, lo, mid, hi, first, last)))
        remaining = [pair for ceiling, pair in candidates if ceiling > local_floor]
        for peak, phases in _slab(ticks, width, local_floor, remaining, start, end):
            totals[peak] += phases
    return sorted(totals.items())


def profile(ticks, width):
    """Return ascending (peak load, number of integer phases) pairs.

    ticks is a random-access sequence of presorted nonnegative Python integers
    through 2**64-1. Duplicate ticks are distinct events. At phase p, timestamp
    x is in bin floor((x-p)/width). The counts sum to width, including for an
    empty input. No input validation pass or input mutation is performed.
    """
    if not isinstance(width, int) or not 1 <= width <= _MAX_WIDTH:
        raise ValueError("width must be a positive unsigned 64-bit integer")
    n = len(ticks)
    if n == 0 or ticks[0] == ticks[-1]:
        return [(n, width)]
    floor = _load_floor(ticks, width)
    stride = floor + 1
    starts = set()
    for rank in range(floor, n, stride):
        b = ticks[rank] // width
        starts.add(b)
        starts.add(b - 1)
    return _envelope(ticks, width, floor, _pair_ranges(ticks, width, starts, floor))
