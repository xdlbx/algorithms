"""Verify optimized metadata shortcuts against physical-to-logical decoding."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from diagnostic import all_slots, one_slot
from test_dictionary_count import encoded


class MetadataShortcutTests(unittest.TestCase):
    def test_all_540_small_queries(self):
        cases = 0
        for dictionary in ([], [None], [7], [7, None], [7, 7, -2]):
            for codes in product([None, *range(len(dictionary))], repeat=3):
                column = encoded(codes, dictionary)
                for query in ((), (7,), (7, -2), (0,), (0, 0)):
                    expected = sum(k is not None and dictionary[k] in query for k in codes)
                    self.assertEqual(all_slots(column, query), expected)
                    self.assertEqual(one_slot(column, query), expected)
                    cases += 1
        self.assertEqual(cases, 540)


if __name__ == "__main__":
    unittest.main()
