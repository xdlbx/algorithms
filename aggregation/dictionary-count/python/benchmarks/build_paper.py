"""Render the Dictionary Count discovery paper and chart from the paired results."""

import csv
import math
from pathlib import Path
import sys

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
ROOT = STUDY.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, ORANGE, TEAL, footer, header, right, section, source

TITLE = "Dictionary Count"
REPO = "https://github.com/xdlbx/algorithms"
BASE = REPO + "/tree/main/aggregation/dictionary-count"
BOUNDARIES = ("prepared", "raw")
GROUPS = {"cash": "Cash", "mixed": "Mixed methods", "except_cash": "All except cash"}


def load_results():
    with (HERE / "discovery/summary.csv").open(newline="") as stream:
        rows = {
            (row["worker"], row["boundary"], row["group"]): row
            for row in csv.DictReader(stream)
            if row["binding"] == "1"
        }
    workers = sorted({worker for worker, _, _ in rows})
    expected = {(worker, arm, group) for worker in workers for arm in BOUNDARIES
                for group in (*GROUPS, "all")}
    if len(workers) != 3 or set(rows) != expected:
        raise ValueError("Missing or unexpected binding comparison")
    return rows, workers



def diagnostic_ranges():
    with (HERE / "discovery/diagnostic-summary.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    encoding = [100 * float(row["median_ratio"]) for row in rows
                if row["method"] == "encode_only"]
    constant = [100 * (1 - float(row["median_ratio"])) for row in rows
                if row["method"] == "one_slot" and row["control"] == "vector"
                and row["slice"] == "tail"]
    if len(encoding) != 6 or len(constant) != 2:
        raise ValueError("Incomplete encoding or constant-column diagnostic")
    return f"{min(encoding):.1f}% to {max(encoding):.1f}%", f"{min(constant):.1f}% to {max(constant):.1f}%"


def chart(rows, workers):
    drawing = Drawing(504, 217)
    drawing.add(Rect(0, 0, drawing.width, drawing.height, fillColor=GREY, strokeColor=None))
    drawing.add(String(16, 197, "Adaptive call time relative to the binding control",
                       fontName="Helvetica-Bold", fontSize=12, fillColor=INK))
    drawing.add(String(16, 180, "One mark per fresh process. Left of 1x is faster.",
                       fontSize=9, fillColor=MUTED))
    ratios = [float(r["median_ratio"]) for (_, _, group), r in rows.items() if group != "all"]
    low = min(-0.25, math.log2(min(ratios)) - 0.12)
    high = max(0.25, math.log2(max(ratios)) + 0.12)

    def x(ratio):
        return 151 + 324 * (math.log2(ratio) - low) / (high - low)

    for tick in sorted({1.0, *(2.0 ** p for p in range(math.ceil(low), math.floor(high) + 1))}):
        px = x(tick)
        drawing.add(Line(px, 34, px, 161, strokeColor=TEAL if tick == 1 else LIGHT))
        drawing.add(String(px, 20, f"{tick:g}x", textAnchor="middle", fontSize=8, fillColor=MUTED))
    for arm_index, arm in enumerate(BOUNDARIES):
        for group_index, (group, label) in enumerate(GROUPS.items()):
            y = 151 - 20 * (arm_index * 3 + group_index)
            color = TEAL if arm == "prepared" else ORANGE
            drawing.add(String(16, y - 3, f"{arm.title()} / {label}", fontSize=9, fillColor=INK))
            for i, worker in enumerate(workers):
                ratio = float(rows[worker, arm, group]["median_ratio"])
                drawing.add(Circle(x(ratio), y + (i - 1) * 4.5, 2.1, fillColor=color, strokeColor=None))
    return drawing


