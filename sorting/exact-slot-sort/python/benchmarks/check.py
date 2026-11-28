"""Reference-output and route tests with no external test framework."""
from collections import Counter
from itertools import product
import random
from support import SLUGS, load


def route_oracle(slug, data):
    n = len(data)
    if n < 2:
        return "trivial"
    lo, hi = min(data), max(data)
    width = 1
    if slug == "spacing-pair-sort":
        while 2 * width <= (hi - lo) // n + 1:
            width *= 2
    else:
        while width <= (hi - lo) // n:
            width *= 2
    if slug == "mean-width-pair-sort":
        exact_width = (hi - lo) // n + 1
        counts = Counter((x - lo) // exact_width for x in data)
    else:
        counts = Counter(x // width for x in data)
    if slug in ("dyadic-pair-buckets", "spacing-pair-sort", "mean-width-pair-sort"):
        return {1: "placed", 2: "pairs"}.get(max(counts.values()), "collision_fallback")
    if hi // width - lo // width != n - 1:
        return "range_fallback"
    excess = n - len(counts)
    if excess == 0:
        return "placed"
    if excess == 1 and slug == "dyadic-one-spill":
        return "repaired"
    return "collision_fallback"


def check_one(slug):
    sort = load(slug)
    count = 0
    observed = set()
    def check(source):
        nonlocal count
        data = list(source)
        alias = data
        result = sort(data)
        expected = route_oracle(slug, source)
        assert alias is data and data == sorted(source) and result == expected, (slug, source, result, expected)
        observed.add(result)
        count += 1
        return result

    for n in range(7):
        for data in product((0, 1, 3, 5, 8), repeat=n):
            check(data)
    high = (1 << 64) - 1
    for data in ([high], [high, 0], [high, high], [0, high, 1 << 63, high-1],
                 [8, 8, 0, 24], [0, 16, 16, 24], [0, 0, 16, 24], [0, 8, 24, 24],
                 [0, 8, 8, 8, 32], [0, 8, 9, 10, 24, 40, 41, 56]):
        check(data)
    rng = random.Random(612)
    for _ in range(300):
        n = rng.randrange(2, 120)
        check([rng.getrandbits(64) for _ in range(n)])
        check([high-rng.randrange(3*n) for _ in range(n)])
    for spacing in (1, 3, 5, 7, 8, 17, 33, 251, 65537):
        for n in (3, 19, 511):
            offset = (1 << 60) + rng.randrange(spacing)
            data = [offset + i*spacing + rng.randrange(spacing) for i in range(n)]
            rng.shuffle(data)
            route = check(data)
            if slug in ("spacing-pair-sort", "mean-width-pair-sort"):
                assert route in ("placed", "pairs")
    wanted = {"trivial","placed","collision_fallback"}
    if slug in ("dyadic-pair-buckets","spacing-pair-sort","mean-width-pair-sort"):
        wanted.add("pairs")
    else:
        wanted.add("range_fallback")
    if slug == "dyadic-one-spill":
        wanted.add("repaired")
    assert observed == wanted, (slug, observed)
    print(f"{slug}: {count} Python inputs, all routes passed")


if __name__ == "__main__":
    for slug in SLUGS:
        check_one(slug)
