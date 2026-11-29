"""Regression tests for the scoped Wikimedia release gate."""

import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from cap_select_evidence import fixtures, paired

BASE = Path(__file__).resolve().parents[4] / "selection/cap-and-select/python/benchmarks"


class WikimediaEvidence(unittest.TestCase):
    def test_final_wheel_satisfies_the_gate(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        original = paired(BASE / "results/july-confirmation", sizes)
        self.assertEqual(paired(BASE / "results/final-wheel", sizes, original), original)

    def test_missing_rival_rejects_the_arm(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        with TemporaryDirectory() as temp:
            target = Path(temp)
            source = BASE / "results/final-wheel"
            shutil.copyfile(source / "B.csv", target / "B.csv")
            with (source / "A.csv").open(newline="") as stream:
                fields = csv.DictReader(stream)
                changed = [row for row in fields if not (
                    row["day"] == "1" and row["round"] == "0" and row["method"] == "zstd_block")]
                keys = fields.fieldnames
            with (target / "A.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=keys)
                writer.writeheader()
                writer.writerows(changed)
            with self.assertRaisesRegex(ValueError, "comparators? set is incomplete"):
                paired(target, sizes)

    def test_wheel_answer_drift_rejects_the_arm(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        answers = paired(BASE / "results/july-confirmation", sizes)
        answers[1] = (*answers[1][:-1], 0)
        with self.assertRaisesRegex(ValueError, "exact answers"):
            paired(BASE / "results/final-wheel", sizes, answers)


if __name__ == "__main__":
    unittest.main()
