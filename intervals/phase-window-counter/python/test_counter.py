import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from itertools import combinations_with_replacement
from random import Random

from baselines import bitset, dense_difference, direct, event_sweep
from counter import count


class TestPhaseWindowCounter(unittest.TestCase):
    def test_differential_counter(self):
        methods = (count, event_sweep, dense_difference, bitset)
        checked = 0

        def check(data, w, c):
            nonlocal checked
            expected = direct(data, w, c)
            actual = [fn(data, w, c) for fn in methods]
            assert actual == [expected] * len(methods), (data, w, c, actual, expected)
            checked += 1

        for n in range(7):
            for keys in combinations_with_replacement(range(6), n):
                for w in range(1, 9):
                    for c in range(1, 4):
                        check(keys, w, c)
        rng = Random(914)
        top = (1 << 64) - 1
        for _ in range(350):
            w = rng.randrange(1, 128)
            n = rng.randrange(0, 100)
            c = rng.randrange(1, 9)
            keys = sorted(rng.randrange(1, 300) for _ in range(n))
            check(keys, w, c)
            check([top - 300 + x for x in keys], w, c)
        extremes = [
            ([], top, 1, top),
            ([0, top], top, 1, top),
            ([0, 1], top, 1, 1),
            ([top - 1, top], top, 1, 1),
            ([0, top - 1], top, 1, top - 1),
            ([top, top], top, 1, 0),
            ([0, top, top], top, 2, top),
        ]
        for keys, w, c, expected in extremes:
            assert count(keys, w, c) == event_sweep(keys, w, c) == expected
        for invalid in ((0, 1), (top + 1, 1), (1, 0)):
            try:
                count([], *invalid)
            except ValueError:
                continue
            raise AssertionError("invalid parameter accepted")
        print(
            f"{checked} direct-binning cases, {len(extremes)} uint64-width extremes, 3 invalid parameters"
        )

    def test_input_remains_available_after_count(self):
        keys = [0, 8, 12, 13, 26, 2**64 - 1]
        before = keys.copy()
        self.assertEqual(count(keys, 11, 2), direct(keys, 11, 2))
        self.assertEqual(keys, before)


if __name__ == "__main__":
    unittest.main()
