"""Exercise the replay checks using synthetic times and the public input identities."""
import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analyze import analyze, read_measurements
from design import CANDIDATE, HERE, cases, schedule, scopes


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name) / "worker.csv.gz"
        self.fixtures = HERE / "fixtures"
        self.arm = ("pypy-jit", "A", "discovery")
        by_date = cases(self.fixtures, "discovery")
        self.rows = []
        for position, (batch, date, method) in enumerate(schedule(*self.arm)):
            ref = by_date[date]
            self.rows.append(dict(mode="pypy-jit", worker="A", stage="discovery", position=position,
                                  batch=batch, date=date, method=method, n=32768, width=900,
                                  input_sha256=ref["sha256"], calls=3, elapsed_ns=3_000_000,
                                  profile=ref["profile"]))

    def run_rows(self, rows):
        with gzip.open(self.path, "wt", newline="") as f:
            writer = csv.DictWriter(f, self.rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        return read_measurements(self.path, *self.arm, self.fixtures)

    def test_complete_schedule(self):
        groups, observations, calls = self.run_rows(self.rows)
        self.assertEqual((len(groups), observations, calls), (8, 8 * 19 * 3, 8 * 19 * 3 * 3))
        for methods in groups.values():
            self.assertEqual(set(methods), {CANDIDATE, *scopes("pypy-jit")["all"]})
            self.assertTrue(all(len(batch) == 3 for batch in methods.values()))

    def test_missing_reordered_and_extra_observations(self):
        for rows in (self.rows[:-1], self.rows[1:] + self.rows[:1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                self.run_rows(rows)

    def test_wrong_data_and_underresolved_batches(self):
        for key, value in (("input_sha256", "wrong"), ("profile", "0:900"), ("calls", "2"),
                           ("elapsed_ns", "2999999"), ("width", "60"), ("worker", "B")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_rows([dict(self.rows[0], **{key:value}), *self.rows[1:]])

    def test_full_inventory_required(self):
        with self.assertRaisesRegex(ValueError, "inventory"):
            analyze(self.path.parent, self.fixtures, self.path.parent)


if __name__ == "__main__":
    unittest.main()
