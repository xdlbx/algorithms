"""Regression tests for the scoped Wikimedia release gate."""

import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from cap_select_evidence import PACKAGE_SOURCE, fixtures, paired, validate_cap_and_select

ROOT = Path(__file__).resolve().parents[4]
STUDY = ROOT / "selection/cap-and-select"
BASE = STUDY / "python/benchmarks"


class WikimediaEvidence(unittest.TestCase):
    def test_changed_package_inputs_cannot_reuse_installed_wheel_results(self):
        spec = json.loads((STUDY / "python/paper/eligibility.json").read_text())
        evidence = spec["entries"]["python"]["public_evidence"]
        validate_cap_and_select(ROOT, STUDY, "python", evidence)
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            leaf = root / STUDY.relative_to(ROOT)
            port = leaf / "python"
            shutil.copytree(BASE, port / "benchmarks")
            for name in PACKAGE_SOURCE:
                shutil.copyfile(STUDY / "python" / name, port / name)
            for name in PACKAGE_SOURCE:
                with self.subTest(name=name):
                    path = port / name
                    original = path.read_bytes()
                    path.write_bytes(original + b"\n")
                    with self.assertRaisesRegex(ValueError, "package source differs from the benchmarked revision"):
                        validate_cap_and_select(root, leaf, "python", evidence)
                    path.write_bytes(original)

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
