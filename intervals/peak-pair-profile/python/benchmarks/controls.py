"""Independent exact alternatives for the peak-load distribution study."""
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from peak_pair_profile import profile, _envelope, _pair_ranges
from folded_scan import folded_scan


def event_sweep(ticks, w):
    if not ticks:
        return [(0, w)]
    counts = Counter()
    moves = []
    for x in ticks:
        b, r = divmod(x, w)
        counts[b] += 1
        if r + 1 < w:
            moves.append((r + 1, b))
    moves.sort()
    freq = Counter(counts.values())
    peak = max(freq)
    previous = 0
    area = Counter()
    for phase, b in moves:
        if phase != previous:
            while not freq[peak]:
                peak -= 1
            area[peak] += phase - previous
            previous = phase
        a = counts[b]
        z = counts[b-1]
        counts[b] = a-1
        counts[b-1] = z+1
        freq[a] -= 1
        freq[a-1] += 1
        freq[z] -= 1
        freq[z+1] += 1
        peak = max(peak, z+1)
    while not freq[peak]:
        peak -= 1
    area[peak] += w - previous
    return sorted(area.items())


def aligned_pairs(ticks, w, prune=True):
    if not ticks:
        return [(0, w)]
    starts = set()
    i = maximum = 0
    n = len(ticks)
    while i < n:
        b = ticks[i] // w
        end = bisect_left(ticks, (b+1)*w, i+1)
        maximum = max(maximum, end-i)
        starts.add(b)
        starts.add(b-1)
        i = end
    floor = (maximum+1)//2 if prune else 0
    return _envelope(ticks, w, floor, _pair_ranges(ticks, w, starts, floor))


def numpy_profile(ticks, w):
    """Vectorized unrestricted sliding scan and superlevel interval union."""
    import numpy as np
    if len(ticks) == 0:
        return [(0, w)]
    if int(ticks[-1]) + w + 2 >= 1 << 63:
        return folded_scan([int(x) - int(ticks[0]) for x in ticks], w)
    x = np.asarray(ticks, dtype=np.int64)
    edges = np.union1d(x-w+1, x+1)
    t = edges[:-1]
    duration = np.diff(edges)
    load = np.searchsorted(x, t+w) - np.searchsorted(x, t)
    maximum = int(load.max())
    floor = (maximum+1)//2
    if np.any(duration >= w):
        floor = max(floor, int(load[duration >= w].max()))
    keep = load > floor
    if not np.any(keep):
        return [(floor, w)]
    values = load[keep]
    starts = t[keep] % w
    ends = starts + duration[keep]
    wrap = ends > w
    heights = np.concatenate((values, values[wrap]))
    left = np.concatenate((starts, np.zeros(wrap.sum(), dtype=np.int64)))
    right = np.concatenate((np.minimum(ends, w), ends[wrap]-w))
    order = np.argsort(left, kind="stable")
    left, right, heights = left[order], right[order], heights[order]
    area = {}
    previous = 0
    for level in np.unique(heights)[::-1]:
        eligible = heights >= level
        a = left[eligible]
        b = right[eligible]
        reach = np.maximum.accumulate(b)
        prior = np.empty_like(reach)
        prior[0] = 0
        prior[1:] = reach[:-1]
        covered = int(np.maximum(b - np.maximum(a, prior), 0).sum())
        if covered > previous:
            area[int(level)] = covered - previous
            previous = covered
            if covered == w:
                break
    if previous < w:
        area[floor] = w-previous
    return sorted(area.items())


def numpy_bins(ticks, w):
    """Search aligned boundaries in vectorized phase batches; supplied ≤4096."""
    import numpy as np
    if len(ticks) == 0:
        return [(0, w)]
    if w > 4096 or int(ticks[-1]) + 2*w >= 1 << 63:
        return numpy_profile(ticks, w)
    x = np.asarray(ticks, dtype=np.int64)
    occupied = np.unique(x//w)
    origins = np.union1d(occupied-1, occupied)*w
    high = np.zeros(w, dtype=np.int64)
    phases = np.arange(w)
    for j in range(0, len(origins), max(1, 500000//w)):
        starts = origins[j:j+max(1, 500000//w), None]+phases
        high = np.maximum(high, (np.searchsorted(x, starts+w)-np.searchsorted(x, starts)).max(axis=0))
    levels, counts = np.unique(high, return_counts=True)
    return list(zip(levels.tolist(), counts.tolist()))


def methods(w, have_numpy=True):
    panel = {"rank-pair":profile, "event-sweep":event_sweep, "bin-pair":aligned_pairs,
             "all-pairs":lambda x, w: aligned_pairs(x, w, False), "folded-scan":folded_scan}
    if have_numpy:
        panel["numpy-superlevel"] = numpy_profile
        if w <= 4096:
            panel["numpy-grid"] = numpy_bins
    return panel
