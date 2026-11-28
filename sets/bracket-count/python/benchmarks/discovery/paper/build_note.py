"""Build the three-page pilot note. Run with Python and ReportLab from any directory.

From the repo root:
  python3 sets/bracket-count/python/benchmarks/discovery/paper/build_note.py
"""
from pathlib import Path
from collections import Counter
import argparse
import csv
import json
import sys

from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
DISCOVERY = HERE.parent
LEAF = DISCOVERY.parents[2]
ROOT = LEAF.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, ORANGE, TEAL, footer, header, para, right, rule, source, text

REPO = "https://github.com/xdlbx/algorithms/blob/"
PLAN = REPO + "1989927694299165f38351425a354a0cd2bcfe0e/sets/bracket-count/python/benchmarks/discovery/PLAN.md"
STUDY = REPO + "7fc156bf287f2bb5a3e464c5a87c5e0e3ef17cd0/sets/bracket-count/python/benchmarks/discovery/"
DATA = "https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2"
PROOF = REPO + "main/sets/bracket-count/BracketCount.lean"
TITLE = "Bracket Count"


def records(name):
    with (DISCOVERY / "results" / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table(c, y, widths, titles, rows):
    """Left-align labels, right-align comparable numerical columns."""
    left = 54
    c.setFillColor(GREY)
    c.rect(left, y - 7, sum(widths), 21, stroke=0, fill=1)
    for i, label in enumerate(titles):
        end = left + widths[i]
        if i == 0:
            text(c, left + 6, y, label, 8.8, "Helvetica-Bold")
        else:
            right(c, end - 6, y, label, 8.8, "Helvetica-Bold")
        left = end
    for values in rows:
        y -= 22
        x = 54
        for i, value in enumerate(values):
            if i == 0:
                text(c, x + 6, y, value, 10)
            else:
                right(c, x + widths[i] - 6, y, value, 10)
            x += widths[i]
        rule(c, y - 7)
    return y - 20


def group_plot(c, y, groups):
    """Linear time ratios, unity line, paired points for each fixed group."""
    left, right_edge = 106, 531
    top, bottom = y - 16, y - 108
    ratios = [float(g["median_ratio"]) for g in groups]
    assert len(ratios) == 16 and all(0 < v < 2.5 for v in ratios)
    def height(v):
        return bottom + v * (top - bottom) / 2.5
    for v in (0, 0.5, 1, 1.5, 2, 2.5):
        py = height(v)
        rule(c, py, left - 9, right_edge + 8, TEAL if v == 1 else LIGHT)
        right(c, left - 16, py - 3, f"{v:g}×", 8, color=TEAL if v == 1 else MUTED)
    for i in range(1, 9):
        x = left + (i - 1) * (right_edge - left) / 7
        text(c, x - 2, bottom - 15, str(i), 8, color=MUTED)
        adjacent = sorted((g for g in groups if int(g["group"]) == i), key=lambda g: g["worker"])
        a, b = (height(float(g["median_ratio"])) for g in adjacent)
        c.setStrokeColor(MUTED)
        c.line(x - 3, a, x + 3, b)
        c.setFillColor(INK); c.circle(x - 3, a, 3, stroke=0, fill=1)
        c.setFillColor(ORANGE); c.rect(x + 0.5, b - 2.5, 5, 5, stroke=0, fill=1)
    text(c, 54, bottom - 31, "Adjacent filename group", 8.4, color=MUTED)
    c.setFillColor(INK); c.circle(323, bottom - 28, 2.8, stroke=0, fill=1)
    text(c, 330, bottom - 31, "Worker A", 8.4, color=MUTED)
    c.setFillColor(ORANGE); c.rect(397, bottom - 30.5, 5, 5, stroke=0, fill=1)
    text(c, 410, bottom - 31, "Worker B", 8.4, color=MUTED)
    return bottom - 46


def build(output):
    summary = sorted(records("summary"), key=lambda r: r["worker"])
    groups = records("groups")
    methods = {(row["worker"], row["method"]): row for row in records("methods")}
    fixtures = records("fixtures")
    routes = Counter(f["route"] for f in fixtures)
    dense = [f for f in fixtures if f["route"].startswith("dense_")]
    assert all(min(int(f["left_n"]), int(f["right_n"])) == 1 and int(f["expected"]) == 1 for f in dense)
    assert [r["worker"] for r in summary] == ["A", "B"] and all(r["screen_pass"] == "0" for r in summary)
    env = json.loads((DISCOVERY / "results/environment.json").read_text())
    measured = [json.loads(r["fastest_counts"])["vector4"] for r in summary]
    def ratios(method, precision=2):
        return " and ".join(f"{float(methods[worker, method]['median_candidate_over_method']):.{precision}f}×"
                            for worker in ("A", "B"))

    c = Canvas(str(output), pagesize=(612, 792), invariant=True)
    c.setTitle("Bracket Count: a density certificate for posting-list intersections")
    c.setSubject("A Lean-checked dispatch model and a closed census-income discovery pilot")
    c.setAuthor("xdlbx/algorithms")
    y = header(c, "Set intersections  /  discovery note", "Bracket Count",
               "Can contiguous runs speed up one-shot posting-list intersection counts?")
    right(c, 558, 742, "CLOSED PILOT", 8.4, "Helvetica-Bold", ORANGE)
    text(c, 54, y, "What problem does this solve?", 13, "Helvetica-Bold")
    y = para(c, 54, y - 10, 504, "A catalog search can show how many products are both in stock and available for delivery. "
             "Each filter supplies sorted, distinct IDs. Counting their shared IDs avoids building the result list. "
             "The study pairs recorded census index sets to simulate such queries. They are not customer searches.",
             10.8, 14.0) - 14
    y = para(c, 54, y, 504, f"Among {len(fixtures)} adjacent census-income posting-list pairs, the density "
             f"certificate fired on {len(dense)} pairs. Both hits were singletons. The candidate took "
             f"{float(summary[0]['median_ratio']):.2f}× and {float(summary[1]['median_ratio']):.2f}× "
             "the fastest one-shot alternative’s time at the paired medians. The planned weather "
             "confirmation remained unopened.", 11.7, 14.8) - 18
    text(c, 54, y, "Two fresh Python workers on one Apple M1 Pro", 13, "Helvetica-Bold")
    y = table(c, y - 24, [61, 98, 102, 79, 84, 80],
              ["Worker", "Candidate (µs)", "Fastest rival (µs)", "Paired ratio", "Pairs won", "Groups won"],
              [[r["worker"], f"{float(r['median_candidate_ns'])/1000:.2f}", f"{float(r['median_fastest_ns'])/1000:.2f}",
                f"{float(r['median_ratio']):.3f}×", f"{r['wins']}/{r['pairs']}", f"{r['groups_won']}/8"] for r in summary])
    y = para(c, 54, y, 504, "The times are separate medians over pairs. The ratio is the median after "
             "dividing each candidate time by its own fastest rival on the same pair. A ratio below "
             "one favors Bracket Count.", 9.4, 12.6, "Helvetica", MUTED) - 24
    text(c, 54, y, "Every filename group favored the controls", 13, "Helvetica-Bold")
    y = group_plot(c, y - 6, groups)
    y = para(c, 54, y, 504, "The frozen rule required an overall ratio of at most 0.90 in each worker, "
             "and a ratio below one in all eight groups in both workers. Groups overlap through shared "
             "operands at their boundaries. The two workers used the same archive and hardware.") - 19
    y = para(c, 54, y, 504, f"A four-lane NEON intersection was the fastest of ten one-shot controls on "
             f"{measured[0]} and {measured[1]} pairs. Against scalar merge alone, Bracket Count’s paired "
             f"time ratios were {ratios('merge')}. For this one-shot workload, use the vector kernel as a starting point.")
    y = para(c, 54, y - 8, 504, "The study paired all 200 numbered inputs with their next neighbor where present. Timings include any index construction or conversion from packed arrays. Input parsing and sortedness checks precede the query.", 9.4, 12.5)
    assert y > 69, y
    source(c, 54, 56, "Preregistration", PLAN)
    source(c, 154, 56, "Group results", STUDY + "results/groups.csv")
    source(c, 250, 56, "All ten one-shot controls", STUDY + "results/methods.csv")
    source(c, 399, 56, "Upstream dataset and revision", DATA)
    footer(c, TITLE, 1)

    y = header(c, "Set intersections  /  certificate and reproducibility",
               "What the shortcut proves")
    y = para(c, 54, y, 504, "Take a nonempty slice of distinct, strictly increasing unsigned keys. Its "
             "first and last keys enclose exactly last − first + 1 possible integers. If the length "
             "equals that number, every integer between the endpoints occurs exactly once. A "
             "bound search at each end of the other slice gives the number of shared keys.")
    y -= 14
    c.setFillColor(GREY); c.roundRect(54, y - 44, 504, 44, 3, fill=1, stroke=0)
    text(c, 65, y - 16, "A dense slice [7, 8, 9] intersects [4, 7, 9, 14] in two keys.", 10.5, "Helvetica-Bold")
    text(c, 65, y - 33, "Clipping the second slice to the closed interval [7, 9] leaves [7, 9].", 10)
    y -= 62
    y = para(c, 54, y, 504, "Lean 4.36.0 proves that an ordered list filling its interval is the "
             "consecutive list starting at its first key, and that the filtered intersection count "
             "equals the other list’s clipped length. For set cardinality the other input must also "
             "be duplicate-free. Empty lists give zero. The proof covers the largest unsigned 32-bit "
             "key and shows that the interval size fits in an unsigned 64-bit count.") - 16
    y = para(c, 54, y, 504, "The full dispatch model also proves clipping, both density branches and "
             "both fallback counts. Page 3 follows those steps through the native implementation. All "
             f"{env['correctness']['comparisons']:,} pre-timing differential comparisons passed, and each "
             "measured call matched a Python-set oracle.") - 23
    text(c, 54, y, "Input representation determines the useful comparison", 13, "Helvetica-Bold")
    y -= 10
    y = para(c, 54, y, 504, f"Both inputs were packed Python uint32 arrays, already sorted and distinct. "
             f"On {routes['fallback']} of {len(fixtures)} pairs the candidate used its merge/gallop fallback. Another "
             f"{routes['clipped_empty']} clipped to empty. Removing the density test yielded paired "
             f"candidate/control ratios of {ratios('clip-dispatch', 4)}.") - 10
    y = para(c, 54, y, 504, f"Building two Roaring bitmaps and querying them inside each call gave "
             f"Bracket Count time ratios of {ratios('pyroaring-build')}. With bitmaps already built "
             f"the ratios were {ratios('pyroaring-prepared')}. Prepared PyRoaring won 198 of 199 pairs "
             "in each worker. Repeated indexed queries have a different setup cost.") - 22
    text(c, 54, y, "Replay the discovery", 13, "Helvetica-Bold")
    y = para(c, 54, y - 9, 504, "Two serial CPython 3.12.13 processes ran three shuffled rounds on battery "
             "power, with no cache flush. Each adjacent pair shares an operand with the next. From the "
             "discovery directory, recompute the published tables from both archived worker logs.") - 17
    text(c, 54, y, "python3 analyze.py results --verify", 9.2, "Courier")
    y = para(c, 54, y - 12, 504, "To check the certificate from the algorithm folder, run the command below. "
             "The linked replay instructions give the corpus digest, build flags and package versions.", 10, 13)
    text(c, 54, y - 16, "lean +leanprover/lean4:v4.36.0 -DwarningAsError=true BracketCount.lean", 8.7, "Courier")
    assert y - 16 > 70, y
    source(c, 54, 56, "Lean certificate", PROOF)
    source(c, 151, 56, "C++ kernel", STUDY + "counts.cpp")
    source(c, 230, 56, "Replay instructions", STUDY + "README.md")
    source(c, 346, 56, "Routes and answers", STUDY + "results/fixtures.csv")
    source(c, 468, 56, "Environment", STUDY + "results/environment.json")
    footer(c, TITLE, 2)

    y = header(c, "Set intersections  /  formal refinement", "From native code to a checked result",
               "For every pair of strictly increasing input lists, the modeled dispatcher returns their intersection size.")
    text(c, 54, y, "Clipping preserves every common key", 13, "Helvetica-Bold")
    y = para(c, 54, y - 9, 504, "The native function returns zero for an empty input or disjoint endpoint "
             "ranges. Otherwise it clips both arrays to their shared endpoint interval. Every common key "
             "lies inside it. Lean proves that skipping a search at an already compatible endpoint and "
             "using both bounds searches return the same sequence of keys.") - 14
    y = para(c, 54, y, 504, "The lower rank counts entries strictly below the left bound. The upper rank "
             "counts entries at or below the right bound. Their difference equals the clipped length, "
             "even for repeated keys in a sorted operand. Using the inclusive upper rank also handles "
             "4,294,967,295 directly. The model checks the UInt32-to-UInt64 arithmetic used for density.") - 23
    text(c, 54, y, "Both fallback algorithms contribute proofs", 13, "Helvetica-Bold")
    y = para(c, 54, y - 9, 504, "The left-hand density check runs first, followed by the symmetric "
             "right-hand check. When neither applies, the native code compares the smaller length to "
             "one eighth of the larger using integer division. The scalar merge discards the lesser "
             "head, or counts a match and advances both heads. The galloping loop searches the larger "
             "operand’s remaining suffix and consumes a matched key once. Lean proves each loop’s "
             "count and combines all six routes in bracket_correct.") - 14
    y = para(c, 54, y, 504, "The galloping proof models the returned lower-bound suffix. Its exponential "
             "probe indices, the standard library’s binary searches, C++ pointer and span operations, "
             "compiler output and the Python call boundary receive experimental coverage. The model "
             "assumes sorted, distinct inputs. The archived benchmark checked that contract before timing.") - 23
    text(c, 54, y, "Executable check against the archived C++", 13, "Helvetica-Bold")
    y = para(c, 54, y - 9, 504, "The replay calls the public count and route entry points on 8,201 input "
             "pairs, including all subset pairs from six-key alphabets at both unsigned limits. It "
             "also crosses the 8:1 dispatch threshold with either operand shorter. Native and Lean "
             "routes matched on every input, all six routes occurred, and both counts agreed with "
             "a third oracle built from Python sets.") - 14
    y = para(c, 54, y, 504, "A deliberate change from upper_bound to lower_bound in a temporary copy "
             "gives a concrete failure. Inputs [2, 4] and [0, 4, 6] share the key 4. The native and "
             "Lean counts are one. The changed copy returns zero because it discards the shared right "
             "endpoint. Run the following from the discovery directory on an ARM64 or SSE2 Mac or Linux host.") - 18
    text(c, 54, y, "python3 paper/check_model.py", 9.2, "Courier")
    assert y > 78, y
    source(c, 54, 56, "Dispatch theorems", PROOF)
    source(c, 177, 56, "Frozen native code", STUDY + "counts.cpp")
    source(c, 298, 56, "Model / native replay",
           REPO + "main/sets/bracket-count/python/benchmarks/discovery/paper/check_model.py")
    footer(c, TITLE, 3)
    c.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=LEAF / "Bracket-Count.pdf")
    build(parser.parse_args().out)
