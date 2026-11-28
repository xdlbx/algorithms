"""Exercise raw-receipt rejection and exact paired comparisons without a stopwatch."""
import csv
import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analyze as a
import design


def mock_build():
    hashes = json.loads((a.HERE / "toolchains.json").read_text())["artifacts_sha256"]
    return {"versions": {"jit10": "10.0.15", "jit11": "11.0.0", "aot10": "10.0.15"},
            "os": "test host", "machine": "arm64", "workers": "test workers",
            "environment": {"DOTNET_TieredCompilation": "1", "DOTNET_TieredPGO": "1", "PARLAY_NUM_THREADS": "1"},
            "sha256": {"package": hashes["package"], "package_il": hashes["installed_package_il"],
                       "assembly": hashes["jit_driver"], "aot": hashes["aot_driver"],
                       "library": hashes["native_controls"], "valsort": hashes["valsort"],
                       **{k: "a" * 64 for k in ("dotnet10", "dotnet11", "jit_runtimeconfig", "jit_deps")}}}


def make_process(raw, mode, worker):
    directory = raw / f"{mode}-{worker}"
    directory.mkdir()
    task = a.expected_task(worker)
    v = "11.0.0" if mode == "jit11" else "10.0.15"
    facts = dict(runtime=f".NET {v}", version=v, dynamic_code=str(mode != "aot10"), arch="Arm64", os="MockOS",
                 server_gc="False", clock_hz="1000000000", startup_ms="0", registry_ticks="2500",
                 warm_ticks="30000000", fixture_ticks="5000", pid="129", methods_keys="|".join(sorted(design.KEYS)),
                 methods_records="|".join(sorted(design.RECORDS)))
    (directory / "runtime.tsv").write_text("".join(f"{k}\t{v}\n" for k, v in facts.items()))
    files = design.job_files(mode, worker, task)
    (directory / "schedule.sha256").write_text("".join(
        f"{hashlib.sha256(files[k]).hexdigest()}  {k}\n" for k in sorted(files)))
    with gzip.open(directory / "observations.csv.gz", "wt", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(a.OBS_FIELDS)
        for pos, (rnd, fid, method) in enumerate(design.order(mode, worker, task)):
            f = design.fixtures()[fid]
            candidate = a.CANDIDATES[f["kind"]] == method
            ticks = 270000 if candidate else 300000
            calls = 1 if task == "correctness" else 2
            w.writerow((mode, worker, task, pos, rnd, fid, f["kind"], f["n"], method, calls, ticks, 48,
                        f["expected_route"] if candidate else "Control", f["input_sha256"], f["expected_sha256"]))


def make_data(raw):
    (raw / "build.json").write_text(json.dumps(mock_build()))
    with (raw / "valsort.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(a.VAL_FIELDS)
        for mode in design.MODES:
            for worker in (*design.WORKERS, "check"):
                make_process(raw, mode, worker)
                if worker != "check":
                    for r in design.rows("record-checks.csv"):
                        f = design.fixtures()[r["id"]]
                        w.writerow([mode, worker, r["id"], f["n"], f["expected_sha256"], r["generator_crc"],
                                    r["valsort_crc"], 0, "verified"])


def comparison(method_times, unresolved=()):
    base = dict(mode="test", worker="A", id="test", kind="keys", suite="test", stage="test", n=8, route="Placed")
    batches = {method: {r: a.Batch(2, Fraction(t), Fraction(3, 2), (method, r) not in unresolved)
                        for r, t in enumerate(times, 1)} for method, times in method_times.items()}
    return a.compare(base, "exact", batches)


class ComparisonTests(unittest.TestCase):
    def test_threshold_is_elapsed_fraction_and_inclusive(self):
        _, p = comparison({"exact": [90] * 3, "ctrl": [100] * 3})
        self.assertEqual(p["ratio"], Fraction(9, 10))
        self.assertTrue(p["margin_pass"])
        # Rounded binary floating point cannot distinguish this value from 0.9.
        _, p = comparison({"exact": [90 * 10**20 + 1] * 3, "ctrl": [100 * 10**20] * 3})
        self.assertFalse(p["margin_pass"])

    def test_per_round_rival_changes_and_ties_block(self):
        summary, p = comparison({"exact": [9, 9, 9], "b": [10, 12, 9], "a": [8, 10, 16],
                                 "sibling-one-spill": [2, 2, 2]})
        self.assertEqual((p["ratio"], p["fastest_tied"]), (Fraction(9, 10), "a|b"))
        self.assertEqual((p["round_wins"], p["round1_fastest"], p["round3_fastest"]), (1, "a", "b"))
        self.assertEqual((p["all_fastest"], p["all_ratio"], p["margin_pass"]), ("sibling-one-spill", Fraction(9, 2), False))
        self.assertEqual(summary[0]["median_managed_bytes"], Fraction(3, 2))

    def test_unresolved_sibling_is_visible_in_all_panel(self):
        _, p = comparison({"exact": [9] * 3, "ctrl": [100] * 3, "sibling-one-spill": [7] * 3},
                          unresolved={("sibling-one-spill", 2)})
        self.assertTrue(p["independent_resolved"])
        self.assertFalse(p["resolved"])
        self.assertFalse(p["margin_pass"])


class ReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.raw = Path(cls.temp.name)
        make_data(cls.raw)
        cls.cases = design.fixtures()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_complete_replay(self):
        with tempfile.TemporaryDirectory() as out:
            v = a.analyze(self.raw, Path(out))
            self.assertTrue(v["primary_pass"])
            self.assertEqual((v["eligible_arms"], v["timing_batches"], v["timing_calls"], v["correctness_10m_calls"],
                              v["verified_valsort_outputs"], v["all_resolved_cells"]), (4, 4896, 9792, 90, 24, 120))
            for name, count in dict(methods=1632, pairs=120, groups=60, primary=4, correctness=90, processes=9).items():
                with (Path(out) / (name + ".csv")).open() as f:
                    self.assertEqual(len(list(csv.DictReader(f))), count)
            with (Path(out) / "methods.csv").open() as f:
                row = next(r for r in csv.DictReader(f) if r["method"] == "record-exact")
                self.assertEqual(float(row["median_ns"]), 135000)
                self.assertEqual(float(row["median_managed_bytes"]), 24)
                self.assertEqual(row["route"], self.cases[row["id"]]["expected_route"])

    def test_counts_clock_route_schedule_hashes(self):
        mode, worker = "jit10", "A"
        sample = self.raw / "jit10-A" / "observations.csv.gz"
        ref = next(a.csv_rows(sample, a.OBS_FIELDS))
        rnd, fid, method = design.order(mode, worker, "timing")[0]
        args = (mode, worker, 0, rnd, fid, method)
        for bad in (dict(position="1"), dict(round="0"), dict(task="correctness"), dict(mode="jit11"),
                    dict(worker="B"), dict(method="unknown"), dict(id="unknown"), dict(kind="invalid"), dict(n="0"),
                    dict(route="Unknown"), dict(input_sha256="bad"), dict(output_sha256="bad"), dict(ticks="0"),
                    dict(ticks="999", calls="1"), dict(calls="17"), dict(managed_bytes="-1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.observation(dict(ref, **bad), args, 1_000_000_000, self.cases[fid])
        # A timer may run all 16 calls and still be unresolved. Keep the observation, fail its gate.
        out = a.observation(dict(ref, calls="16", ticks="249999"), args, 1_000_000_000, self.cases[fid])
        self.assertFalse(out.resolved)
        self.assertEqual(out.elapsed_ns, Fraction(249999, 16))
        # Exact resolution boundary at a frequency not divisible by 4,000.
        out = a.observation(dict(ref, calls="1", ticks="250001"), args, 1_000_000_001, self.cases[fid])
        self.assertTrue(out.resolved)

    def test_missing_batch_in_wrong_position(self):
        src = self.raw / "jit10-A" / "observations.csv.gz"
        saved = src.read_bytes()
        try:
            data = gzip.decompress(saved).splitlines(keepends=True)
            for edited in (data[:-1], [*data[:1], data[2], data[1], *data[3:]], [*data, data[-1]]):
                src.write_bytes(gzip.compress(b"".join(edited)))
                with self.assertRaises(ValueError):
                    a.read_processes(self.raw, self.cases)
        finally:
            src.write_bytes(saved)

    def test_missing_10m_worker_and_duplicate_calls(self):
        src = self.raw / "jit11-check" / "observations.csv.gz"
        row = next(a.csv_rows(src, a.OBS_FIELDS))
        rnd, fid, method = design.order("jit11", "check", "correctness")[0]
        with self.assertRaisesRegex(ValueError, "ten-million"):
            a.observation(dict(row, calls="2"), ("jit11", "check", 0, rnd, fid, method), 1000, self.cases[fid])
        tmp = src.with_suffix(".saved")
        src.rename(tmp)
        try:
            with self.assertRaisesRegex(ValueError, "process observations"):
                a.read_processes(self.raw, self.cases)
        finally:
            tmp.rename(src)

    def test_job_digests_and_mode_identity(self):
        root = self.raw / "jit10-A"
        for filename, before, after, error in (("schedule.sha256", "fixtures.tsv", "different", "digest"),
                                               ("schedule.sha256", "order.tsv", "other.tsv", "digest"),
                                               ("runtime.tsv", "dynamic_code\tTrue", "dynamic_code\tFalse", "configuration"),
                                               ("runtime.tsv", "array-sort|", "unknown|", "method")):
            p = root / filename
            saved = p.read_text()
            try:
                self.assertIn(before, saved)
                p.write_text(saved.replace(before, after, 1))
                with self.assertRaisesRegex(ValueError, error):
                    a.read_processes(self.raw, self.cases)
            finally:
                p.write_text(saved)

    def test_record_certificates(self):
        p = self.raw / "valsort.csv"
        saved = p.read_text()
        try:
            lines = saved.splitlines(keepends=True)
            examples = (lines[:-1], [*lines, lines[-1]], [lines[0], lines[1].replace("verified", "failed"), *lines[2:]],
                        [lines[0], lines[1].replace("7fcb979c1484", "cccccccccccc"), *lines[2:]])
            for edited in examples:
                p.write_text("".join(edited))
                with self.assertRaises(ValueError):
                    a.check_valsort(self.raw, self.cases)
        finally:
            p.write_text(saved)

    def test_build_rejects_wrong_artifact_and_version(self):
        build = mock_build()
        procs = [dict(version=v, mode=k, arch="Arm64") for k, v in build["versions"].items()]
        build["sha256"]["package"] = "1" * 64
        with self.assertRaisesRegex(ValueError, "Published package"):
            a.validate_build(build, procs, False)
        a.validate_build(build, procs, True)
        build["versions"]["jit10"] = "10.0.2"
        with self.assertRaisesRegex(ValueError, "Runtime version"):
            a.validate_build(build, procs, True)


if __name__ == "__main__":
    unittest.main()
