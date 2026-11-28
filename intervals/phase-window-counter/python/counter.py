"""Count valid phases of an integer grid on presorted unsigned 64-bit keys."""


def count(keys, w, c):
    """Count p in [0,w) for which every floor((x-p)/w) bin has at most c keys."""
    if not 1 <= w < 1 << 64 or c < 1:
        raise ValueError("w must be positive uint64 and c must be positive")
    windows = len(keys) - c
    if windows <= 0:
        return w
    left, right = 0, w - 1
    saw_wrap = False
    for i in range(windows):
        x, y = keys[i], keys[i+c]
        gap = y-x
        if gap >= w:
            continue
        if gap == 0:
            return 0
        start, end = (x % w + 1) % w, y % w
        if start <= end:
            left = max(left, start)
            right = min(right, end)
            if left > right:
                return 0
        else:
            saw_wrap = True
    if not saw_wrap:
        return right-left+1

    exclusions = []
    for i in range(windows):
        x, y = keys[i], keys[i+c]
        if y-x >= w:
            continue
        start, end = (x % w + 1) % w, y % w
        if start > end:
            begin, stop = max(left, end+1), min(right, start-1)
            if begin <= stop:
                exclusions.append((begin, stop))
    exclusions.sort()
    valid = right-left+1
    cursor = left
    for begin, stop in exclusions:
        begin = max(begin, cursor)
        if begin <= stop:
            valid -= stop-begin+1
            cursor = stop+1
    return valid
