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
        example = (f"At CMU PBBS's official small size of 10 million uniform keys, {name} in C++ took "
                   f"{Decimal(intro['candidate_median_ms']):.2f} ms. CMU's radix sort took "
                   f"{Decimal(intro['external_median_ms']):.2f} ms on the same Apple M1 Pro, using one worker and copying its result back.")
        body = (f"**Research only. Established sorts were faster on the public benchmarks.** {example} "
                + link(alg_page, "CMU radix implementation", UPSTREAM) + " · "
                + link(alg_page, "Fastest measured alternatives by language", f"{INDEX}#{leaf.name}") + " · "
                + link(alg_page, "Paired timings", summary))
        apply(alg_page, with_verdict(alg_page.read_text(), body), write)
        table = [f"## {name}", "", example + " " + link(INDEX, "CMU implementation", UPSTREAM) + " · "
                 + link(INDEX, "Practical problem and worked example", f"{alg_page}#what-problem-does-this-solve"), "",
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
                context = "one million uniform PBBS keys on .NET 10 JIT, discovery worker A"
                suffix = " The three .NET modes won 11 of 12 comparisons on constructed jittered slots and 0 of 72 on public inputs."
            else:
                row = selected[leaf.name, lang]
                winner = row["fastest_external_by_median"]
                ours, fastest = (Decimal(row[k]) for k in ("candidate_median_ms", "external_median_ms"))
                context = "one million uniform CMU PBBS integer keys on an Apple M1 Pro"
                if lang == "python":
                    suffix = " The NumPy time includes converting the list and writing the result back."
                if leaf.name == "mean-width-pair-sort" and lang in ("python", "ruby"):
                    binding, = (r for r in rows if (r["implementation"], r["language"], r["family"], r["n"]) ==
                                                      ("native-binding", lang, "randomSeq", "1000000"))
                    suffix += f" The compiled binding took {Decimal(binding['candidate_median_ms']):.2f} ms on the same input."
            if winner != ctrl.method or ours <= fastest:
                raise ValueError(f"{leaf.name}/{lang}: review changed winner or speed decision")
            body = (f"**Research only. This implementation was slower on the public benchmark.** For {context}, "
                    f"{name} took **{ours:.2f} ms**. The fastest method tested was {ctrl.name} at **{fastest:.2f} ms**."
                    + suffix + " " + control_links(port, lang, results))
            apply(port, with_verdict(port.read_text(), body), write)
            table.append(f"| {link(INDEX, LANG[lang], port)} | {ours:.2f} ms | {link(INDEX, ctrl.name, ctrl.source)} | {fastest:.2f} ms |")
        sections[leaf.name] = "\n".join(table)
    return sections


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
        sections.append(f"## {guide.read_text().splitlines()[0][2:]}\n\n{overview}\n\n{application} · {guides}")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the index and generated sorting verdicts")
    args = parser.parse_args()
    sorts = sorting_guides(args.write)
    preface = f"""# Which algorithm was fastest?

An event dashboard can give a different busiest-minute count when the minute starts a few seconds later. Rank Raster Profile counts how many clock alignments give each peak. The only qualified releases are Rust for 60-second bins and C++ for 300-second bins on the documented Apple M1 Pro taxi samples. Those samples supply recorded event times to test the computation. The comparisons below name the fastest implementation for each measured input, representation and machine. [Released implementations, worked example and transfer results](../../../../README.md#released-implementations)

### Sorting integers

The structured cases ask whether an application can order keys cheaply when their source already spaces them out, such as readings taken on a schedule or offsets from consecutive file blocks. All five research sorters lost to established methods on the measured public benchmarks. The tables give median milliseconds for **one million unsigned keys** drawn uniformly from 0 to 999,999. We timed each ordinary public entry point, including any conversion and result writeback. The common PBBS study used five rounds per method on the same Apple M1 Pro. C# comes from a separate .NET 10 JIT study with three rounds on discovery worker A. Compare implementations within a row. The C++ paragraphs also give the official small benchmark of **ten million** keys. [CMU workload definition]({PBBS_SPEC}) · {link(INDEX, "Raw PBBS tables and method order", PBBS / "results")} · {link(INDEX, "All .NET inputs and workers", NET / "results")}

For the Ruby Array used here, the fastest call was the built-in `sort!`. For a Python list of these same bounded integers, the fastest method counted occurrences with NumPy and wrote the sorted values back to the list. The Java, Rust, Go, JavaScript and Swift counting controls allocate a counter for each possible key and use the generator's known bound. Applying them to sparse 64-bit keys would require a different space budget or a fallback. [Ruby Array#sort!]({RUBY}) · [NumPy bincount]({NUMPY}) · [Counting sort]({COUNTING}) · [CMU radix implementation]({UPSTREAM})
"""
    sections = [preface.rstrip(), *sorts.values(),
                "### Counting and profiling time intervals\n\nA capacity audit can ask how many clock alignments kept every batch within a fixed limit. A dashboard comparing several possible limits can use the full distribution of peaks. Each alternative below computes the same answer as the study it accompanies.",
                *interval_sections(), intersection_section(), road_section()]
    apply(INDEX, "\n\n".join(sections) + "\n", args.write)
    print(f"Verified {len(sorts)} sorting studies and the measured alternatives for ten full studies and two discovery pilots.")


if __name__ == "__main__":
    main()
