"""Exact comparison algorithms, using half-open forbidden intervals."""


def _forbidden(keys, w, c):
    for i in range(len(keys)-c):
        x, y = keys[i], keys[i+c]
        gap = y-x
        if gap >= w:
            continue
        if gap == 0:
            yield 0, w
            return
        # Forbidden integer phases are the circular complement of (x,y].
        a, b = y % w + 1, x % w + 1
        if a < b:
            yield a, b
        else:
            if a < w:
                yield a, w
            yield 0, b


def event_sweep(keys, w, c):
    events = []
    for a, b in _forbidden(keys, w, c):
        events.append((a, 1))
        events.append((b, -1))
    events.sort()
    last = depth = valid = 0
    for pos, change in events:
        if depth == 0:
            valid += pos-last
        last = pos
        depth += change
    return valid + (w-last if depth == 0 else 0)


def dense_difference(keys, w, c):
    diff = [0] * (w+1)
    for a, b in _forbidden(keys, w, c):
        diff[a] += 1
        diff[b] -= 1
    valid = depth = 0
    for i in range(w):
        depth += diff[i]
        valid += depth == 0
    return valid


def bitset(keys, w, c):
    valid = (1 << w) - 1
    for a, b in _forbidden(keys, w, c):
        valid &= ~(((1 << (b-a)) - 1) << a)
        if not valid:
            break
    return valid.bit_count()


def direct(keys, w, c):
    valid = 0
    for phase in range(w):
        previous = None
        multiplicity = 0
        for x in keys:
            bucket = (x-phase) // w
            multiplicity = multiplicity+1 if bucket == previous else 1
            if multiplicity > c:
                break
            previous = bucket
        else:
            valid += 1
    return valid
