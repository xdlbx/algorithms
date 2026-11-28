"""Differential checks using actual bin occupancy between key-crossing events."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor_mask_counter
from anchor_mask_counter import count

MAX = 2**64 - 1
WIDTHS = (1, 2, 63, 64, 65, 66, 127, 257, 2**63 - 1, 2**63, MAX - 1, MAX)


def occupancy(keys, w, c):
    events = sorted({0, w} | {x % w + 1 for x in keys})
    answer = 0
    for phase, end in zip(events, events[1:]):
        sizes = {}
        for x in keys:
            bin_id = (x - phase) // w
            sizes[bin_id] = sizes.get(bin_id, 0) + 1
        if max(sizes.values(), default=0) <= c:
            answer += end - phase
    return answer


class TestAnchorMaskCounter(unittest.TestCase):
    def test_differential_counter(self):
        checked = 0

        def check(keys, w, c):
            nonlocal checked
            before = keys[:]
            assert count(keys, w, c) == occupancy(keys, w, c), (keys, w, c)
            assert keys == before
            checked += 1

        for mask in range(256):
            keys = sorted((mask >> (2 * i)) & 3 for i in range(4))
            for w in range(1, 11):
                for c in range(1, 5):
                    check(keys, w, c)
        for w in WIDTHS:
            for i in range(180):
                base = (0, 2**63 - 500, MAX - 2048)[i % 3]
                keys = sorted(
                    base + (j * j * 73 + i * j * 31 + i) % 1500 for j in range(i % 13)
                )
                check(keys, w, 1 + i % 5)
            for gap in (0, 1, 63, 64, 65):
                for c in (1, 2):
                    check([MAX - gap, MAX], w, c)
                    check([81, 150, 150 + gap, 345, 540], w, c)
                    check([0, 0, gap, 2**63, MAX], w, c)
        for w, c in ((0, 1), (1, 0)):
            try:
                count([], w, c)
            except ValueError:
                continue
            raise AssertionError((w, c))
        print(f"{checked} occupancy comparisons passed")

    def test_discovery_reads(self):
        class Traced(list):
            def __init__(self, values):
                super().__init__(values)
                self.reads = []

            def __getitem__(self, index):
                self.reads.append(index)
                return super().__getitem__(index)

        # The third pair contradicts the first ordinary interval; no tail access.
        early = Traced([0, 80, 4293, 4373, 10000, 20000])
        assert count(early, 4093, 1) == 0
        assert max(early.reads) == 3
        # No restrictions and no short pair require exactly one pass.
        wide = Traced([0, 5000, 10000, 15000, 20000])
        assert count(wide, 4093, 1) == 4093
        assert len(wide.reads) == 2 * (len(wide) - 1)

    def test_compatibility_popcount_and_high_width(self):
        keys = [2**64 - 15, 2**64 - 10]
        with patch.object(
            anchor_mask_counter,
            "_count_set_bits",
            anchor_mask_counter._count_set_bits_compat,
        ):
            self.assertEqual(count(keys, 65, 1), occupancy(keys, 65, 1))
        with self.assertRaises(ValueError):
            count([], 2**64, 1)


if __name__ == "__main__":
    unittest.main()