def main():
    rows, workers = load_results()
    plot = chart(rows, workers)
    renderSVG.drawToFile(plot, str(HERE / "comparison.svg"))
    ranges = {}
    for arm in BOUNDARIES:
        pooled = [rows[worker, arm, "all"] for worker in workers]
        ratios = [float(row["median_ratio"]) for row in pooled]
        passed = sum(rows[worker, arm, group]["passed"] == "1"
                     for worker in workers for group in GROUPS)
        ranges[arm] = f"{min(ratios):.2f}x to {max(ratios):.2f}x pooled time, {passed}/9 group checks passed"
    if all(row["passed"] == "1" for row in rows.values()):
        raise ValueError("An all-pass result needs a separate confirmation and verdict")

    canvas = Canvas(str(STUDY / "Dictionary-Count.pdf"), pagesize=(612, 792), invariant=1)
    canvas.setTitle("Dictionary Count - count matches in nullable Arrow columns")
    canvas.setAuthor("Algorithms Research")
    y = header(canvas, "Aggregation / Discovery", TITLE, "Count matches in nullable Arrow columns")
    right(canvas, 558, 742, "SPEED  /  RESEARCH ONLY", 8.4, "Helvetica-Bold", ORANGE)
    y = section(canvas, y, "What problem does this solve?",
                "A payments analyst can count trips paid by any selected method. Arrow columns can "
                "store a small dictionary once and refer to its values with integer codes. A count-only "
                "query can evaluate membership on the dictionary and avoid producing a mask for every row.")
    y = section(canvas, y, "Worked example",
                "In [2, null, 1, 2], a query for payment code 2 returns 2. Null rows never contribute, "
                "and every valid matching row contributes exactly once.")
    y = section(canvas, y, "Verified result",
                f"Prepared dictionaries had {ranges['prepared']}. Raw columns had {ranges['raw']}. "
                "The frozen candidate missed the discovery gate on the January 2024 yellow-taxi input. "
                "The fixed native vector loop bound the pooled prepared comparisons, and direct native "
                "membership bound the pooled raw comparisons. July green-taxi confirmation remained sealed.")
    renderPDF.draw(plot, canvas, 54, y - plot.height)
    source(canvas, 54, y - plot.height - 19, "Paired rows, controls and reproduction", BASE + "/python/benchmarks")
    assert y - plot.height - 19 > 48
    footer(canvas, TITLE, 1)

    y = header(canvas, "Paired comparison", "Cost, scope and experiment")
    y = section(canvas, y, "Prepared and raw APIs",
                "The prepared call receives one Arrow dictionary array with signed int32 indices and "
                "signed int64 values. It tests each dictionary entry once, then counts code hits. The raw "
                "call starts from an Arrow int64 array and includes dictionary encoding. Both include "
                "membership setup, validity handling and returning a Python integer.")
    y = section(canvas, y, "Public workload and controls",
                "Three 65,536-row slices preserve Parquet file order. Each slice uses cash, mixed methods "
                "and all listed methods except cash. The three slices had no nulls. Controls include fixed scalar and ARM64 table loops, "
                "a positive-only specialization, value-level and code-level PyArrow, DuckDB filtered "
                "count and a decoded Python loop. A direct raw native control avoids dictionary encoding.")
    y = section(canvas, y, "Protocol",
                "Three fresh CPython 3.12.13 workers ran seven shuffled paired rounds on Apple M1 Pro. "
                "Every method agreed with an independent decoded oracle before timing. The binding "
                "control has the greatest paired candidate/control ratio. The gate requires less "
                "elapsed time in each group and worker, resolved beyond two clock ticks.")
    encoding, constant = diagnostic_ranges()
    y = section(canvas, y, "What drove the loss?",
                f"Dictionary encoding alone took {encoding} of the raw adaptive call at paired "
                f"medians. A one-entry shortcut used {constant} less time than the fixed table "
                "loop on the constant slice and lost on the nonconstant slices. Both diagnostics "
                "reused the January input.")
    y = section(canvas, y, "Proof and checks",
                "Lean checks the decoded membership specification, table counting and the specialization "
                "conditions under valid indices. Executable checks cover the Arrow adapter and native "
                "paths, including validity offsets. Arrow buffers, the compiled instructions and Python binding "
                "were checked separately from the Lean model. The timings come from the paired experiment.")
    for label, url in [
        ("NYC TLC trip records and payment definitions", "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"),
        ("Apache Arrow dictionary layout", "https://arrow.apache.org/docs/format/Columnar.html#dictionary-encoded-layout"),
        ("Ngom et al., Filter Representation in Vectorized Query Execution", "https://db.cs.cmu.edu/papers/2021/ngom-damon2021.pdf"),
        ("Preregistration and final control amendment", REPO + "/blob/6650690/aggregation/dictionary-count/python/benchmarks/PREREGISTRATION.md"),
        ("Constant-column and raw encoding diagnostics", BASE + "/python/benchmarks/DIAGNOSTIC.md"),
        ("Lean proof and refinement record", BASE),
    ]:
        source(canvas, 54, y, label, url)
        y -= 14
    assert y > 48
    footer(canvas, TITLE, 2)
    canvas.save()


if __name__ == "__main__":
    main()
