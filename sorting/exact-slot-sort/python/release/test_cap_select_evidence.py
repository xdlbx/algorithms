"""Regression tests for the scoped Wikimedia release gate."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from cap_select_evidence import BENCHMARK_SOURCE, PACKAGE_SOURCE, fixtures, paired, rows, validate_cap_and_select

ROOT = Path(__file__).resolve().parents[4]
STUDY = ROOT / "selection/cap-and-select"
BASE = STUDY / "python/benchmarks"


class WikimediaEvidence(unittest.TestCase):
    def test_changed_benchmark_or_package_sources_cannot_reuse_existing_results(self):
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
            changes = {port / name: "package" for name in PACKAGE_SOURCE}
            changes.update({port / "benchmarks" / name: "benchmark" for name in BENCHMARK_SOURCE})
            for path, kind in changes.items():
                with self.subTest(path=path.relative_to(port)):
                    original = path.read_bytes()
                    path.write_bytes(original + b"\n")
                    with self.assertRaisesRegex(ValueError, f"{kind} source differs from the benchmarked revision"):
                        validate_cap_and_select(root, leaf, "python", evidence)
                    path.write_bytes(original)

    def test_final_wheel_satisfies_the_gate(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        original = paired(BASE / "results/july-confirmation", sizes, "july")
        self.assertEqual(paired(BASE / "results/final-wheel", sizes, "july", original), original)

    def test_relabelled_worker_copy_is_rejected(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        source = BASE / "results/final-wheel"
        with TemporaryDirectory() as temp:
            target = Path(temp)
            shutil.copyfile(source / "A.csv", target / "A.csv")
            copied = rows(source / "A.csv")
            for row in copied:
                row["worker"] = "B"
            with (target / "B.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=copied[0].keys())
                writer.writeheader()
                writer.writerows(copied)
            with self.assertRaisesRegex(ValueError, "worker B's schedule"):
                paired(target, sizes, "july")

    def test_copied_timings_with_correct_worker_schedule_are_rejected(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        source = BASE / "results/final-wheel"
        with TemporaryDirectory() as temp:
            target = Path(temp)
            shutil.copyfile(source / "A.csv", target / "A.csv")
            times = {(row["day"], row["round"], row["method"]): row["ns_per_call"]
                     for row in rows(source / "A.csv")}
            copied = rows(source / "B.csv")
            for row in copied:
                row["ns_per_call"] = times[row["day"], row["round"], row["method"]]
            with (target / "B.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=copied[0].keys())
                writer.writeheader()
                writer.writerows(copied)
            with self.assertRaisesRegex(ValueError, "reused timing samples"):
                paired(target, sizes, "july")

    def test_confirmation_csv_cannot_be_reused_as_final_wheel_evidence(self):
        spec = json.loads((STUDY / "python/paper/eligibility.json").read_text())
        evidence = spec["entries"]["python"]["public_evidence"]
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            leaf = root / STUDY.relative_to(ROOT)
            port = leaf / "python"
            base = port / "benchmarks"
            shutil.copytree(BASE, base)
            for name in PACKAGE_SOURCE:
                shutil.copyfile(STUDY / "python" / name, port / name)
            for worker in ("A", "B"):
                result = f"results/final-wheel/{worker}.csv"
                copied = (base / f"results/july-confirmation/{worker}.csv").read_bytes()
                (base / result).write_bytes(copied)
                evidence["sha256"][result] = sha256(copied).hexdigest()
            with self.assertRaisesRegex(ValueError, "reused timing samples"):
                validate_cap_and_select(root, leaf, "python", evidence)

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
                paired(target, sizes, "july")

    def test_wheel_answer_drift_rejects_the_arm(self):
        sizes, _ = fixtures(BASE / "july-fixtures.csv", 7)
        answers = paired(BASE / "results/july-confirmation", sizes, "july")
        answers[1] = (*answers[1][:-1], 0)
        with self.assertRaisesRegex(ValueError, "exact answers"):
            paired(BASE / "results/final-wheel", sizes, "july", answers)


if __name__ == "__main__":
    unittest.main()
