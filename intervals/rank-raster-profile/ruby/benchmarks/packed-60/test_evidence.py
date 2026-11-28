"""Synthetic protocol tests. No Ruby processes, public fixture bytes or timings are used."""
import csv
from collections import Counter
from fractions import Fraction
import gzip
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import analyze
import design


def receipt(mode, worker, stage):
    on = mode != "interpreter"
    return dict(mode=mode, worker=worker, stage=stage, yjit=mode == "yjit", zjit=mode == "zjit",
                runtime="ruby synthetic", fiddle="synthetic", machine="test", system_version="test",
                compiled_iseqs_at_entry=0, compiled_iseqs_after_warmup=int(on), compiled_iseqs_at_exit=int(on),
                library_sha256="a"*64, extension_sha256="b"*64, startup_wall_ns=1, imports_and_library_ns=2,
                synthetic_warmup_ns=3, fixture_setup_ns=4, clock_resolution_ns=1)


def measured(case, mode, worker, stage, position, planned, calls=3, elapsed=1_000_000):
    round_, date, rep, method = planned
    return dict(mode=mode, worker=worker, stage=stage, position=position, round=round_, date=date,
                representation=rep, method=method, n=case["n"], width=case["w"],
                input_sha256=case["sha256"], calls=calls, elapsed_ns=elapsed, profile=case["profile"])


