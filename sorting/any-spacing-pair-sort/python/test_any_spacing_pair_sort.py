import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "exact-slot-sort" / "python" / "benchmarks"))
from sorter_behavior import SorterBehavior


class TestAnySpacingPairSort(SorterBehavior, unittest.TestCase):
    slug = "spacing-pair-sort"


if __name__ == "__main__":
    unittest.main()
