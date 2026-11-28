import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "exact-slot-sort" / "python" / "benchmarks"))
from check import check_one


def test_sorter():
    check_one("dyadic-pair-buckets")


if __name__ == "__main__":
    test_sorter()
