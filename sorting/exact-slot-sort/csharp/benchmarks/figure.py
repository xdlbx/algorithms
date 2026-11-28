"""Draw the .NET workload chart and append its two vector pages to the sorting paper."""
import argparse
import csv
import json
from math import isclose, isfinite
from fractions import Fraction
from pathlib import Path
from statistics import median
from xml.dom import minidom

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor

HERE = Path(__file__).resolve().parent
MODES = (("jit10", ".NET 10 JIT"), ("jit11", ".NET 11 JIT"), ("aot10", ".NET 10 Native AOT"))
WORKERS = ("A", "B")
GROUPS = (
    ("Public benchmark inputs", (
        ("PBBS uniform", "1M keys", ("pbbs-randomSeq-1000000", "pbbs-randomSeq-10000000-window-8000000-1000000")),
        ("PBBS exponential", "1M keys", ("pbbs-exptSeq-1000000", "pbbs-exptSeq-10000000-window-8000000-1000000")),
        ("NASA IS class S", "65,536 keys", ("nas-S-01", "nas-S-10")),
        ("NASA IS class W", "1,048,576 keys", ("nas-W-01", "nas-W-10")),
        ("Sort Benchmark uniform", "65,536 records", ("gensort-uniform-4296015872", "gensort-uniform-281474977759232")),
        ("Sort Benchmark skewed", "65,536 records", ("gensort-skewed-4296015872", "gensort-skewed-281474977759232")),
    )),
    ("Constructed inputs", tuple(
        (label, "65,536 keys", (f"study-{family}-1729", f"study-{family}-65537"))
        for family, label in (("aligned-jitter", "Aligned slot jitter"), ("late-duplicate", "Late duplicate"),
                              ("exact-progression", "Shuffled progression"), ("full-u64", "Full-width random"))
    )),
)
TITLE = "Exact Slot Sort"
WEB = "https://github.com/xdlbx/algorithms/tree/main/sorting/exact-slot-sort"
W, H = 620, 484
INK, MUTED, TEAL = "#17303a", "#4e656e", "#08786e"


