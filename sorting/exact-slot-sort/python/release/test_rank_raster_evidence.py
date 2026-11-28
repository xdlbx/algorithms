"""Independently challenge the archived inputs, measured procedures and release selectors."""
from collections import Counter
import csv
from itertools import combinations_with_replacement
from fractions import Fraction
import gzip
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from public_evidence import PROTOCOLS, validate
import rank_raster_evidence as rr

ROOT = Path(__file__).resolve().parents[4]
LEAF = ROOT / "intervals/rank-raster-profile"
NATIVE = LEAF / rr.NATIVE
RUST = LEAF / rr.RUST


def spec(widths):
    return {"protocol": rr.PROTOCOL, "source": "taxi", "n": rr.N, "widths": widths}


def record(language, widths):
    return {"qualified": [language], "release_evidence": "public-workloads",
            "entries": {language: {"public_evidence": spec(widths)}}}


class RankRasterEvidenceTests(unittest.TestCase):
    def test_release_checker_loads_from_an_isolated_checkout(self):
        verifier = Path(__file__).resolve().with_name("public_evidence.py")
        with TemporaryDirectory() as outside:
            subprocess.run([sys.executable, "-I", str(verifier), "--help"], cwd=outside,
                           stdout=subprocess.DEVNULL, check=True)

    @classmethod
    def setUpClass(cls):
        cls.exact = rr.public_inputs(LEAF)

    def temporary(self):
        ctx = TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        return Path(ctx.name).resolve()

    def copy_corpus(self):
        leaf = self.temporary() / "intervals/rank-raster-profile"
        a = LEAF / rr.BASE / "corpus/fixtures"
        b = leaf / rr.BASE / "corpus/fixtures"
        shutil.copytree(a,b)
        return leaf,b

    def test_coordinate_prefix_oracle_matches_direct_physical_assignment(self):
        for n in range(1,6):
            for xs in combinations_with_replacement(range(5),n):
                for w in (1,2,3,6):
                    counts=Counter(max(Counter((x-phase)//w for x in xs).values()) for phase in range(w))
                    expected="|".join(f"{h}:{counts[h]}" for h in sorted(counts))
                    self.assertEqual(rr.physical_profile(xs,w),expected)

    def test_named_protocol_and_complete_actual_decisions(self):
        self.assertIs(PROTOCOLS[rr.PROTOCOL], rr.validate_rank_raster)
        validate(LEAF, record("cpp", [300]))
        validate(LEAF, record("rust", [60]))
        self.assertEqual(rr.evaluate(LEAF, "java", self.exact, rr.fingerprints(LEAF, "java")), set())

    def test_real_first_panel_wins_do_not_override_negative_rechecks(self):
        for lang,width in (("rust",300),("rust",900),("cpp",60),("cpp",900),("cpp",3600),("java",60)):
            with self.subTest(lang=lang,width=width), self.assertRaisesRegex(ValueError, "failed primary or strengthened"):
                validate(LEAF, record(lang,[width]))

    def test_rejects_undocumented_language_source_size_width_or_role_selector(self):
        attempts = [
            ("python", spec([60])), ("ruby", spec([60])), ("go", spec([60])),
            ("cpp", {**spec([60]), "source":"other"}), ("rust", {**spec([60]), "n":True}),
            ("cpp", spec([])), ("cpp",spec([60,60])), ("cpp",spec([300,60])),
            ("rust",spec([True])), ("rust", spec([1])),
            ("cpp",{**spec([60]),"candidate":"rank-max"}), ("cpp",{**spec([60]),"controls":["direct"]}),
        ]
        for language, request in attempts:
            with self.subTest(request=request,language=language),self.assertRaises(ValueError):
                rr.validate_rank_raster(ROOT,LEAF,language,request)
        with self.assertRaisesRegex(ValueError,"outside"):
            rr.validate_rank_raster(ROOT,ROOT/"sorting/rank-raster-profile","cpp",spec([60]))

    def test_exact_nonthreshold_case_and_eight_unique_races(self):
        self.assertTrue(rr.passes_arm([Fraction(9,10)]*8))
        self.assertFalse(rr.passes_arm([Fraction(90000000000000001,10**17)]*8))
        self.assertFalse(rr.passes_arm([Fraction(3,5)]*7+[Fraction(1)]))
        with self.assertRaisesRegex(ValueError,"eight independent"):
            rr.passes_arm([Fraction(3,5)]*7)

    def test_compressed_fixture_missing_and_cross_month_reuse(self):
        leaf,fixtures=self.copy_corpus()
        a=fixtures/"keys/taxi-2019-04-02.u64le.gz"
        b=fixtures/"keys/taxi-2019-11-02.u64le.gz"
        shutil.copyfile(a,b)
        with self.assertRaisesRegex(ValueError,"repeated discovery/confirmation"):
            rr.public_inputs(leaf)
        a.unlink()
        with self.assertRaisesRegex(ValueError,"missing or indirect"):
            rr.public_inputs(leaf)

    def test_date_checks_do_not_trust_an_unchanged_filename(self):
        leaf,fixtures=self.copy_corpus()
        p=fixtures/"keys/taxi-2019-11-02.u64le.gz"
        april=fixtures/"keys/taxi-2019-04-02.u64le.gz"
        with gzip.open(april,"rb") as f:
            wrong=list(struct.unpack(f"<{rr.N}Q",f.read()))
        wrong[-1]+=1  # Unique content, still in the wrong month.
        with gzip.open(p,"wb") as f:f.write(struct.pack(f"<{rr.N}Q",*wrong))
        with self.assertRaisesRegex(ValueError,"out of day"):
            rr.public_inputs(leaf)

    def test_manifest_repetition_and_forged_answer(self):
        for filename,mutation,expected_error in [
            ("manifest.csv",lambda rows:rows+[rows[0]],"duplicate public fixture"),
            ("answers.csv",lambda rows:[{**rows[0],"profile":"1:60"}]+rows[1:],"physical-bin oracle mismatch"),
        ]:
            leaf,fixtures=self.copy_corpus()
            p=fixtures/filename
            rows=mutation(rr.read_csv(p))
            with p.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,expected_error):
                rr.public_inputs(leaf)

    def arm(self, rust=False, extended=False):
        if rust:
            d=RUST/("packaged-reattest" if extended else "results")
            return rr.read_csv(d/"A-discovery-schedule.csv"),rr.read_csv(d/"A-discovery.csv")
        d=(NATIVE/"explicit-streams" if extended else NATIVE)/"results"
        return rr.read_csv(d/"schedules/A-discovery.csv"),rr.read_csv(d/"A-cpp-discovery.csv")

    def check_arm(self, schedule, raw, rust=False, extended=False, worker="A", stage="discovery"):
        return rr.read_arm(schedule,raw,self.exact,worker,stage,"rust" if rust else "cpp",extended)

    def test_named_sibling_or_omitted_control_cannot_replace_an_independent_rival(self):
        for rust,extended,removed in [(False,False,"stream8-u16-simd"),(False,True,"explicit8-u16-simd-rows"),
                                      (True,True,"freq16-special8")]:
            sch,raw=self.arm(rust,extended)
            ids=sch[0]["methods"].split("|")
            ids[ids.index(removed)]=ids[0] if ids[0]!=removed else ids[1]
            sch[0]["methods"]="|".join(ids)
            with self.assertRaisesRegex(ValueError,"preregistered comparator"):
                self.check_arm(sch,raw,rust,extended)

    def test_schedules_and_results_are_cross_checked_in_sequence(self):
        for target,field,value in [
            ("raw","profile","2:900"), ("raw","order","9"), ("raw","language","Java"),
            ("raw","method","unknown-implementation"),("schedule","input_file","taxi-2019-11-02.u64le"),
            ("raw","stage","confirmation"),("schedule","id","2019-11-02"),
        ]:
            sch,raw=self.arm()
            (sch if target=="schedule" else raw)[0][field]=value
            with self.subTest(target=target,field=field), self.assertRaises(ValueError):
                self.check_arm(sch,raw)
        sch,raw=self.arm()
        for bad in (raw[:-1],raw+[raw[-1]]):
            with self.assertRaises(ValueError):self.check_arm(sch,bad)

    def test_invalid_timing_and_wrong_rust_worker_are_rejected(self):
        sch,raw=self.arm(True)
        for field,value in (("worker","B"),("verified","no"),("sha256","0"*64),
                            ("calls","0"),("calls","1"),("elapsed_ns","999")):
            broken=[{**raw[0],field:value},*raw[1:]]
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                self.check_arm(sch,broken,True)

    def test_forged_fast_time_and_source_change_fail_against_sealed_hashes(self):
        leaf=self.temporary()/"intervals/rank-raster-profile"
        index=json.loads((Path(rr.__file__).with_name(rr.PIN_FILE)).read_text())
        for relative in {**index["common"],**index["rust"]}:
            destination=leaf/relative
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(LEAF/relative,destination)
        for relative in index["upstream"]["rust"]:
            name=Path("peak-pair-profile")/relative
            dest=leaf.parent/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(LEAF.parent/name,dest)
        raw=leaf/rr.RUST/"packaged-reattest/A-confirmation.csv"
        data=rr.read_csv(raw)
        next(r for r in data if r["method"]=="rank16-special-skip")["elapsed_ns"]="5000000"
        with raw.open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=data[0],lineterminator="\n")
            writer.writeheader();writer.writerows(data)
        # Rewriting an untrusted summary or checksum sidecar cannot authorize the edited raw time.
        (raw.parent/"summary.csv").write_text("pass\n1\n")
        (raw.parent/"raw.sha256").write_text(rr.digest(raw)+"  "+raw.name+"\n")
        with self.assertRaisesRegex(ValueError,"sealed evidence fingerprint"):
            rr.fingerprints(leaf,"rust")
        shutil.copyfile(LEAF/rr.RUST/"packaged-reattest/A-confirmation.csv",raw)
        (leaf/"rust/src/lib.rs").write_text("// changed production candidate\n")
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            rr.fingerprints(leaf,"rust")

    def test_cpp_cannot_fall_back_to_previous_two_panels(self):
        pins=rr.fingerprints(LEAF,"cpp")
        for name in list(pins):
            if "native/packaged-reattest/" in name:
                del pins[name]
        with self.assertRaisesRegex(ValueError,"missing sealed worker"):
            rr.evaluate(LEAF,"cpp",self.exact,pins)

    def test_worker_reuse_and_missing_mandatory_packaged_rerun(self):
        pins=rr.fingerprints(LEAF,"rust")
        copy=dict(pins)
        copy[str(rr.RUST/"results/B-discovery.csv")]=pins[str(rr.RUST/"results/A-discovery.csv")]
        with self.assertRaisesRegex(ValueError,"reused timings"):
            rr.evaluate(LEAF,"rust",self.exact,copy)
        del pins[str(rr.RUST/"packaged-reattest/B-confirmation.csv")]
        with self.assertRaisesRegex(ValueError,"missing sealed worker"):
            rr.evaluate(LEAF,"rust",self.exact,pins)


if __name__ == "__main__":
    unittest.main()
