"""Reproduce the catalog audit without modifying the checkout or timing any workloads."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations_with_replacement, product
from fractions import Fraction
import gzip
import importlib.util
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def raw_pilots(root):
    for study, verify in [
        ("graphs/road-frontier-tiles/cpp/discovery", True),
        ("sets/bracket-count/python/benchmarks/discovery", True),
        ("searching/clock-repair/python/benchmarks", False),
        ("compression/line-seek/ruby/benchmarks", False),
    ]:
        cwd = root / study
        cmd = ["analyze.py", "results", "--verify"] if verify else ["summarize.py", "results"]
        result = subprocess.run([sys.executable, "-B", *cmd], cwd=cwd, check=True, capture_output=True)
        if not verify:
            assert result.stdout.decode().splitlines() == (cwd / "results/summary.csv").read_text().splitlines()
        print(f"{study}: recorded raw replay passed")


def raw_families(root):
    """Use the original study-specific summaries in isolated output directories."""
    pbbs = root / "sorting/exact-slot-sort/python/benchmarks/public-workloads/pbbs"
    phase = root / "intervals/phase-window-counter/python/benchmarks/public-workloads"
    cadence = root / "intervals/cadence-fold-counter/python/benchmarks/rust-go"
    peak = root / "intervals/peak-pair-profile/python/benchmarks"
    rank = root / "intervals/rank-raster-profile/python/benchmarks/rust-study"
    packed = root / "intervals/rank-raster-profile/ruby/benchmarks/packed-60/package/replay"

    def run(script, *args):
        subprocess.run([sys.executable, "-B", script, *args], check=True, capture_output=True)

    def same(src, output, names):
        for name in names.split():
            assert (src / name).read_bytes() == (output / name).read_bytes(), src / name
        print(f"{src.relative_to(root)}: raw replay matched {names}")

    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        copy = shutil.copytree(pbbs, tmp / "pbbs")
        run(copy / "src/summarize.py")
        same(pbbs / "results", copy / "results", "candidate-summary.csv checks.csv official-driver.csv")

        copy = shutil.copytree(phase / "results", tmp / "phase")
        run(phase / "summarize.py", copy)
        same(phase / "results", copy, "paired.csv summary.csv")
        strict = [r for r in rows(copy / "summary.csv") if r["timing_resolved"] == "1"
                  and r["discovery_wins"] == r["confirmation_wins"] == "6"]
        print(f"Phase and Anchor: {len(strict)} of 80 rows win both sets of six months")

        copy = shutil.copytree(cadence / "results/heldout", tmp / "cadence")
        run(cadence / "study/heldout_summary.py", copy)
        same(cadence / "results/heldout", copy, "pairs.csv summary.csv")

        run(peak / "rollup.py", peak / "interpreted", tmp / "peak")
        same(peak / "interpreted", tmp / "peak", "pairs.csv summary.csv")

        copy = shutil.copytree(rank / "packaged-reattest", tmp / "rank")
        run(rank / "study/summarize.py", copy)
        same(rank / "packaged-reattest", copy, "paired.csv summary.csv")

        run(packed / "summarize.py", packed / "raw", tmp / "summary.csv")
        same(packed, tmp, "summary.csv")


def ruby_controls(root):
    """Cross-check Peak Pair as a measured, ordinary-array comparator."""
    here = root / "intervals/rank-raster-profile/ruby/benchmarks"
    paths = [*here.glob("results/cruby-*.csv"), *here.glob("packed-60/raw/interpreter-*.csv.gz")]
    assert len(paths) == 8
    for path in sorted(paths):
        data = defaultdict(lambda: defaultdict(list))
        answers = defaultdict(set)
        with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as stream:
            for row in csv.DictReader(stream):
                if row["representation"] != "ordinary" or row.get("w", "60") != "60":
                    continue
                date = row.get("id") or row["date"]
                data[date][row["method"]].append(Fraction(int(row["elapsed_ns"]), int(row["calls"])))
                if "profile" in row:
                    answers[date].add(row["profile"])
        assert len(data) == 8 and all(len(a) == 1 for a in answers.values())
        ratios = []
        for methods in data.values():
            assert all(len(v) == 3 for v in methods.values())
            times = {n: median(v) for n, v in methods.items()}
            candidate = times.pop("peak-pair")
            ratios.append(candidate / min(times.values()))
        print(f"CRuby, 60 s, {path.name}: {sum(r < 1 for r in ratios)}/8, median {float(median(ratios)):.6f}x")


def anchor_residues():
    cases = 0
    for w in range(1, 65):
        for u in range(w):
            for gap in range(w):
                end = u + gap
                target = end if end < w else end - w
                assert target == (u + gap) % w
                cases += 1
    print(f"Anchor Mask: one-remainder endpoint formula matches all {cases} narrow-width cases")


def execution(root):
    maximum = 2**64 - 1
    for path in sorted((root / "sorting").glob("*")):
        candidate = load(path / "python" / (path.name.replace("-", "_") + ".py")).sort_in_place
        total = 0
        for length in range(6):
            for xs in product([0, 1, 2, maximum], repeat=length):
                output = list(xs)
                candidate(output)
                assert output == sorted(xs), (path, xs, output)
                total += 1
        print(f"{path.name}: {total} lists matched Python sorting")
    modes = ["phase-window-counter", "anchor-mask-counter", "cadence-fold-counter",
             "peak-pair-profile", "rank-raster-profile"]
    candidates = [load(root / "intervals" / m / "python" / (m.replace("-", "_") + ".py")) for m in modes]
    total = 0
    for n in range(7):
        for values in combinations_with_replacement([0, 1, 2, 7], n):
            for shift in [0, maximum - 7]:
                xs = [x + shift for x in values]
                for w in [1, 2, 3, 8]:
                    peaks = [max(Counter((x - p) // w for x in xs).values(), default=0) for p in range(w)]
                    hist = sorted(Counter(peaks).items())
                    for module in candidates[3:]:
                        assert module.profile(xs, w) == hist
                    for c in [1, 2, 5]:
                        for module in candidates[:3]:
                            assert module.count(xs, w, c) == sum(x <= c for x in peaks)
                    total += 1
    print(f"Intervals: {total} list/width cases, {total * 11} direct oracle comparisons")


# Each finite proposition is kernel-checked against the unmodified definitions.
# The cases deliberately exercise distinct contract boundaries and mutation witnesses.
PROBES = {
    "AnySpacingPairSort": ["SpacingPair.sort [9, 0, 2, 2] = [0,2,2,9]"],
    "TwinBucketSort": ["DyadicPair.sort [9,0,2,2] = [0,2,2,9]"],
    "MeanWidthPairSort": ["MeanWidthPair.sort [9,0,2,2] = [0,2,2,9]"],
    "ExactSlotSort": ["GridSort.sort [3,2,2,0] = [0,2,2,3]"],
    "OneSpillSort": ["GridRepair.sort [3,2,2,0] = [0,2,2,3]"],
    "PhaseWindowCounter": ["PhaseWindow.count 3 1 [0,2] = 2"],
    "AnchorMaskCounter": ["AnchorMask.countFused 3 1 [0,2] = 2"],
    "CadenceFoldCounter": ["CadenceFold.countPeaks 3 1 [0,2] = 2", "CadenceFold.countPeaks 5 1 [0,0] = 0"],
    "PeakPairProfile": ["PeakPairProfile.profile 3 0 [0,2] = [2,1,1]"],
    "RankRasterProfile": ["(List.range 3).map (fun p => RankRasterProfile.rasterPeak 3 p [0,2]) = [2,1,1]",
                          "RankRasterProfile.rank [0,0,1] 0 = 0"],
    "RollingWindow": ["RollingWindow.rolling (RollingWindow.frequency [0,0,1]) (-1) 2 2 1 = 3"],
    "GuardedJSONField": ["GuardedJSONField.dualDelimiter 58 34 = none",
                         "GuardedJSONField.dualDelimiter 57 34 = some 18"],
    "CapAndSelect": ["[0,1,2,3].map (CapAndSelect.select [2,1,1] 1) = [some 1, some 1, some 2, none]"],
    "ClockRepair": ["ClockRepair.repairedBound 3 (fun i => if i < 2 then 0 else 3) 0 99 = 2",
                    "ClockRepair.result (fun _ => 0) 2 1 2 = -1"],
    "BracketCount": ["(BracketCount.bracketModel [0,2,3] [1,2,4]).2 = 1",
                     "(BracketCount.bracketModel [0,2] [1]).2 = 0"],
    "LineSeek": ["LineSeek.physicalCount [97,10,10] = 2", "LineSeek.physicalCount [97,10,98] = 2",
                 "LineSeek.readAt [97,10,98] 1 1 1 2 = [98]"],
    "RoadFrontierTiles": ["RoadFrontierTiles.maskWord 1 0 [255,256,256] = 1",
                          "RoadFrontierTiles.maskWord 0 3 [255,256,256] = 2^63"],
    "QueueRank": ['(ResearchQueue.prefer ⟨"z", 5, 1, 2, 2⟩ ⟨"a", 1, 5, 2, 2⟩).id = "a"'],
}


def kernel(root, lean):
    inventory = subprocess.check_output(["git", "ls-files", "*.lean"], cwd=root, text=True).splitlines()
    assert len(inventory) == len(PROBES) == 18
    with TemporaryDirectory() as tmp:
        for rel in inventory:
            src = root / rel
            target = Path(tmp) / src.name
            samples = PROBES[src.stem]
            tactic = "first | decide +kernel | cbv"
            if src.stem == "CadenceFoldCounter":
                tactic = "rw [CadenceFold.countPeaks_exact (by decide) (by decide) _ (by decide)] <;> decide"
            text = src.read_text() + "\n" + "\n".join(f"example : {e} := by {tactic}" for e in samples)
            if src.stem == "AnchorMaskCounter":
                text += """
