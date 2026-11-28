import random
import unittest
from collections import Counter
from itertools import combinations_with_replacement

from rank_raster_profile import profile


def physical(ticks, width):
    # A phase only changes when it passes an actual event residue.
    cuts = sorted({0, width, *(x % width + 1 for x in ticks)})
    hist = Counter()
    for phase, end in zip(cuts, cuts[1:]):
        peak = max(Counter((x - phase) // width for x in ticks).values(), default=0)
        hist[peak] += end - phase
    return sorted(hist.items())


class RankRasterTest(unittest.TestCase):
    def test_exhaustive(self):
        for n in range(8):
            for xs in combinations_with_replacement(range(8), n):
                for w in (1, 2, 3, 4, 5, 8, 9):
                    self.assertEqual(profile(xs, w), physical(xs, w), (xs, w))

    def test_signed_boundaries_and_sparse_widths(self):
        rng = random.Random(462991)
        for i in range(1200):
            w = rng.choice([1, 7, 64, 4095, 4096, 4097, 10**7, 2**63+1, 2**64-1])
            base = rng.choice([0, 2**63, 2**64-100_000])
            keys = sorted(base + rng.randrange(1 + i % 83) * rng.choice([1, 3, 131]) for _ in range(i % 65))
            self.assertEqual(profile(keys, w), physical(keys, w))

    def test_translation_multiplicity_and_large_inputs(self):
        xs = [1, 1, 2, 5, 7, 8, 8, 16, 22, 100]
        for w in (1, 9, 19, 4097, 2**64-1):
            self.assertEqual(profile(xs, w), profile([x + 937 for x in xs], w))
            self.assertEqual([(3*h, k) for h, k in profile(xs, w)], profile(sorted(xs*3), w))
        n = 1_000_000
        self.assertEqual(profile(range(n), 512), [(512, 512)])
        self.assertEqual(profile([17] * n, 2**64-1), [(n, 2**64-1)])

    def test_invalid_width(self):
        for width in (0, -1, 2**64, 1.5):
            with self.assertRaises(ValueError):
                profile([], width)

    def test_native_adapter(self):
        from array import array
        import os
        from rank_raster_profile import NativeProfile
        path = os.environ.get("RR_NATIVE")
        if not path:
            self.skipTest("set RR_NATIVE to the built companion library")
        binding = NativeProfile(path)
        for xs in ([], [0, 0, 1, 3], [5, 5], [0, 123456789]):
            for w in (3, 2**64-1):
                self.assertEqual(binding.profile(xs, w), physical(xs, w))
                self.assertEqual(binding.profile(array("Q", xs), w), physical(xs, w))
        with self.assertRaises(ValueError):
            binding.profile([0, 1], 0)

        # This machine has eight-byte Q elements. Simulate a platform with
        # wider unsigned long long values and verify rejection before the FFI.
        class WiderNativeWord(array):
            @property
            def itemsize(self):
                return 16

        with self.assertRaisesRegex(RuntimeError, "eight bytes"):
            binding.profile(WiderNativeWord("Q", [1, 2]), 7)
        # Exercise the documented ABI fallback and error translations in isolation.
        self.assertEqual(binding._call(lambda *args: 1, (), [0, 1, 2], 2), physical([0, 1, 2], 2))
        for status, error in ((2, ValueError), (3, MemoryError)):
            with self.assertRaises(error):
                binding._call(lambda *args: status, (), [0, 1, 2], 2)


if __name__ == "__main__":
    unittest.main()