def save_raw(path, rows):
    with gzip.open(path, "wt", newline="", compresslevel=1) as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class EvidenceTests(unittest.TestCase):
    def test_inventory_and_order(self):
        dates = ["2019-03-" + day for day in design.DAYS]
        self.assertEqual(len(design.METHODS), 37)
        self.assertEqual(len(set(design.INDEPENDENT)), 34)
        siblings = {"ext-rank", "fiddle-rank", "pure-rank"}
        self.assertEqual(set(design.INDEPENDENT), set(design.METHODS) - siblings)
        expected = set(itertools.product(range(1, 4), dates, ("packed", "ordinary"), design.METHODS))
        a = list(design.schedule("yjit", "A", "discovery"))
        b = list(design.schedule("yjit", "B", "discovery"))
        self.assertEqual(Counter(a), Counter(expected))
        self.assertEqual(Counter(b), Counter(expected))
        self.assertNotEqual(a, b)

    def test_rows_and_timer(self):
        planned = [(i, "synthetic-date", "packed", "ext-rank") for i in range(1, 4)]
        case = dict(n="32768", w="60", sha256="c"*64, profile="7:20|8:40")
        # Raw batch means are 50k, 32k and 12k ns; their median is 32k ns.
        rows = [measured(case, "yjit", "A", "discovery", i, event, calls, ns)
                for i, (event, calls, ns) in enumerate(zip(planned, (20, 40, 100),
                                                            (1_000_000, 1_280_000, 1_200_000)))]
        with tempfile.TemporaryDirectory() as tmp, patch.object(analyze, "schedule", return_value=planned):
            path = Path(tmp) / "test.csv.gz"
            def read(records, resolution=1):
                save_raw(path, records)
                return analyze.measurements(path, "yjit", "A", "discovery", {"synthetic-date": case}, resolution)
            timings, batches, calls = read(rows)
            self.assertEqual((batches, calls), (3, 160))
            self.assertEqual(timings["synthetic-date", "packed", "ext-rank"], (Fraction(32_000), True))
            self.assertFalse(read(rows, 10_001)[0]["synthetic-date", "packed", "ext-rank"][1])
            capped = [dict(rows[0], calls=100, elapsed_ns=999_999), *rows[1:]]
            self.assertFalse(read(capped)[0]["synthetic-date", "packed", "ext-rank"][1])
            for key, value in dict(mode="zjit", worker="B", stage="confirmation", position=2,
                                   round=2, date="invented", representation="ordinary", method="ext-fused",
                                   n=54, width=61, input_sha256="f"*64, profile="12:60", calls=2,
                                   elapsed_ns=0).items():
                with self.subTest(field=key), self.assertRaises(ValueError):
                    read([dict(rows[0], **{key:value}), *rows[1:]])
            for wrong in (rows[:-1], rows + [rows[-1]], [rows[1], rows[0], rows[2]],
                          [dict(rows[0], calls=99, elapsed_ns=999_999), *rows[1:]],
                          [dict(rows[0], calls=101), *rows[1:]]):
                with self.assertRaises(ValueError):
                    read(wrong)

    def test_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipt.json"
            for mode in design.MODES:
                normal = receipt(mode, "A", "discovery")
                path.write_text(json.dumps(normal))
                self.assertEqual(analyze.check_receipt(path, mode, "A", "discovery"), normal)
            normal = receipt("yjit", "A", "discovery")
            for key, value in dict(mode="zjit", stage="confirmation", worker="B", yjit=False, zjit=True,
                                   runtime="jruby 1", fiddle="", compiled_iseqs_after_warmup=0,
                                   compiled_iseqs_at_exit=-1, fixture_setup_ns=0, clock_resolution_ns=0,
                                   library_sha256="!", extension_sha256="g"*64).items():
                path.write_text(json.dumps(dict(normal, **{key:value})))
                with self.subTest(field=key), self.assertRaises(ValueError):
                    analyze.check_receipt(path, "yjit", "A", "discovery")

    def test_gate_exact_threshold_ties_and_resolution(self):
        def row(a, b=100, good=True):
            return analyze.comparison({}, (Fraction(a), good), (Fraction(b), True))
        self.assertEqual(analyze.group([row(90)]*8)["passes"], 1)
        # The next exact fraction above 0.90 rounds to the same binary float.
        edge = row(9*10**18 + 1, 10**19)
        self.assertEqual(edge["ratio"], .9)
        self.assertEqual(analyze.group([edge]*8)["passes"], 0)
        tie = analyze.group([row(60)]*7 + [row(100)])
        self.assertEqual((tie["wins"], tie["ties"], tie["losses"], tie["passes"]), (7, 1, 0, 0))
        self.assertEqual(analyze.group([row(60)]*7 + [row(101)])["passes"], 0)
        self.assertEqual(analyze.group([row(60)]*7 + [row(60, good=False)])["passes"], 0)
        self.assertEqual(analyze.group([row(60)]*7)["passes"], 0)

    def test_end_to_end_primary_and_sensitivity(self):
        # Keep the real registry, all 16 dates, and all eight endpoints. One
        # scheduled synthetic batch per cell suffices here; test_rows_and_timer
        # independently exercises the real three-batch median.
        def one_round(mode, worker, stage):
            return [event for event in design.schedule(mode, worker, stage) if event[0] == 1]
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            raw = home / "raw"
            raw.mkdir()
            inputs, answers = [], []
            dates = {}
            for stage, month in design.STAGES.items():
                for day in design.DAYS:
                    date = f"{month}-{day}"
                    meta = dict(id=date, stage=stage, source="taxi", n="32768", w="60")
                    inputs.append(dict(meta, sha256="c"*64, path="unused"))
                    answers.append(dict(meta, profile="2:59|3:1"))
                    dates[date] = dict(inputs[-1], profile=answers[-1]["profile"])
            design.write(home / "manifest.csv", inputs)
            design.write(home / "answers.csv", answers)
            for mode, worker, stage in itertools.product(design.MODES, design.WORKERS, design.STAGES):
                prefix = f"{mode}-{worker}-{stage}"
                (raw / f"{prefix}.json").write_text(json.dumps(receipt(mode, worker, stage)))
                records = []
                for i, event in enumerate(one_round(mode, worker, stage)):
                    _, date, rep, method = event
                    leader = "ext-rolling" if int(date[-2:]) % 2 else "fiddle-fused"
                    ns = 1_000_000 if method == leader else 2_000_000
                    if method == "ext-rank" and mode == "yjit" and rep == "packed":
                        ns = 900_000
                    if method == "fiddle-rank":
                        ns = 800_000
                    records.append(measured(dates[date], mode, worker, stage, i, event, elapsed=3*ns))
                save_raw(raw / f"{prefix}.csv.gz", records)
            out = home / "results"
            with patch.object(analyze, "schedule", side_effect=one_round):
                analyze.analyze(raw, home, out)
                results = design.read(out / "decisions.csv")
                self.assertEqual(len(results), 48)
                primary, = [r for r in results if r["primary"] == "1"]
                self.assertEqual((primary["mode"], primary["representation"], primary["endpoint"]),
                                 ("yjit", "packed", "extension-independent"))
                self.assertEqual((primary["passing_arms"], primary["wins"], primary["resolved"]), ("4", "32", "32"))
                checked = {r["date"]:r["best"] for r in design.read(out / "pairs.csv")
                           if (r["mode"], r["representation"], r["endpoint"]) == ("yjit", "packed", "extension-independent")}
                self.assertEqual(len(checked), 16)
                self.assertEqual(set(checked.values()), {"ext-rolling", "fiddle-fused"})
                wide, = [r for r in results if (r["mode"],r["representation"],r["endpoint"]) ==
                         ("yjit", "packed", "extension-all")]
                self.assertEqual((wide["passing_arms"], wide["losses"]), ("0", "32"))
                stray = raw / "unregistered.json"
                stray.write_text("{}")
                with self.assertRaisesRegex(ValueError, "inventory"):
                    analyze.analyze(raw, home, out)
                stray.unlink()
                last = raw / "zjit-B-confirmation.json"
                last.write_text(json.dumps(dict(receipt("zjit", "B", "confirmation"), library_sha256="f"*64)))
                with self.assertRaisesRegex(ValueError, "library_sha256"):
                    analyze.analyze(raw, home, out)
                last.unlink()
                with self.assertRaisesRegex(ValueError, "inventory"):
                    analyze.analyze(raw, home, out)


if __name__ == "__main__":
    unittest.main()