example (x d w : Nat) (hw : 0 < w) (hd : d < w) :
    (x+d)%w = (if x%w+d < w then x%w+d else x%w+d-w) := by
  have hx := Nat.mod_lt x hw
  rw [Nat.add_mod, Nat.mod_eq_of_lt hd]
  split
  next h => exact Nat.mod_eq_of_lt h
  next h =>
    rw [Nat.mod_eq_sub_mod (by omega)]
    exact Nat.mod_eq_of_lt (by omega)
"""
            target.write_text(text + "\n")
            proc = subprocess.run([lean, "-DwarningAsError=true", str(target)], capture_output=True, text=True)
            if proc.returncode:
                print(proc.stdout[-5500:] + proc.stderr, file=sys.stderr)
                raise SystemExit(f"Lean failure: {src.name}")
            extra = " plus the general single-remainder lemma" if src.stem == "AnchorMaskCounter" else ""
            print(f"{src.name}: {len(samples)} kernel witnesses passed{extra}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="Algorithms checkout")
    p.add_argument("--lean", help="official Lean 4.36.0 executable to recheck formal witnesses")
    args = p.parse_args()
    root = args.root.resolve()
    raw_pilots(root)
    raw_families(root)
    ruby_controls(root)
    anchor_residues()
    execution(root)
    if args.lean:
        kernel(root, args.lean)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
