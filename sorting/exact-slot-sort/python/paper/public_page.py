"""Publication figures shared between the sorting papers and their landing pages."""

import csv
import io
from pathlib import Path

from paper_style import (
    MUTED,
    ORANGE,
    TEAL,
    comparison_plot,
    footer,
    header,
    para,
    right,
    rule,
    source,
    text,
)
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = ROOT / "sorting/exact-slot-sort/python/benchmarks/public-workloads"
ARTIFACTS = "https://github.com/xdlbx/algorithms/tree/main/sorting/exact-slot-sort/python/benchmarks/public-workloads"
LABELS = {
    "bounded-count32": "Bounded count (32-bit)",
    "bounded-count": "Bounded count",
    "pbbs-parallel-w1-u64-copyback": "PBBS radix (1 worker)",
    "pbbs-serial-u64-copyback": "PBBS serial radix",
    "counting-sort": "Counting sort",
    "byte-radix": "Byte radix",
    "std-sort": "std::sort",
    "radix-records": "Indexed byte radix",
    "pdq-records": "pdqsort (records)",
    "std-records": "std::sort (records)",
    "std-prefix": "std::sort (prefix)",
    "highway-prefix": "VQSort (prefix)",
    "highway-vqsort": "Highway VQSort",
    "ska-radix": "Ska radix",
}
LANGS = {
    "swift": "Swift",
    "javascript": "JavaScript",
    "cpp": "C++",
    "java": "Java",
    "rust": "Rust",
    "go": "Go",
    "python": "Python",
    "ruby": "Ruby",
}
DISTRIBUTIONS = {"randomSeq": "uniform", "exptSeq": "exponential"}


def read(file):
    with file.open() as handle:
        return list(csv.DictReader(handle))


def cell_name(r):
    family, suite, n = r["family"], r["suite"], int(r["n"])
    sizes = {
        65536: "65K",
        1000000: "1M",
        10000000: "10M",
        1048576: "1.05M",
        8388608: "8.39M",
    }
    if suite == "NAS":
        return f"NAS {family}  /  {sizes[n]}"
    if suite == "PBBS":
        return f"PBBS {DISTRIBUTIONS[family]}  /  {sizes[n]}"
    return f"Records {family}  /  {sizes[n]}"


def chart(c, leaf, y):
    rows = [
        r for r in read(EVIDENCE / "cpp-summary.csv") if r["algorithm"] == leaf.name
    ]
    assert (
        len(rows) == 11 and len({(r["suite"], r["n"], r["family"]) for r in rows}) == 11
    )
    plotted = [
        (
            cell_name(r),
            float(r["median_control_over_candidate"]),
            LABELS[r["control"]],
            f"{float(r['candidate_median_ms']):.2f}",
        )
        for r in rows
    ]
    return comparison_plot(c, y, plotted, "Candidate (ms)", row_height=17)


def ports(c, leaf, y):
    rows = [
        r
        for r in read(EVIDENCE / "pbbs/results/candidate-summary.csv")
        if r["algorithm"] == leaf.name and int(r["n"]) == 10**6
    ]
    table = {(r["language"], r["implementation"], r["family"]): r for r in rows}
    text(c, 54, y, "Implementation", 9, "Helvetica-Bold", MUTED)
    right(c, 294, y, "Uniform", 9, "Helvetica-Bold", MUTED)
    right(c, 411, y, "Exponential", 9, "Helvetica-Bold", MUTED)
    right(c, 557, y, "Winning pairs / 10", 9, "Helvetica-Bold", MUTED)
    rule(c, y - 5)
    for variant in ("public-source", "native-binding", "bigint-reference"):
        for lang, name in LANGS.items():
            u = table.get((lang, variant, "randomSeq"))
            if u is None:
                continue
            e = table[lang, variant, "exptSeq"]
            assert int(u["measured_pairs"]) == int(e["measured_pairs"]) == 5
            y -= 19
            text(
                c,
                54,
                y,
                name
                + {
                    "native-binding": " (native wrapper)",
                    "bigint-reference": " (BigInt)",
                    "public-source": " (number lane)" if lang == "javascript" else "",
                }[variant],
                10,
            )
            for row, x in ((u, 294), (e, 411)):
                ratio = float(row["median_fastest_external_over_candidate"])
                right(
                    c,
                    x,
                    y,
                    f"{ratio:.3f}x",
                    9.6,
                    "Helvetica-Bold",
                    TEAL if ratio >= 1 else ORANGE,
                )
            wins = int(u["wins_against_every_external"]) + int(
                e["wins_against_every_external"]
            )
            right(c, 557, y, f"{wins} / 10", 9.6)
    return y - 15


