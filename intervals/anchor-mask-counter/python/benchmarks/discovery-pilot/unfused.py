"""Count admissible grid phases on sorted unsigned 64-bit coordinates."""


def _count_set_bits_compat(word):
    return bin(word).count("1")


_count_set_bits = getattr(int, "bit_count", _count_set_bits_compat)


def count(keys, w, c):
    """Return the exact count. Keys are sorted, 0 < w < 2**64, and c is positive."""
    if not 1 <= w < 1 << 64 or c < 1:
        raise ValueError("w must be positive uint64 and c must be positive")
    windows = len(keys) - c
    if windows <= 0:
        return w

    anchor, d = 0, w
    if w > 64:
        for i in range(windows):
            x = keys[i]
            gap = keys[i + c] - x
            if gap == 0:
                return 0
            if gap <= 64:
                anchor, d = (x + 1) % w, gap
                break
        else:
            return _sorted_exclusions(keys, w, c, windows)

    mask = (1 << d) - 1
    for i in range(windows):
        x, y = keys[i], keys[i + c]
        gap = y - x
        if gap >= w:
            continue
        if gap == 0:
            return 0
        start, end = (x + 1 - anchor) % w, (y - anchor) % w
        below_start = (1 << min(start, d)) - 1
        through_end = (1 << min(end + 1, d)) - 1
        if start <= end:
            mask &= through_end & ~below_start
        else:
            mask &= through_end | ~below_start
        if not mask:
            return 0
    return _count_set_bits(mask)


def _sorted_exclusions(keys, w, c, windows):
    left, right = 0, w - 1
    saw_wrap = False
    for i in range(windows):
        x, y = keys[i], keys[i + c]
        gap = y - x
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
        return right - left + 1

    exclusions = []
    for i in range(windows):
        x, y = keys[i], keys[i + c]
        if y - x >= w:
            continue
        start, end = (x % w + 1) % w, y % w
        if start > end:
            begin, stop = max(left, end + 1), min(right, start - 1)
            if begin <= stop:
                exclusions.append((begin, stop))
    exclusions.sort()
    valid = right - left + 1
    cursor = left
    for begin, stop in exclusions:
        begin = max(begin, cursor)
        if begin <= stop:
            valid -= stop - begin + 1
            cursor = stop + 1
    return valid
