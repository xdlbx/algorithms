"""Run directly with unittest or pytest. All check the complete Python call."""
import array
import itertools
import random
import unittest

import pyarrow as pa

from dictionary_count import (count_accepted, count_arrow, count_arrow_codes,
                              count_python, count_raw_direct)


def encoded(codes, dictionary):
    return pa.DictionaryArray.from_arrays(pa.array(codes, type=pa.int32()),
                                          pa.array(dictionary, type=pa.int64()))


class DictionaryCountTests(unittest.TestCase):
    def check_modes(self, column, accepted, expected):
        for mode in ("adaptive", "positive", "scalar", "vector"):
            self.assertEqual(count_accepted(column, accepted, mode=mode), expected, mode)
        self.assertEqual(count_arrow_codes(column, accepted), expected)
        self.assertEqual(count_python(column, accepted), expected)

    def test_exhaustive_decoder(self):
        dictionary = [7, None, 7, -2]
        for n in range(4):
            for codes in itertools.product([None, 0, 1, 2, 3], repeat=n):
                column = encoded(codes, dictionary)
                for accepted in [(), (7,), (-2, -2), (7, -2), (0, 9)]:
                    expected = sum(k is not None and dictionary[k] in accepted for k in codes)
                    self.check_modes(column, accepted, expected)

    def test_bitmap_offsets_and_poison(self):
        for size in (0, 1, 7, 8, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127):
            # Neither a negative nor a very large physical index may access the LUT.
            n = size + 16
            validity = bytes(0 if k % 5 == 0 else 255 if k % 5 < 3 else 181
                             for k in range((n + 7) // 8))
            valid = [bool(validity[k // 8] & (1 << (k % 8))) for k in range(n)]
            codes = array.array("i", [k % 4 if valid[k] else
                                      (-1 if k % 2 else 2**31 - 1) for k in range(n)])
            indices = pa.Array.from_buffers(pa.int32(), n, [pa.py_buffer(validity), pa.py_buffer(codes)])
            column = pa.DictionaryArray.from_arrays(indices, pa.array([1, 2, 7, 9], type=pa.int64()))
            for offset in range(8):
                view = column.slice(offset, size)
                for accepted in [(7,), (1, 7, 9), (2, 9), (), (1, 2, 7, 9)]:
                    expected = sum(valid[k] and [1, 2, 7, 9][k % 4] in accepted
                                   for k in range(offset, offset + size))
                    self.check_modes(view, accepted, expected)

    def test_dictionary_cardinality_and_large_input(self):
        rng = random.Random(4681)
        for cardinality, n in [(1, 64), (15, 101), (16, 102), (17, 103), (300, 32769),
                               (19, 1_000_003)]:
            keys = [rng.randrange(cardinality) for _ in range(n)]
            accepted = tuple(range(0, cardinality, 4))
            expected = sum(k % 4 == 0 for k in keys)
            self.check_modes(encoded(keys, range(cardinality)), accepted, expected)

    def test_raw_extremes_and_unsigned_spans(self):
        lo, hi = -(1 << 63), (1 << 63) - 1
        values = [None, lo, lo + 63, lo + 64, -1, 0, 1, 63, 64, hi, None, 0]
        column = pa.array(values, type=pa.int64())
        for start in range(8):
            for accepted in [(), (lo,), (lo, lo + 63), (lo, lo + 64), (0, 63),
                             (0, 64), (lo, hi), (hi, hi), (0, 1, 0)]:
                expected = sum(x is not None and x in accepted for x in values[start:])
                self.assertEqual(count_raw_direct(column.slice(start), accepted), expected)
                self.assertEqual(count_accepted(column.slice(start), accepted), expected)
                self.assertEqual(count_arrow(column.slice(start), accepted), expected)

    def test_all_null_and_empty_dictionary(self):
        for codes in [[], [None], [None] * 65]:
            self.check_modes(encoded(codes, []), (2,), 0)
        # In particular, raw length minus count(rejected) wrongly counts null indices.
        self.check_modes(encoded([None, 1], [2, 4]), (2,), 0)

    def test_types(self):
        with self.assertRaises(TypeError):
            count_accepted(pa.chunked_array([[1]]), (1,))
        with self.assertRaises(TypeError):
            count_raw_direct(pa.array([1], type=pa.int16()), (1,))
        with self.assertRaises(TypeError):
            count_accepted(pa.array([1], type=pa.int16()), (1,))
        for bad in [True, 1.0, None, 1 << 63, -(1 << 63) - 1]:
            with self.assertRaises(ValueError):
                count_accepted(encoded([0], [2]), (bad,))


if __name__ == "__main__":
    unittest.main()
