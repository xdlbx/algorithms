"""Keep the reader's speed comparisons in sync with the benchmark tables and release decisions."""
import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal
import json
import os
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PBBS = ROOT / "sorting/exact-slot-sort/python/benchmarks/public-workloads/pbbs"
NET = ROOT / "sorting/exact-slot-sort/csharp/benchmarks"
INDEX = HERE / "alternatives.md"
START = "<!-- performance-verdict -->"
END = "<!-- /performance-verdict -->"
LANG = {"cpp": "C++", "csharp": "C#", "go": "Go", "java": "Java", "javascript": "JavaScript",
        "python": "Python", "ruby": "Ruby", "rust": "Rust", "swift": "Swift"}
UPSTREAM = "https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h"
RUBY = "https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21"
NUMPY = "https://numpy.org/doc/stable/reference/generated/numpy.bincount.html"
COUNTING = "https://xlinux.nist.gov/dads/HTML/countingsort.html"
PBBS_SPEC = "https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html"


@dataclass(frozen=True)
class Control:
    method: str
    name: str
    source: Path
    docs: str
    doc_name: str


CONTROLS = {
    "cpp": Control("pbbs-parallel-w1-u64-copyback", "CMU PBBS radix sort (one worker)", PBBS / "src/cpp.cpp", UPSTREAM, "PBBS radix source"),
    "python": Control("numpy-bounded-histogram-or-stable-list-roundtrip", "NumPy histogram with list conversion", PBBS.parents[1] / "benchmark.py", NUMPY, "NumPy bincount"),
    "ruby": Control("array-sort", "Ruby Array#sort!", PBBS / "src/ruby_port.rb", RUBY, "Ruby Array#sort!"),
    "csharp": Control("radix11", "11-bit LSD radix sort", NET / "Controls.cs", str(NET / "Controls.cs"), "C# radix implementation"),
}
for lang, src in {"go": "go_ports.go", "java": "JavaPorts.java", "rust": "rust_ports.rs",
                  "javascript": "js_port.mjs", "swift": "main.swift"}.items():
    method = "pbbs-bounded-count" if lang in ("javascript", "swift") else "bounded-counting"
    CONTROLS[lang] = Control(method, "counting sort with the known key bound", PBBS / "src" / src, COUNTING, "NIST counting sort")


def relative(source, target):
    target = str(target)
    if target.startswith(("https://", "http://")):
        return target
    return Path(os.path.relpath(target, source.parent)).as_posix()


def link(source, label, target):
    return f"[{label}]({relative(source, target)})"


