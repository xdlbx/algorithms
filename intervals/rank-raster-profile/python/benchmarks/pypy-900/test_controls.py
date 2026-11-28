"""Differential correctness of the fresh-list panel. Run as a script or unittest.

Set RANK_TEST_LIBRARY to the original RR_BENCHMARK native library to include
its entry point and eight controls. An installed NumPy enables its five probes.
This is an untimed test.
"""

from collections import Counter
from itertools import combinations_with_replacement
from pathlib import Path
from random import Random
import importlib.util
import os
import unittest

_SPEC = importlib.util.spec_from_file_location("pypy_900_tested_controls", Path(__file__).with_name("controls.py"))
controls = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(controls)
MAX = (1 << 64) - 1


def oracle(xs, w):
    """Physically assign every event to a bin at each distinct phase interval."""
    cuts = sorted({0, w, *(1 + x % w for x in xs)})
    histogram = Counter()
    for start, stop in zip(cuts, cuts[1:]):
        counts = Counter((x - start) // w for x in xs)
        histogram[max(counts.values(), default=0)] += stop - start
    return sorted(histogram.items())


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.methods = controls.panel(os.environ.get("RANK_TEST_LIBRARY"), True)

    def check(self, xs, width, expected=None):
        expected = oracle(xs, width) if expected is None else expected
        before = xs.copy()
        for name, method in self.methods.items():
            with self.subTest(method=name, width=width, length=len(xs), first=xs[:4]):
                self.assertEqual(method(xs, width), expected)
                self.assertEqual(xs, before)

    def test_exhaustive_and_translated(self):
        for length in range(7):
            for keys in combinations_with_replacement(range(5), length):
                for width in (1, 2, 3, 5, 8):
                    self.check(list(keys), width)
                    self.check([x + MAX - 4 for x in keys], width)

    def test_random_dense_and_sparse(self):
        rng = Random(0xA934F)
        for _ in range(120):
            size = rng.choice([2, 8, 16, 28, 64, 120])
            span = rng.choice([8, 16, 100, 800, 9000])
            base = rng.choice([0, 1 << 63, MAX - span])
            xs = sorted(base + rng.randrange(span + 1) for _ in range(size))
            self.check(xs, rng.choice([1, 2, 7, 16, 17, 31, 32, 63, 64, 65, 300, 900, 65537, MAX]))
        for w in (1, 2, 31, 64, 65, 65535, 65536, 65537, (1 << 63) - 1, MAX):
            self.check([0, 1, 1 << 63, MAX - 1, MAX, MAX], w)
        # Dense and sparse implementation cutoffs at size 16*n, and capped widths.
        for span in (16 * 65 - 1, 16 * 65, 16 * 65 + 1):
            xs = [0] * 32 + [span] * 33
            self.check(xs, 17)
        for width in (65535, 65536, 65537):
            xs = [0] * 2049 + [width - 1] * 2039 + [width] * 10
            self.check(xs, width)

    def test_public_900_geometry_and_crossing_residues(self):
        for w in (3, 17, 64, 900):
            for shift in (0, 1, MAX - 9 * w):
                xs = sorted(shift + j * w + d
                            for j in range(8) for d in (0, 1, w // 2, w - 1)
                            for _ in range((j + d) % 5 + 1))
                self.check(xs, w)

    def test_million_events(self):
        # Two translated phases, each having a bin that contains exactly two clusters.
        xs = [MAX - 3 + j for j in range(4) for _ in range(250_000)]
        self.check(xs, 2, [(500_000, 2)])

    def test_second_query_after_mutation(self):
        xs = [0, 0, 2, 3, 4, 5, 6]
        self.check(xs, 3)
        xs[3:6] = [2, 2, 2]
        self.check(xs, 3)


if __name__ == "__main__":
    unittest.main()