def read_table(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_study(study):
    records = {}
    members = {ident for _, group in GROUPS for _, _, ids in group for ident in ids}
    mode_ids = {mode for mode, _ in MODES}
    for row in read_table(study / "results/pairs.csv"):
        mode, ident, worker = row["mode"], row["id"], row["worker"]
        key = mode, ident, worker
        if mode not in mode_ids or ident not in members or worker not in WORKERS or key in records:
            raise ValueError(f"unexpected or duplicate matched comparison {key}")
        row["resolved"] = int(row["resolved"])
        if row["resolved"] not in (0, 1):
            raise ValueError(f"invalid timer resolution {key}")
        for field in ("ratio", "candidate_ns", "fastest_ns"):
            row[field] = float(row[field])
            if row["resolved"] and (not isfinite(row[field]) or row[field] <= 0):
                raise ValueError(f"invalid {field} in {key}")
        exact = Fraction(row["ratio_exact"])
        if not isclose(row["ratio"], float(exact), rel_tol=1e-10):
            raise ValueError(f"displayed and exact ratios differ in {key}")
        row["faster"] = exact < 1
        row["round_wins"] = int(row["round_wins"])
        row["margin_pass"] = int(row["margin_pass"])
        records[key] = row
    for mode, _ in MODES:
        observed = {(ident, w) for m, ident, w in records if m == mode}
        expected = {(ident, w) for ident in members for w in WORKERS}
        if observed != expected and (mode == "jit10" or observed):
            raise ValueError(f"incomplete {mode} fixture inventory: {expected ^ observed}")
    decision = json.loads((study / "results/decision.json").read_text())
    primary = primary_rows(records)
    if decision["primary_pass"] != all(r["margin_pass"] for _, _, r in primary):
        raise ValueError("reported primary decision disagrees with its four arms")
    return records, decision


def primary_rows(records):
    scaled, window = GROUPS[0][1][0][2]
    return [(label, worker, records["jit10", ident, worker])
            for ident, label in ((scaled, "Scaled 1M"), (window, "10M window"))
            for worker in WORKERS]


def grouped(records, mode, ids):
    return [records[mode, ident, w] for ident in ids for w in WORKERS if (mode, ident, w) in records]


def section_outcomes(records, families):
    values = [r for _, _, ids in families for mode, _ in MODES for r in grouped(records, mode, ids) if r["resolved"]]
    return sum(r["faster"] for r in values), len(values)


def ratio_label(x):
    return f"{x:.2f}" if x < 100 else f"{x:,.0f}"


def chart(records):
    d = Drawing(W, H)
    d.add(Rect(0, 0, W, H, fillColor=HexColor("#ffffff"), strokeColor=None))

    def label(x, y, value, size=10, bold=False, color=INK, anchor="start"):
        d.add(String(x, y, value, fontName="Helvetica-Bold" if bold else "Helvetica",
                     fontSize=size, fillColor=HexColor(color), textAnchor=anchor))

    label(10, H-24, "Exact Slot Sort against the fastest independent sort", 17, True)
    label(10, H-41, "Candidate time / fastest control time on the same input and worker. Smaller ratios favor Exact Slot Sort.", 10, color=MUTED)
    label(10, H-62, "Workload", 10, True)
    left, col = 198, 137
    for k, (_, mode) in enumerate(MODES):
        label(left+(k+.5)*col, H-62, mode, 10.1, True, anchor="middle")
    d.add(Line(10, H-69, W-10, H-69, strokeColor=HexColor("#bdcdcf"), strokeWidth=.65))
    y = H-85
    for heading, families in GROUPS:
        label(10, y, heading, 10.4, True, TEAL)
        y -= 21
        for family, n, ids in families:
            label(12, y+1, family, 10.5, True)
            label(12, y-10, n, 8.5, color=MUTED)
            for j, (mode, _) in enumerate(MODES):
                measurements = grouped(records, mode, ids)
                valid = [r["ratio"] for r in measurements if r["resolved"]]
                wins = sum(r["faster"] for r in measurements if r["resolved"])
                if not valid:
                    tone, value = "#e6eded", ("Timer limit" if measurements else "Unmeasured")
                else:
                    lo, hi = min(valid), max(valid)
                    a, b = ratio_label(lo), ratio_label(hi)
                    value = (a if a == b else f"{a}–{b}") + "×"
                    tone = ("#bcdfd5" if hi <= .9 else "#e0f0e9" if hi < 1 else
                            "#e8eeed" if lo <= 1 else "#f6e8d9" if median(valid) < 2 else "#efd6c2")
                x = left+j*col
                d.add(Rect(x+2, y-13.2, col-4, 27, rx=3, ry=3,
                           fillColor=HexColor(tone), strokeColor=None))
                label(x+col/2, y+3.0, value, 10.4, True, anchor="middle")
                if valid:
                    outcome = (f"{wins}/4 faster" if len(valid) == 4 else
                               f"{wins}/{len(valid)} faster, {4-len(valid)} unresolved")
                    label(x+col/2, y-7.7, outcome, 8.2, color=MUTED, anchor="middle")
            y -= 30
        y -= 4
    label(10, 43, "Each cell spans two inputs measured in two processes. Each of the four ratios uses medians of three timed rounds.", 9.3, color=MUTED)
    label(10, 27, "Equal time is 1.00×. A ratio of 0.90 equals 10% less time. The primary test also requires every paired round to win.", 9.3, color=MUTED)
    label(10, 11, "Record controls return all 100 bytes per record. The full 10M PBBS inputs were checked outside the timers.", 9.0, color=MUTED)
    return d


def save_svg(records, path):
    svg = minidom.parseString(renderSVG.drawToString(chart(records)))
    root = svg.documentElement
    root.setAttribute("width", str(W * 2))
    root.setAttribute("height", str(H * 2))
    root.setAttribute("role", "img")
    root.setAttribute("aria-labelledby", "comparison-title comparison-description")
    for tag, ident, content in (
        ("title", "comparison-title", "C# Exact Slot Sort compared with the fastest independent sort"),
        ("desc", "comparison-description", "Ten workload rows and three .NET compilation modes. Each cell gives the range of four candidate-to-control time ratios and how often the candidate was faster. Ratios below one favor Exact Slot Sort.")
    ):
        element = svg.createElementNS(root.namespaceURI, tag)
        element.setAttribute("id", ident)
        element.appendChild(svg.createTextNode(content))
        root.insertBefore(element, root.firstChild)
    path.write_bytes(svg.toxml(encoding="utf-8"))


def names(method):
    return {"native-pbbs-parallel1": "PBBS parallel, 1 thread", "native-pbbs-serial": "PBBS serial",
            "native-vqsort": "Highway VQSort", "native-std": "libc++ std::sort",
            "count4n": "Bounded counting", "gcd-count": "GCD counting", "gcd-bitmap": "GCD bitmap",
            "array-sort": "Array.Sort", "span-sort": "Span.Sort", "radix8": "8-bit radix",
            "radix11": "11-bit radix", "sibling-one-spill": "One-Spill Sort"}.get(method, method)


def paper_page(c, algo):
    """Append two pages to an existing ReportLab canvas positioned at the next page."""
    from paper_style import header, footer, para, section, text, right, rule, source
    study = Path(algo) / "csharp/benchmarks"
    records, decision = read_study(study)
    y = header(c, "Language study / C#", "Exact Slot Sort on .NET")
    pub_wins, pub_total = section_outcomes(records, GROUPS[0][1])
    synth_wins, synth_total = section_outcomes(records, GROUPS[1][1])
    y = para(c, 54, y, 504, f"Exact Slot Sort was faster in {pub_wins} of {pub_total} resolved comparisons on public benchmark inputs and {synth_wins} of {synth_total} on constructed inputs. These counts repeat the same fixtures in two fresh processes per runtime on one Apple M1 Pro. Each comparison uses the fastest independent control for that input and process.") - 12
    vector = chart(records)
    scale = 504 / W
    y -= H*scale
    c.saveState()
    c.translate(54, y)
    c.scale(scale, scale)
    renderPDF.draw(vector, c, 0, 0)
    c.restoreState()
    y -= 20
    y = section(c, y, "Comparisons and timing", "Thirteen independent key controls include .NET comparison sorts, managed radix and bounded-distribution methods, Highway VQSort, libc++ and two official PBBS radix implementations using one thread. The separate all-method sensitivity includes the One-Spill sibling. Each timed call includes allocation, fallback, native pinning and copyback where applicable. Input cloning and full-output checking are outside the call timer.", 504)
    source(c,54,y,"Preregistered workloads, all comparator timings and individual paired ratios", WEB+"/csharp/benchmarks")
    if y < 52:
        raise ValueError("C# comparison page overlaps the footer")
    footer(c, TITLE, c.getPageNumber())

    y = header(c, "Primary result / C#", "The public benchmark and the proof")
    primary = primary_rows(records)
    passed = sum(r["margin_pass"] for _, _, r in primary)
    result = "met" if decision["primary_pass"] else "missed"
    y = section(c, y, "PBBS uniform keys under the .NET 10 JIT",
                f"The package {result} the prespecified performance rule. {passed} of 4 fixture/process comparisons met both requirements of at least 10% lower median time and a strict win in each of three resolved rounds. Both inputs contain one million keys. The second is a disjoint window at positions 8,000,000 through 8,999,999 of the official ten-million-key generator stream.", 504)
    text(c,54,y,"Input / worker",8.5,"Helvetica-Bold")
    for x,title in ((215,"Candidate (ms)"),(279,"Best (ms)"),(330,"Ratio"),(389,"Rounds won")):
        right(c,x,y,title,8.5,"Helvetica-Bold")
    text(c,403,y,"Fastest comparator",8.5,"Helvetica-Bold")
    rule(c,y-5)
    for label, worker, r in primary:
        y -= 19
        text(c,54,y,label+" / "+worker,9.6)
        right(c,215,y,f"{r['candidate_ns']/1e6:,.3f}",9.6)
        right(c,279,y,f"{r['fastest_ns']/1e6:,.3f}",9.6)
        right(c,330,y,(f"{r['ratio']:.3f}×" if r['resolved'] else "Timer limit"),9.3)
        right(c,389,y,f"{r['round_wins']}/3",9.6)
        text(c,403,y,names(r["fastest"]),8.8)
    y -= 28
    public_ids = {i for _, _, ids in GROUPS[0][1] for i in ids}
    fallback = {i for i in public_ids if all(r["route"].endswith("Fallback")
                for (m, fid, w), r in records.items() if fid == i)}
    jitter = next(f for f in GROUPS[1][1] if f[0] == "Aligned slot jitter")
    progression = next(f for f in GROUPS[1][1] if f[0] == "Shuffled progression")
    jw, jt = section_outcomes(records, [jitter])
    pw, pt = section_outcomes(records, [progression])
    y = section(c, y, "When placement helped",
                f"The candidate took its sorting fallback on {len(fallback)} of the {len(public_ids)} distinct public fixtures. It beat its fastest competitor in {jw} of {jt} comparisons on aligned slot jitter, where its rivals were ordinary or GCD-compressed bitmaps. Shuffled progressions also filled every predicted slot, yet the candidate won {pw} of {pt} comparisons. Successful placement alone did not predict a faster sort.", 504)
    y = section(c, y, "What transfers between workloads",
                "PBBS supplies uniform and exponential key distributions. NASA IS supplies class S and W keys from iterations 1 and 10, which share most records. The timed operation here sorts every key. For Sort Benchmark the surrogate-key adapter resolves ties on all ten key bytes and copies back every 100-byte record. Direct record comparison and indexed byte radix also compete. These are in-memory runs on a single machine.", 504)
    y = section(c, y, "Verified algorithm and tested implementation",
                "Lean proves that the reference sort returns an ordered permutation and models the unsigned fit and shift used for slot placement. The C# port uses runtime array operations and a .NET sorting fallback. Complete comparisons with independent fixture outputs test its compiled behavior. The Lean artifact does not verify the CLR, AOT compiler or native comparison libraries.", 504)
    y = section(c, y, "Survey overlap after adding C# source",
                "Among 14,099 respondents to Stack Exchange Inc.'s 2026 Stack Overflow survey language question, 428 additional people reported C# and none of the eight previously implemented languages. The union rises from 12,973 to 13,401 respondents (95.05%). It measures overlap with the catalog's source languages. The optional survey question provides no estimate of package adoption or demand for unsigned sorting in the wider population.", 504)
    source(c,54,y,"Survey counts and source attribution (ODbL 1.0 and DbCL 1.0)", WEB+"/python/release/language-roster")
    y -= 16
    source(c,54,y,"Exact Slot Sort reference proof and implementation study", WEB)
    if y < 52:
        raise ValueError("C# primary-results page overlaps the footer")
    footer(c,TITLE,c.getPageNumber())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=HERE)
    parser.add_argument("--output", type=Path, default=HERE/"comparison.svg")
    args = parser.parse_args()
    data, _ = read_study(args.study)
    save_svg(data, args.output)