def data(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def marker_content(text):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("Missing or duplicate performance verdict")
    return text.split(START, 1)[1].split(END, 1)[0].strip()


def with_verdict(text, body):
    section = START + "\n> [!IMPORTANT]\n> " + body + "\n" + END
    if START in text or END in text:
        marker_content(text)
        return text[:text.index(START)] + section + text[text.index(END) + len(END):]
    lines = text.splitlines(keepends=True)
    badge_line, = (i for i, line in enumerate(lines) if line.startswith("[![CC0"))
    lines.insert(badge_line + 1, "\n" + section + "\n")
    return "".join(lines)


def apply(path, body, write):
    if path.exists() and path.read_text() == body:
        return
    if not write:
        raise ValueError(f"Speed guidance needs updating: {path.relative_to(ROOT)}")
    path.write_text(body)


def control_links(page, language, results):
    c = CONTROLS[language]
    links = [link(page, "Tested implementation", c.source)]
    if language != "csharp":
        links.append(link(page, c.doc_name, c.docs))
    return " · ".join(links + [link(page, "Measured times", results)])


def sorting_guides(write):
    summary = PBBS / "results/candidate-summary.csv"
    rows = data(summary)
    selected = {(r["algorithm"], r["language"]): r for r in rows
                if (r["implementation"], r["family"], r["n"]) == ("public-source", "randomSeq", "1000000")}
    cpp10 = {r["algorithm"]: r for r in rows if (r["language"], r["family"], r["n"]) == ("cpp", "randomSeq", "10000000")}
    sections = {}
    fastest_times = {}
    for study in sorted((ROOT / "sorting").glob("*/python/paper/eligibility.json")):
        leaf = study.parents[2]
        name = (leaf / "README.md").read_text().splitlines()[0][2:]
        audit = json.loads(study.read_text())
        if audit["qualified"]:
            raise ValueError(f"Review the new sort qualification for {leaf.name}")
        intro = cpp10[leaf.name]
        c = CONTROLS["cpp"]
        if intro["fastest_external_by_median"] != c.method:
            raise ValueError(f"{leaf.name}: review the new 10M winner")
        alg_page = leaf / "README.md"
        example = (f"On 10 million uniform PBBS keys, C++ {name} took **{Decimal(intro['candidate_median_ms']):.2f}&nbsp;ms**. "
                   f"One-worker CMU radix sort was faster at **{Decimal(intro['external_median_ms']):.2f}&nbsp;ms** "
                   "on Apple M1 Pro, including writeback.")
        body = (f"**Research only.** {example} "
                + link(alg_page, "CMU radix implementation", UPSTREAM) + " · "
                + link(alg_page, "Fastest measured alternatives by language", f"{INDEX}#{leaf.name}") + " · "
                + link(alg_page, "Paired timings", summary))
        apply(alg_page, with_verdict(alg_page.read_text(), body), write)
        table = [f"### {name}", "", example + " " + link(INDEX, "Worked example", f"{alg_page}#what-problem-does-this-solve"), "",
                 "<details>", "<summary>Compare timings by language on one million keys</summary>", "",
                 "| Language and guide | Research sort | Fastest tested method | Fastest median |", "|---|---:|---|---:|"]
        for lang in LANG:
            if lang not in audit["entries"]:
                continue
            port = leaf / lang / "README.md"
            ctrl = CONTROLS[lang]
            if not ctrl.source.is_file():
                raise ValueError(ctrl.source)
            results = NET / "results/primary.csv" if lang == "csharp" else summary
            suffix = ""
            if lang == "csharp":
                row, = (r for r in data(results) if (r["stage"], r["worker"], r["mode"]) == ("discovery", "A", "jit10"))
                winner = row["fastest"]
                ours, fastest = (Decimal(row[k]) / 1000000 for k in ("candidate_ns", "fastest_ns"))
                context = "one million uniform PBBS keys (.NET 10 JIT, discovery worker A)"
                suffix = " The three .NET modes won 11 of 12 comparisons on constructed jittered slots and 0 of 72 on public inputs."
            else:
                row = selected[leaf.name, lang]
                winner = row["fastest_external_by_median"]
                ours, fastest = (Decimal(row[k]) for k in ("candidate_median_ms", "external_median_ms"))
                context = "one million uniform PBBS keys on Apple M1 Pro"
                if lang == "python":
                    suffix = " The NumPy time includes converting the list and writing the result back."
                if leaf.name == "mean-width-pair-sort" and lang in ("python", "ruby"):
                    binding, = (r for r in rows if (r["implementation"], r["language"], r["family"], r["n"]) ==
                                                      ("native-binding", lang, "randomSeq", "1000000"))
                    suffix += f" The compiled binding took {Decimal(binding['candidate_median_ms']):.2f} ms on the same input."
            if winner != ctrl.method or ours <= fastest:
                raise ValueError(f"{leaf.name}/{lang}: review changed winner or speed decision")
            body = (f"**Research only.** On {context}, {name} was slower than {ctrl.name} "
                    f"(**{ours:.2f}&nbsp;ms** versus **{fastest:.2f}&nbsp;ms**)."
                    + suffix + " " + control_links(port, lang, results))
            apply(port, with_verdict(port.read_text(), body), write)
            fastest_times.setdefault(lang, []).append(fastest)
            table.append(f"| {link(INDEX, LANG[lang], port)} | {ours:.2f}&nbsp;ms | {link(INDEX, ctrl.name, ctrl.source)} | {fastest:.2f}&nbsp;ms |")
        table.extend(["", "</details>"])
        sections[leaf.name] = "\n".join(table)
    summary_rows = ["| Language | Fastest measured method | Median |", "|---|---|---:|"]
    for lang in LANG:
        if lang in fastest_times:
            low, high = min(fastest_times[lang]), max(fastest_times[lang])
            time = f"{low:.2f}" if low == high else f"{low:.2f}–{high:.2f}"
            ctrl = CONTROLS[lang]
            summary_rows.append(f"| {LANG[lang]} | {link(INDEX, ctrl.name, ctrl.source)} | {time}&nbsp;ms |")
    return sections, "\n".join(summary_rows)


def relocate(match, origin):
    target = match[1]
    if target.startswith(("https://", "http://")):
        return match[0]
    path, sep, fragment = target.partition("#")
    resolved = (origin.parent / path).resolve() if path else origin
    if not resolved.exists():
        raise ValueError(f"Broken verdict link in {origin}: {target}")
    return "](" + relative(INDEX, resolved) + sep + fragment + ")"


def interval_sections():
    sections = []
    for path in sorted((ROOT / "intervals").glob("*/python/paper/eligibility.json"),
                       key=lambda p: (p.parents[2].name != "rank-raster-profile", p.parents[2].name)):
        leaf = path.parents[2]
        guide = leaf / "README.md"
        overview = marker_content(guide.read_text())
        paragraphs = [line.removeprefix("> ").strip() for line in overview.splitlines()
                      if line.startswith("> ") and line != "> [!IMPORTANT]"]
        overview = re.sub(r"\]\(([^)]+)\)", lambda m: relocate(m, guide), "\n\n".join(paragraphs))
        ports = json.loads(path.read_text())["entries"]
        guides = " · ".join(link(INDEX, LANG[l], leaf / l / "README.md") for l in LANG if l in ports)
        application = link(INDEX, "Practical problem and worked example", f"{guide}#what-problem-does-this-solve")
        sections.append(f"### {guide.read_text().splitlines()[0][2:]}\n\n{overview}\n\n{application} · {guides}")
    return sections


def intersection_section():
    study = ROOT / "sets/bracket-count/python/benchmarks/discovery"
    results = data(study / "results/summary.csv")
    if [r["worker"] for r in results] != ["A", "B"] or any(r["screen_pass"] != "0" for r in results):
        raise ValueError("Review the Bracket Count recommendation after its screen changes")
    ratios = [Decimal(r["median_ratio"]) for r in results]
    wins = [json.loads(r["fastest_counts"]) for r in results]
    if any(max(w, key=w.get) != "vector4" for w in wins):
        raise ValueError("The most frequent intersection winner has changed")
    return (f"## Bracket Count\n\nA search interface displaying the number of items that pass two filters needs the exact "
            "count of shared IDs. " + link(INDEX, "Filter example", str(ROOT / "sets/bracket-count/README.md") + "#what-problem-does-this-solve") +
            f"\n\n**Research only.** On {results[0]['pairs']} pairs of sorted, distinct census posting lists, "
            f"Bracket Count took {ratios[0]:.2f}× and {ratios[1]:.2f}× the time of the fastest one-shot comparator at "
            f"the paired medians in two CPython workers on M1 Pro. Four-lane SIMD was fastest on {wins[0]['vector4']} "
            f"and {wins[1]['vector4']} pairs. With already-built Roaring bitmaps, use the separately measured "
            "intersection_cardinality API. The weather confirmation stayed sealed. "
            + link(INDEX, "Tested SIMD intersection", str(study / "counts.cpp") + "#L100") + " · "
            + link(INDEX, "One-shot and prepared timings", study / "results/methods.csv") + " · "
            + link(INDEX, "PyRoaring API", "https://pyroaringbitmap.readthedocs.io/en/latest/"))


def road_section():
    study = ROOT / "graphs/road-frontier-tiles/cpp/discovery"
    rows = data(study / "results/summary.csv")
    if [r["worker"] for r in rows] != ["A", "B"] or any(r["screen_pass"] != "0" for r in rows):
        raise ValueError("Review the road-graph recommendation when the discovery result changes")
    leaders = [json.loads(r["winners"]) for r in rows]
    if any(set(c) != {"frontier", "fifo"} for c in leaders):
        raise ValueError("A new graph traversal led one or more source queries")
    ratios = [(Decimal(r["median_ratio"]) - 1) * 100 for r in rows]
    return ("## Road Frontier Tiles\n\nA map editor can find the two-segment neighborhood of a junction by asking for the "
            "minimum hop count to every vertex. " + link(INDEX, "Junction example", str(ROOT / "graphs/road-frontier-tiles/README.md") + "#what-problem-does-this-solve") +
            "\n\n**Research only.** For complete single-source hop distances on the "
            f"Pennsylvania SNAP road network, tiling the level frontier took {ratios[0]:.1f}% and {ratios[1]:.1f}% "
            "more time at the paired medians. The ordinary level frontier or FIFO queue led every source in both "
            "workers. The experiment included the dense distance-vector output from GAPBS and SuiteSparse/LAGraph. "
            + link(INDEX, "Fastest tested C++ queue and frontier", study / "traversal.hpp") + " · "
            + link(INDEX, "Source-by-source timing", study / "results/pairs.csv") + " · "
            + link(INDEX, "Stanford SNAP road network", "https://snap.stanford.edu/data/roadNet-PA.html"))


def log_section():
    leaf = ROOT / "compression/line-seek"
    result = leaf / "ruby/benchmarks/results/summary.csv"
    rows = data(result)
    expected = {(w, str(i)) for w in ("A", "B") for i in range(8)}
    if len(rows) != 16 or {(row["worker"], row["fixture"]) for row in rows} != expected:
        raise ValueError("Incomplete Line Seek discovery")
    if any(row["candidate_eligible"] != "0" or not row["fastest_control_by_median"].startswith("zstd-")
           for row in rows):
        raise ValueError("Review the Line Seek recommendation after its result changes")
    sizes = sorted({int(row["fastest_control_by_median"].split("-")[1].split(".")[0]) for row in rows})
    choices = " or ".join(f"{size} KiB" for size in sizes)
    return ("## Line Seek\n\nFor short excerpts from HDFS logs, fixed-byte seekable Zstandard with a sparse row index "
            f"led both Ruby workers on Apple M1 Pro. The quickest layouts used {choices} frames, depending on "
            "the fixture. Line Seek was slower and exceeded the 110% storage budget on every fixture. "
            + link(INDEX, "Worked example and comparison", leaf / "README.md") + " · "
            + link(INDEX, "Per-fixture controls", result) + " · "
            + link(INDEX, "Seekable Zstandard", "https://github.com/facebook/zstd/tree/v1.5.7/contrib/seekable_format"))


def clock_section():
    leaf = ROOT / "searching/clock-repair"
    result = leaf / "python/benchmarks/results/summary.csv"
    rows = data(result)
    expected = {(w, str(i)) for w in ("A", "B") for i in range(1, 9)}
    if len(rows) != 16 or {(row["worker"], row["month"]) for row in rows} != expected:
        raise ValueError("Incomplete Clock Repair discovery")
    if any(row["fastest_control"] != "merge_point" or Decimal(row["clock_group_ratio"]) <= 1
           for row in rows):
        raise ValueError("Review the Clock Repair recommendation after its result changes")
    return ("## Clock Repair\n\nFor sorted wind and station timestamps, the compiled pointwise linear merge was "
            "most often fastest on every measured NOAA month. The grouped clock predictor lost in both workers "
            "even though it improved on the pointwise predictor. "
            + link(INDEX, "Native linear merge", leaf / "python/native.c") + " · "
            + link(INDEX, "Public comparison", result) + " · "
            + link(INDEX, "Worked example", leaf / "README.md"))


def quantile_section():
    leaf = ROOT / "selection/cap-and-select"
    result = leaf / "python/benchmarks/results/july-confirmation/summary.csv"
    rows = data(result)
    expected = {(w, str(i)) for w in ("A", "B") for i in range(1, 9)}
    if len(rows) != 16 or {(row["worker"], row["day"]) for row in rows} != expected:
        raise ValueError("Incomplete Cap and Select confirmation")
    if any(Decimal(row["median_ratio"]) >= 1 or row["fastest_control"] != "zstd_block" for row in rows):
        raise ValueError("Review the Cap and Select confirmation comparison")
    ports = leaf / "python/benchmarks/results/final-wheel/native-platforms.json"
    checks = json.loads(ports.read_text())["jobs"]
    expected_ports = {(system, arch) for system in ("Linux", "Windows", "Darwin") for arch in ("X64", "ARM64")}
    if len(checks) != 6 or {(job["system"], job["architecture"]) for job in checks
                            if job["consumer"] == "passed"} != expected_ports:
        raise ValueError("Incomplete Cap and Select wheel consumer evidence")
    return ("## Cap and Select\n\nFor four exact ranks of Wikipedia page counts, the striped C++ kernel "
            "called from Python led all eight held-out July hours in both workers on Apple M1 Pro. "
            "Zstandard's blocked histogram adapter was the fastest control most often. Python v0.1.0 "
            "retained a 16.4% median saving on Apple M1 Pro and passed six native consumer checks. "
            + link(INDEX, "Study and example", leaf / "README.md") + " · "
            + link(INDEX, "Per-hour comparisons", result) + " · "
            + link(INDEX, "Native wheel receipts", ports) + " · "
            + link(INDEX, "Python v0.1.0 release", "https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0") + " · "
            + link(INDEX, "Upstream four-table histogram", "https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c"))



def dictionary_count_section():
    study = ROOT / "aggregation/dictionary-count"
    results = study / "python/benchmarks/discovery/summary.csv"
    rows = [row for row in data(results) if row["binding"] == "1" and row["group"] == "all"]
    expected = {"prepared": "vector", "raw": "direct"}
    ranges = {}
    for boundary, control in expected.items():
        arm = [row for row in rows if row["boundary"] == boundary]
        if len(arm) != 3 or any(row["control"] != control for row in arm):
            raise ValueError(f"Update Dictionary Count speed guidance for {boundary}")
        ratios = [Decimal(row["median_ratio"]) for row in arm]
        ranges[boundary] = f"{min(ratios):.2f}×–{max(ratios):.2f}×"
    return (
        "## Dictionary Count\n\n"
        "On three 65,536-row January 2024 yellow-taxi slices, the Python candidate took "
        f"**{ranges['prepared']}** the elapsed time of the fixed native table loop on prepared "
        f"Arrow dictionaries and **{ranges['raw']}** the time of direct native membership on raw "
        "Arrow integers at the three pooled worker medians. The native controls won the pooled "
        "comparisons on Apple Arm64. For a library-only approach, PyArrow can build the mask "
        "and sum it. "
        + link(INDEX, "Matched native controls", study / "python/kernels.c")
        + " · " + link(INDEX, "Paired measurements", results)
        + " · " + link(INDEX, "PyArrow membership", "https://arrow.apache.org/docs/python/generated/pyarrow.compute.is_in.html")
        + " · " + link(INDEX, "Study and proof", study / "README.md")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the index and generated sorting verdicts")
    args = parser.parse_args()
    sorts, best_times = sorting_guides(args.write)
    preface = f"""# Which algorithm was fastest?

Rank Raster Profile qualified in Rust and C++ on the documented Apple M1 Pro taxi workloads. Use the tables below to choose a method for a particular input and runtime. [Release results](../../../../README.md#released-implementations) · [Time windows](#counting-and-profiling-time-intervals) · [Set intersections](#bracket-count) · [Road graphs](#road-frontier-tiles) · [Compressed logs](#line-seek)

## Sorting integers

All five research sorts were slower on the public workloads. These winners sorted **one million unsigned keys drawn uniformly from 0 to 999,999**. Times include required conversions and writeback. Compare each candidate with its own language's baseline.

{best_times}

The counting methods use the known key bound. The PBBS study used five rounds per method on Apple M1 Pro. C# used three rounds on .NET 10 JIT, discovery worker A. The individual studies also report C++ times on the official ten-million-key input. [CMU workload]({PBBS_SPEC}) · {link(INDEX, "PBBS timings", PBBS / "results")} · {link(INDEX, ".NET timings", NET / "results")} · [Ruby sort!]({RUBY}) · [NumPy bincount]({NUMPY}) · [CMU radix implementation]({UPSTREAM})
"""
    sections = [preface.rstrip(), *sorts.values(),
                "## Counting and profiling time intervals\n\nA counter reports how many clock alignments stay within one capacity limit. A profile reports the full distribution of peaks.",
                *interval_sections(), intersection_section(), road_section(), log_section(), clock_section(), quantile_section(),
                dictionary_count_section()]
    apply(INDEX, "\n\n".join(sections) + "\n", args.write)
    print(f"Verified {len(sorts)} sorting studies and the measured alternatives across the research catalog.")


if __name__ == "__main__":
    main()