def public_pages(c, leaf, title):
    y = header(c, "External workload replication", "Public sorting benchmarks")
    y = (
        para(
            c,
            54,
            y,
            504,
            "Each C++ marker is the median of paired control time divided by candidate time. "
            "The control named on each row had the lowest median of all external methods tested in that cell. "
            "A marker below one favors the control. The right column gives the candidate’s median elapsed time.",
            10.4,
            14,
        )
        - 19
    )
    y = chart(c, leaf, y)
    for desc in (
        "NASA NPB IS. Ten successive states of the official integer-ranking workload were replayed in three blocks per class. Rows time complete sorts of widened keys. Full-output verification follows the timer. NASA’s official score times ranking on its native representation.",
        "PBBS integerSort. Two upstream key-only generators at one million and the published small size of ten million keys. Each row contains five passes over a deterministic fixture. The one-worker C++ controls include the actual PBBS kernels operating on uint64 keys, with result copyback charged.",
        "Sort Benchmark. Uniform and skewed 100-byte records at three starting offsets per cell. The wrapper refines equal prefixes using all ten key bytes and preserves each payload. Full-record checks and upstream valsort passed. The timer covers in-memory sorting and adapter costs.",
    ):
        y = para(c, 54, y, 500, desc, 10, 13) - 11
    source(
        c,
        54,
        y,
        "Replay scripts, pinned sources, validator results and individual observations.",
        ARTIFACTS,
    )
    assert y > 50
    footer(c, title, c.getPageNumber())
    y = header(
        c, "External workload replication", "The same PBBS inputs across languages"
    )
    y = (
        para(
            c,
            54,
            y,
            504,
            "Median paired time ratio at one million keys. For each of five measured passes we divide the "
            "fastest eligible external control time in that language by the candidate time. Control selection can change "
            "between passes. A value of 0.50x means that the candidate took twice as long.",
            10.6,
            15,
        )
        - 21
    )
    y = ports(c, leaf, y)
    y = (
        para(
            c,
            54,
            y - 6,
            504,
            "All implementations received the same key values and had to match the entire upstream-checked output. "
            "The five repetitions reuse each deterministic sequence. The win count combines both distributions. "
            "Language runtimes, containers and controls differ, so the ratios describe alternatives within each language.",
            10.6,
            15,
        )
        - 16
    )
    y = (
        para(
            c,
            54,
            y,
            504,
            "The full study also checks every port on both ten-million-key cases. Only C++ has repeated paired "
            "measurements at that size. Four-worker reference-driver results and both published serial and parallel drivers are available in the raw study.",
            10.6,
            15,
        )
        - 19
    )
    source(
        c,
        54,
        y,
        "Per-language comparators, methods, routes, absolute times and individual trials.",
        ARTIFACTS + "/pbbs",
    )
    footer(c, title, c.getPageNumber())


def readme_figures():
    import pypdfium2 as pdfium

    for p in (ROOT / "sorting").glob("*/python/paper/eligibility.json"):
        leaf = p.parents[2]
        stream = io.BytesIO()
        c = Canvas(stream, pagesize=(612, 317), invariant=1)
        title = (leaf / "README.md").read_text().splitlines()[0].removeprefix("# ")
        text(c, 54, 291, title + " on public workloads", 16, "Helvetica-Bold")
        text(
            c,
            54,
            271,
            "C++  /  Paired control time divided by candidate time. Above 1x favors the candidate.",
            9.4,
            color=MUTED,
        )
        chart(c, leaf, 249)
        c.showPage()
        c.save()
        doc = pdfium.PdfDocument(stream.getvalue())
        page = doc[0]
        page.render(scale=2.5).to_pil().convert("RGB").save(
            p.parent / "public-workloads.png"
        )
        page.close()
        doc.close()


