"""Exercise the entire evidence path with controlled timings and the pinned public input samples."""
from collections import defaultdict
import csv
from fractions import Fraction
from pathlib import Path
from shutil import copyfile
from statistics import median
from tempfile import TemporaryDirectory
import unittest

from public_evidence import METHODS, STAGES, event_inputs, paired_arm, validate


class PairedDecisionTests(unittest.TestCase):
    def test_resolved_small_win_passes_current_rule_and_misses_frozen_ten_percent(self):
        trials = {"group": {"candidate": (9950, 1, 42), "control": (10000, 1, 42)}}
        methods = {"candidate", "control"}
        inputs = {"group": 42}
        self.assertEqual(paired_arm(trials, "candidate", methods, inputs), Fraction(199, 200))
        with self.assertRaisesRegex(ValueError, "frozen threshold"):
            paired_arm(trials, "candidate", methods, inputs, frozen_maximum=Fraction(9, 10))
        trials["group"]["candidate"] = (10000, 1, 42)
        with self.assertRaisesRegex(ValueError, "fails to beat"):
            paired_arm(trials, "candidate", methods, inputs)


class PublicEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.leaf = root / "intervals/phase-window-counter"
        self.base = self.leaf / "python/benchmarks/public-workloads"
        self.base.mkdir(parents=True)
        original = Path(__file__).resolve().parents[4] / self.base.relative_to(root)
        for name in ("sampled-seconds.csv", "source-digests.csv"):
            copyfile(original / name, self.base / name)
        self.spec = {"protocol": "recorded-events-v1", "source":"meter", "n":256, "w":60, "c":1}
        self.record = {"qualified":["java"], "release_evidence":"public-workloads", "entries":{"java":{"public_evidence":self.spec}}}
        inputs = event_inputs(self.base, "meter", 256, 60, 1)
        for series_id, series in enumerate((self.base / "results", self.base / "results/repeat"), 1):
            series.mkdir(exist_ok=True)
            summary = dict(language="java",algorithm="phase-window-counter",source="meter",n=256,w=60,c=1,
                           timing_resolved=1,external_pass=1)
            for arm, stage in enumerate(STAGES):
                ratios = []
                rows = []
                for rep, (result,digest) in inputs[stage].items():
                    candidate = 4200 + series_id + arm + rep
                    other = 6000 + rep
                    ratios.append(Fraction(candidate,other))
                    for method in sorted(METHODS):
                        rows.append(dict(language="java",family="meter_60_1",n=256,w=60,c=1,rep=rep,method=method,
                                         elapsed_ns=candidate if method=="phase-window" else other,
                                         calls=1,result=result,sha256=digest,verified="yes"))
                self.write(series / f"java-{stage}.csv", rows)
                summary[stage+"_fraction"] = float(median(ratios))
                summary[stage+"_wins"] = 6
            self.write(series / "summary.csv",[summary])

    def write(self,path,rows):
        with path.open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n");writer.writeheader();writer.writerows(rows)

    def rows(self,path):
        with path.open() as f:return list(csv.DictReader(f))

    def test_valid_marker_summary_and_replay(self):
        validate(self.leaf,self.record)
        self.record.pop("release_evidence")
        with self.assertRaisesRegex(ValueError,"external public evidence"):validate(self.leaf,self.record)

    def test_false_summary_does_not_override_slow_candidate_or_wrong_output(self):
        data=self.base/"results/java-confirmation.csv"
        rows=self.rows(data);row=next(r for r in rows if r["method"]=="phase-window")
        row["elapsed_ns"]="9500";self.write(data,rows)
        with self.assertRaisesRegex(ValueError,"fails to beat"):validate(self.leaf,self.record)
        row["elapsed_ns"]="4100";row["result"]="999";self.write(data,rows)
        with self.assertRaisesRegex(ValueError,"incorrect result"):validate(self.leaf,self.record)

    def test_repeated_worker_omitted_rival_and_unregistered_protocol(self):
        data=self.base/"results/repeat/java-confirmation.csv"
        rows=self.rows(data)
        copyfile(self.base/"results/java-confirmation.csv",data)
        with self.assertRaisesRegex(ValueError,"reused"):validate(self.leaf,self.record)
        self.write(data,[r for r in rows if r["method"]!="separated"])
        with self.assertRaisesRegex(ValueError,"rivals"):validate(self.leaf,self.record)
        self.spec["protocol"]="private-fixture"
        with self.assertRaisesRegex(ValueError,"unknown external"):validate(self.leaf,self.record)

    def test_missing_evidence_and_mislabeled_repetition(self):
        empty = {"qualified": ["java"], "release_evidence": "public-workloads", "entries": {"java": {}}}
        with self.assertRaisesRegex(ValueError, "missing named"):validate(self.leaf, empty)
        path = self.base / "results/java-confirmation.csv"
        rows = self.rows(path)
        first_digest = next(r["sha256"] for r in rows if r["rep"] == "1")
        for row in rows:
            if row["rep"] == "2":row["sha256"] = first_digest
        self.write(path, rows)
        with self.assertRaisesRegex(ValueError, "different or unverified"):validate(self.leaf,self.record)

    def test_bad_source_or_timer(self):
        data=self.base/"results/java-discovery.csv";rows=self.rows(data)
        for r in rows:r["elapsed_ns"]="100" if r["method"]=="phase-window" else "200"
        self.write(data,rows)
        with self.assertRaisesRegex(ValueError,"timer-unresolved"):validate(self.leaf,self.record)
        with (self.base/"sampled-seconds.csv").open("a") as f:f.write("wrong")
        with self.assertRaisesRegex(ValueError,"fingerprint"):validate(self.leaf,self.record)


if __name__ == "__main__":
    unittest.main()
