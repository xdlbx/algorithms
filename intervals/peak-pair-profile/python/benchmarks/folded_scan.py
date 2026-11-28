"""Exact baseline: fold chronological sliding-count plateaus and take their upper envelope."""
from bisect import bisect_right
from collections import defaultdict

def folded_scan(ticks, width):
    if not 1 <= width < 1 << 64: raise ValueError("width must be a positive uint64")
    n = len(ticks)
    if n < 2: return [(n, width)]
    left = upper = same = run = 0
    prev = -1
    for right, t in enumerate(ticks):
        while t - ticks[left] >= width: left += 1
        upper = max(upper, right + 1 - left)
        run = run + 1 if t == prev else 1
        same = max(same, run)
        prev = t
    span = ticks[-1] - ticks[0]
    bins = 1 + (span + width - 1) // width
    floor = max(same, (upper + 1) // 2, (n + bins - 1) // bins)
    if floor == upper: return [(floor, width)]

    by_height = defaultdict(list)
    enter = leave = count = 0
    previous = ticks[0] - width + 1
    # As start t advances, x enters window [t,t+w) at x-w+1 and leaves at x+1.
    while leave < n:
        out = ticks[leave] + 1
        inc = ticks[enter] - width + 1 if enter < n else out
        t = min(out, inc)
        if t > previous and count > floor:
            length = t - previous
            if length >= width:
                floor = count
                if floor == upper: return [(floor, width)]
            else:
                start = previous % width
                end = start + length
                spans = by_height[count]
                if end <= width: spans.append((start, end))
                else: spans.extend(((start, width), (0, end - width)))
        if enter < n and inc == t:
            x = ticks[enter]; first = enter; enter += 1
            while enter < n and ticks[enter] == x: enter += 1
            count += enter - first
        if out == t:
            x = ticks[leave]; first = leave; leave += 1
            while leave < n and ticks[leave] == x: leave += 1
            count -= leave - first
        previous = t
    heights = sorted((h for h in by_height if h > floor), reverse=True)
    if not heights: return [(floor, width)]
    if width <= min(65536, 8 * n):
        boundaries = None
        parent = list(range(width + 1))
    else:
        edges = {0, width}
        for h in heights:
            for a, b in by_height[h]: edges.add(a); edges.add(b)
        boundaries = sorted(edges)
        position = {v:i for i,v in enumerate(boundaries)}
        parent = list(range(len(boundaries)))

    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    result = []
    remaining = width
    for h in heights:
        assigned = 0
        for a, b in by_height[h]:
            if boundaries is None:
                i, end = find(a), b
            else:
                i, end = find(position[a]), position[b]
            while i < end:
                assigned += 1 if boundaries is None else boundaries[i+1] - boundaries[i]
                parent[i] = find(i+1)
                i = parent[i]
        if assigned:
            result.append((h, assigned))
            remaining -= assigned
            if not remaining: break
    if remaining: result.append((floor, remaining))
    result.reverse()
    return result