if __name__ == "__main__":
    readme_figures()


def strengthened_page(c, leaf, title):
    evidence = EVIDENCE.parent / "strengthened-controls"
    rows = [
        r
        for r in read(evidence / "cells.csv")
        if r["algorithm"] == leaf.name
        and r["originally_qualifying"] == "1"
        and r["panel"] in ("challengeA", "challengeB")
    ]
    if not rows:
        return
    grouped = {}
    for r in rows:
        grouped.setdefault((r["language"], r["family"], int(r["n"])), {})[
            r["panel"]
        ] = r
    y = header(c, "Qualification replication", "Which earlier wins survived?")
    y = (
        para(
            c,
            54,
            y,
            503,
            "These rows qualified under the earlier specialized-workload rule. We replayed its original two panels and added "
            "two independent panels of nine fixtures each. Controls now include a duplicate-checked bitmap, "
            "bounded counting, a verified arithmetic progression and a GCD-compressed bitmap. Each method "
            "must sort arbitrary input correctly, including when its specialized path declines.",
            10.6,
            15,
        )
        - 22
    )
    for x, label in (
        (54, "Port"),
        (140, "Earlier qualifying input"),
        (354, "Panel A"),
        (412, "Panel B"),
        (478, "All four"),
    ):
        text(c, x, y, label, 9, "Helvetica-Bold", MUTED)
    rule(c, y - 6)
    families = {
        "nondyadic_triple": "Spacing-five triple",
        "trace_seconds": "Meter seconds",
        "stride_three": "Stride three",
        "two_late": "Two late collisions",
        "one_late": "One late collision",
    }
    decisions = {
        r["language"]: r
        for r in read(evidence / "decisions.csv")
        if r["algorithm"] == leaf.name
    }
    for (language, family, n), panels in sorted(grouped.items()):
        y -= 21
        a, b = panels["challengeA"], panels["challengeB"]
        qualified = f"{family}/{n}" in decisions[language]["matching_all_four"].split(
            "|"
        )
        text(c, 54, y, LANGS[language], 9.8)
        text(c, 140, y, f"{families[family]} / {n:,}", 9.5)
        for x, row in ((354, a), (412, b)):
            saved = 100 * (1 - float(row["median_fraction"]))
            text(c, x, y, f"{saved:+.1f}%", 9.6, color=TEAL if saved >= 10 else ORANGE)
        text(
            c,
            478,
            y,
            "Passed" if qualified else "Missed",
            9.3,
            color=TEAL if qualified else ORANGE,
        )
    y = (
        para(
            c,
            54,
            y - 23,
            504,
            "The two middle columns show median percent of elapsed time saved against the fastest "
            "eligible method on each fixture. Negative savings mean the candidate took longer. The final column "
            "requires the same family and size to pass in all four panels, a median saving of at least 10%, "
            "a genuine placement or repair path and a win on each paired input. The public-workload release decision is recorded separately.",
            10.3,
            15,
        )
        - 20
    )
    if leaf.name == "mean-width-pair-sort":
        y = (
            para(
                c,
                54,
                y,
                504,
                "For Python and Ruby each native competitor used the same public checked list or Array wrapper. "
                "Conversion and writeback costs were charged to every alternative. The earlier compiled-wrapper "
                "advantage disappeared on both fresh panels.",
                10.3,
                15,
            )
            - 18
        )
    source(
        c,
        54,
        y,
        "All 60,576 measured calls, fixture identities, checks and paired decisions.",
        ARTIFACTS.rsplit("/", 1)[0] + "/strengthened-controls",
    )
    footer(c, title, c.getPageNumber())
