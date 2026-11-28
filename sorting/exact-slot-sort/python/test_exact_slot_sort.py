import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "exact-slot-sort" / "python" / "benchmarks"))
from sorter_behavior import SorterBehavior


class TestExactSlotSort(SorterBehavior, unittest.TestCase):
    slug = "dyadic-strict"


if __name__ == "__main__":
    unittest.main()
