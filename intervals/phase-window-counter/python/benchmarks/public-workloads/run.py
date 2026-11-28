"""Build the common 5-language harness with the additional exact early-proof control."""

import argparse, csv, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(
    p
    for p in HERE.parents
    if (p / "intervals/anchor-mask-counter/go/counter.go").is_file()
)
LANGS = ["python", "ruby", "java", "rust", "go"]


def patch(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        raise ValueError(f"driver changed: {path.name} {old}")
    path.write_text(s.replace(old, new))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fixtures", type=Path)
    ap.add_argument("build", type=Path)
    ap.add_argument("results", type=Path)
    ap.add_argument("--languages", nargs="+", choices=LANGS, default=LANGS)
    ap.add_argument("--compile-only", action="store_true")
    args = ap.parse_args()
    fixtures = args.fixtures.resolve()
    work = args.build.resolve()
    results = args.results.resolve()
    results.mkdir(parents=True, exist_ok=True)
    for leaf in ("phase-window-counter", "anchor-mask-counter"):
        base = ROOT / "intervals" / leaf
        for lang in LANGS:
            for p in (base / lang).rglob("*"):
                if not p.is_file() or p.suffix not in {
                    ".py",
                    ".rb",
                    ".go",
                    ".mod",
                    ".java",
                    ".rs",
                    ".toml",
                    ".lock",
                }:
                    continue
                parts = p.relative_to(base / lang).parts
                if any(
                    c in parts
                    for c in (
                        "target",
                        "public-workloads",
                        "release-qualification",
                        "interior-holes",
                        "patterns",
                        "correctness-corpus",
                        "test",
                        "tests",
                    )
                ):
                    continue
                dest = work / "intervals" / leaf / lang / p.relative_to(base / lang)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
    anchor = work / "intervals/anchor-mask-counter"
    phase = work / "intervals/phase-window-counter"
    py = anchor / "python/benchmarks"
    rb = anchor / "ruby/benchmarks"
    ja = anchor / "java/benchmarks"
    rs = anchor / "rust/benchmarks/src"
    go = anchor / "go/study"
    for name, dest in [
        ("early.py", py),
        ("early.rb", rb),
        ("EarlyProof.java", ja),
        ("early.rs", rs),
        ("early.go", go),
    ]:
        shutil.copyfile(HERE / "controls" / name, dest / name)
    patch(
        py / "benchmark.py",
        "METHODS = {",
        'from early import count as early_proof, separated, crowded\n\nMETHODS = {"separated":separated,"crowded":crowded,"early-proof": early_proof, ',
    )
    patch(
        rb / "benchmark.rb",
        "methods = {",
        "require_relative 'early'\nmethods = {'separated'=>EarlyProof.method(:separated),'crowded'=>EarlyProof.method(:crowded),'early-proof' => EarlyProof.method(:count), ",
    )
    patch(ja / "AnchorBench.java", "METHODS = Map.of(", "METHODS = Map.ofEntries(")
    jsrc = (ja / "AnchorBench.java").read_text()
    a, tail = jsrc.split("METHODS = Map.ofEntries(", 1)
    items, b = tail.split(");", 1)
    # Map.of has overloads only up to ten entries.
    import re

    pairs = re.findall(r'"([^"]+)",\s*([\w:]+)', items)
    pairs += [
        ("early-proof", "EarlyProof::count"),
        ("separated", "EarlyProof::separated"),
        ("crowded", "EarlyProof::crowded"),
    ]
    assert len(pairs) == 11
    (ja / "AnchorBench.java").write_text(
        a
        + "METHODS = Map.ofEntries("
        + ",".join('Map.entry("' + k + '",' + v + ")" for k, v in pairs)
        + ");"
        + b
    )
    patch(rs / "main.rs", "mod projected;", "mod projected;\nmod early;")
    patch(
        rs / "main.rs",
        '"anchor-mask" =>',
        '"separated" => early::separated, "crowded" => early::crowded, "early-proof" => early::count,\n                "anchor-mask" =>',
    )
    patch(
        go / "controls.go",
        "map[string]counter{",
        'map[string]counter{"separated": separated, "crowded": crowded, "early-proof": early, ',
    )
    env = dict(
        os.environ,
        PYTHONDONTWRITEBYTECODE="1",
        GOWORK="off",
        CARGO_TARGET_DIR=str(work / "target"),
        RUSTFLAGS="-C target-cpu=native",
    )

    def run(cmd, **kw):
        subprocess.run(list(map(str, cmd)), env=env, check=True, **kw)

    def tool(name, default=None):
        return os.environ.get(name, default or name.lower())

    if "java" in args.languages:
        classes = work / "classes"
        classes.mkdir(exist_ok=True)
        wrapper = (
            phase
            / "python/benchmarks/release-qualification/interval-confirm/WarmService.java"
        )
        ref = ROOT / "intervals/phase-window-counter" / wrapper.relative_to(phase)
        run(
            [
                tool("JAVAC"),
                "-d",
                classes,
                phase / "java/PhaseWindowCounter.java",
                phase / "java/PhaseBench.java",
                anchor / "java/AnchorMaskCounter.java",
                *ja.glob("*.java"),
                ref,
            ]
        )
    if "rust" in args.languages:
        run(
            [
                tool("CARGO"),
                "build",
                "--locked",
                "--release",
                "--bin",
                "anchor-mask-benchmark",
                "--manifest-path",
                rs.parent / "Cargo.toml",
            ]
        )
    if "go" in args.languages:
        run([tool("GO"), "build", "-o", work / "go-bench", "."], cwd=go)
    lock = ROOT / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
    if args.compile_only:
        return
    for panel in ["discovery", "confirmation"]:
        for lang in args.languages:
            out = results / f"{lang}-{panel}.csv"
            common = [fixtures / panel, out]
            if lang == "python":
                cmd = [tool("PYTHON", sys.executable), py / "benchmark.py", *common]
            elif lang == "ruby":
                cmd = [tool("RUBY"), "--disable-yjit", rb / "benchmark.rb", *common]
            elif lang == "java":
                cmd = [
                    tool("JAVA"),
                    "-Xms512m",
                    "-Xmx512m",
                    "-cp",
                    classes,
                    "WarmService",
                    fixtures / "warm",
                    *common,
                ]
            elif lang == "rust":
                cmd = [work / "target/release/anchor-mask-benchmark", *common]
            else:
                cmd = [work / "go-bench", fixtures / panel / "schedule.csv"]
                with out.open("w") as f:
                    run([sys.executable, lock, *cmd], stdout=f)
                continue
            run([sys.executable, lock, *cmd])


if __name__ == "__main__":
    main()
