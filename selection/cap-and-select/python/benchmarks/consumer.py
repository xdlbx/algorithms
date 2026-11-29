"""Exercise the installed wheel in an isolated Python interpreter."""

from importlib.metadata import version
from pathlib import Path
import platform
import sys
import unittest

import numpy as np

import _cap_and_select_native
import cap_and_select


class InstalledWheel(unittest.TestCase):
    def test_installed_location(self):
        self.assertEqual(version("cap-and-select"), "0.1.0rc1")
        for module in (cap_and_select, _cap_and_select_native):
            self.assertTrue(Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()))

    def test_documented_example(self):
        counts = np.array([20, 4, 1, 2, 1], dtype=np.uint32)
        counts.setflags(write=False)
        expected = [2, 4, 4, 4]
        for select in (cap_and_select.select_native, cap_and_select.select_counts):
            self.assertEqual(select(counts, (2, 3, 3, 3)).tolist(), expected)

    def test_tails_and_order(self):
        rng = np.random.default_rng(2718)
        fixtures = [
            np.array([2**32 - 1, 256, 255, 255, 254, 0], dtype=np.uint32),
            np.array([2**32 - 1], dtype=np.uint32),
            np.full(512, 257, dtype=np.uint32),
        ]
        for n in (3, 4, 5, 32767, 32768, 32769, 1_000_000):
            fixtures.extend(rng.integers(0, bound, size=n, dtype=np.uint32)
                            for bound in (2, 257, 2**32))
        for values in fixtures:
            values.setflags(write=False)
            n = values.size
            ranks = (n - 1, 0, n // 2, 0)
            expected = np.sort(values)[list(ranks)]
            np.testing.assert_array_equal(cap_and_select.select_native(values, ranks), expected)

    def test_contract_rejections(self):
        ranks = (0, 0, 0, 0)
        values = np.array([42, 10, 60, 1], dtype=np.uint32)
        unaligned = np.ndarray(4, dtype=np.uint32, buffer=bytearray(17), offset=1)
        cases = [
            (np.empty(0, dtype=np.uint32), ranks),
            (values.astype(np.int64), ranks),
            (values[::2], ranks),
            (values.reshape(2, 2), ranks),
            (unaligned, ranks),
            (values, (0, 0, 0, len(values))),
            (values, (-1, 0, 0, 0)),
            (values, (0, 0, 0)),
        ]
        for data, order in cases:
            with self.subTest(shape=data.shape, ranks=order):
                with self.assertRaises(ValueError):
                    cap_and_select.select_native(data, order)


if __name__ == "__main__":
    print(f"Platform={platform.system()} {platform.machine()} Python={platform.python_version()} NumPy={np.__version__}")
    unittest.main()
