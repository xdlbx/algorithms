"""Matched fused discovery with a bounded projected difference array."""

from anchor_mask_counter import _finish_exclusions


def dispatch(keys, w, c, solver):
    if not 1 <= w < 1 << 64 or c < 1:
        raise ValueError("w must be positive uint64 and c must be positive")
    windows = len(keys) - c
    if windows <= 0:
        return w

    if w <= 64:
        return solver(keys, w, c, 0, w)
    left, right = 0, w - 1
    saw_wrap = False
    for i in range(windows):
        x, y = keys[i], keys[i + c]
        gap = y - x
        if gap >= w:
            continue
        if gap == 0:
            return 0
        start = (x + 1) % w
        if gap <= 64:
            return solver(keys, w, c, start, gap)
        end = y % w
        if start <= end:
            left, right = max(left, start), min(right, end)
            if left > right:
                return 0
        else:
            saw_wrap = True
    if not saw_wrap:
        return right - left + 1
    return _finish_exclusions(keys, w, c, windows, left, right)


def count(keys, w, c):
    return dispatch(keys, w, c, _region)


def _region(keys, w, c, anchor, length):
    n = len(keys) - c
    left, right = 0, length - 1
    delta = None
    for i in range(n):
        x, y = keys[i], keys[i + c]
        gap = y - x
        if gap >= w:
            continue
        if gap == 0:
            return 0
        a, b = (x + 1 - anchor) % w, (y - anchor) % w
        if a <= b:
            left, right = max(left, a), min(right, b)
            if left > right:
                return 0
        elif b < right and left < a:
            # A wrapping allowed arc removes the open interval (b, a).
            if b < left:
                if a > right:
                    return 0
                left = a
            elif a > right:
                right = b
            elif b + 1 < a:
                if delta is None:
                    delta = [0] * (length + 1)
                delta[b + 1] += 1
                delta[a] -= 1
    if delta is None:
        return right - left + 1
    live = cover = 0
    for j in range(right + 1):
        cover += delta[j]
        if j >= left and cover == 0:
            live += 1
    return live
