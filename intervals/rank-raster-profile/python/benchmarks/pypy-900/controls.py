"""Fresh-call competitors for the sorted-list, unsigned-64-bit phase profile.

Let n be the number of events, S the inclusive integer coordinate span and w
the bin width. The new frequency and cursor scans use no rank scatter. Rotating
the grid to start at the first event permutes phases and preserves the output
histogram. All per-input state is created anew inside each call.
"""

from bisect import bisect_left
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Import the exact archived registry by path, avoiding our own module name.
_FROZEN_PATH = Path(__file__).resolve().parent.parent / "bindings/controls.py"
_SPEC = spec_from_file_location("rank_raster_frozen_binding_controls", _FROZEN_PATH)
_FROZEN = module_from_spec(_SPEC)
_SPEC.loader.exec_module(_FROZEN)
_U64_MAX = (1 << 64) - 1


def _shortcut(xs, w):
    """Exact short-span solution; preserve the published sparse resource limit."""
    if not isinstance(w, int) or not 1 <= w <= _U64_MAX:
        raise ValueError("width must be a positive uint64")
    n = len(xs)
    if n < 2 or xs[-1] == xs[0]:
        return [(n, w)]
    span = xs[-1] - xs[0]
    if span < w:
        # Exactly one grid boundary can split the data. A gap of g after
        # i keys contributes g phases with peak max(i, n-i).
        bins = Counter({n: w - span})
        previous = xs[0]
        for i in range(1, n):
            x = xs[i]
            if x != previous:
                bins[max(i, n - i)] += x - previous
                previous = x
        return sorted(bins.items())
    if w > 65536 or span >= 4 << 20 or span > 16 * n:
        return _FROZEN.rank_public._sparse(xs, w)
    return None


def rolling_frequency(xs, w):
    """Rolling width-w occupancy from entering/leaving counts. O(n+S+w)."""
    result = _shortcut(xs, w)
    if result is not None:
        return result
    base = xs[0]
    rows = (xs[-1] - base) // w + 2
    freq = [0] * ((rows + 1) * w)
    for x in xs:
        freq[w + (x - base)] += 1
    peaks = [0] * w
    load = 0
    for start in range(0, rows * w, w):
        for phase in range(w):
            index = start + phase
            load += freq[index + w] - freq[index]
            if load > peaks[phase]:
                peaks[phase] = load
    return sorted(Counter(peaks).items())


def fused_frequency_cdf(xs, w):
    """Count events, then fuse the CDF and row differences. O(n+S+w)."""
    result = _shortcut(xs, w)
    if result is not None:
        return result
    base = xs[0]
    rows = (xs[-1] - base) // w + 2
    freq = [0] * (rows * w)
    for x in xs:
        freq[x - base] += 1
    previous_row = [0] * w
    peaks = [0] * w
    total = 0
    for start in range(0, len(freq), w):
        for phase in range(w):
            total += freq[start + phase]
            load = total - previous_row[phase]
            previous_row[phase] = total
            if load > peaks[phase]:
                peaks[phase] = load
    return sorted(Counter(peaks).items())


def bisect_phase(xs, w):
    """Find each physical boundary directly. O((S+w) log(n+1)), O(w) space."""
    result = _shortcut(xs, w)
    if result is not None:
        return result
    base, last, n = xs[0], xs[-1], len(xs)
    distribution = Counter()
    for phase in range(w):
        previous = peak = 0
        for stop in range(base + phase, last + 1, w):
            index = bisect_left(xs, stop, previous)
            peak = max(peak, index - previous)
            previous = index
        distribution[max(peak, n - previous)] += 1
    return sorted(distribution.items())


def bounded_frequency_pairs(xs, w):
    """Prune pairs by total occupancy; O(n+S+w+B log B) for B aligned bins."""
    result = _shortcut(xs, w)
    if result is not None:
        return result
    base = xs[0]
    bins = (xs[-1] - base) // w + 1
    freq = [0] * ((bins + 2) * w)
    for x in xs:
        freq[w + (x - base)] += 1
    population = [sum(freq[start:start + w]) for start in range(0, len(freq), w)]
    floor = (max(population) + 1) // 2
    peaks = [floor] * w
    pairs = sorted(((population[j] + population[j + 1], j) for j in range(bins + 1)), reverse=True)
    for bound, j in pairs:
        if bound <= floor:
            break
        start = j * w
        load = population[j]
        for phase in range(w):
            if load > peaks[phase]:
                peaks[phase] = load
            load += freq[start + w + phase] - freq[start + phase]
        floor = min(peaks)
    return sorted(Counter(peaks).items())


def bounded_cursor_pairs(xs, w):
    """Bound 16 phase segments per adjacent pair, then walk the surviving events.

    For [p,q), right(q) - left(p) bounds every phase's occupancy. An entire
    pair or segment can be skipped when this upper bound cannot beat the
    attained floor. O(n+S+w+B log(B+1)+B log(n+1)) worst-case work for B
    aligned bins, O(B+w) auxiliary words. No dense clock table is needed.
    """
    result = _shortcut(xs, w)
    if result is not None:
        return result
    base = xs[0]
    bins = (xs[-1] - base) // w + 1
    cuts = [bisect_left(xs, base + b * w) for b in range(-1, bins + 2)]
    max_aligned = max(right - left for left, right in zip(cuts, cuts[1:]))
    floor = (max_aligned + 1) // 2
    peaks = [floor] * w
    pairs = sorted(((cuts[j + 2] - cuts[j], j) for j in range(bins + 1)), reverse=True)
    group = (w + 15) // 16
    for bound, j in pairs:
        if bound <= floor:
            break
        origin = base + (j - 1) * w
        left, right, limit = cuts[j:j + 3]
        mid = right
        for start in range(0, w, group):
            end = min(start + group, w)
            end_left = bisect_left(xs, origin + end, left, mid)
            end_right = bisect_left(xs, origin + w + end, right, limit)
            if end_right - left > floor:
                for phase in range(start, end):
                    lower = origin + phase
                    while left < end_left and xs[left] < lower:
                        left += 1
                    while right < end_right and xs[right] < lower + w:
                        right += 1
                    load = right - left
                    if load > peaks[phase]:
                        peaks[phase] = load
            left, right = end_left, end_right
        floor = min(peaks)
    return sorted(Counter(peaks).items())


def panel(library, include_numpy):
    """Return {name: (sorted list[int], width) -> list[(peak, phases)]}.

    Pass the benchmark ABI library to include its nine preexisting methods, or
    None for interpreted-only testing. include_numpy adds all five original
    NumPy list-conversion variants when NumPy is installed. pure-rank is the
    published candidate. native-rank and numpy-ends also write ranks; the
    other historical and all five new controls use different constructions.
    """
    if include_numpy:
        try:
            import numpy  # noqa: F401
        except ImportError:
            include_numpy = False
    methods = _FROZEN.methods(library, include_numpy, library is not None)
    methods.update({
        "rolling-frequency": rolling_frequency,
        "fused-frequency-cdf": fused_frequency_cdf,
        "bisect-phase": bisect_phase,
        "bounded-frequency-pairs": bounded_frequency_pairs,
        "bounded-cursor-pairs": bounded_cursor_pairs,
    })
    return methods
