"""Write the discovery note and comparison graphic from paired evidence."""

import csv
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

BASE = "https://github.com/xdlbx/algorithms/tree/main/selection/cap-and-select"
TITLE = "Cap and Select"


def plot(rows):
    result = Drawing(504, 211)
    result.add(Rect(0, 0, 504, 211, fillColor=GREY, strokeColor=None))
    result.add(String(20, 189, "Elapsed time relative to the fastest measured control",
                      fontName="Helvetica-Bold", fontSize=12, fillColor=INK))
    result.add(String(20, 172, "Lower is faster. Each point is the median paired ratio for one hour.",
                      fontSize=9, fillColor=MUTED))
    for step in range(5):
        y = 51 + 25 * step
        result.add(Line(50, y, 477, y, strokeColor=TEAL if step == 4 else LIGHT))
        result.add(String(44, y - 3, f"{step / 4:g}x", textAnchor="end", fontSize=8, fillColor=MUTED))
    for row in rows:
        x = 77 + 53 * (int(row["day"]) - 1)
        y = 51 + 100 * float(row["median_ratio"])
        if row["worker"] == "A":
            result.add(String(x, 36, row["day"], textAnchor="middle", fontSize=8, fillColor=MUTED))
            result.add(Circle(x - 4, y, 3, fillColor=INK, strokeColor=None))
        else:
            result.add(Rect(x + 1, y - 2.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    result.add(Circle(109, 15, 3, fillColor=INK, strokeColor=None))
    result.add(String(118, 12, "Worker A", fontSize=8, fillColor=MUTED))
    result.add(Rect(178, 12.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    result.add(String(189, 12, "Worker B", fontSize=8, fillColor=MUTED))
    result.add(String(263, 12, "January 2025, 00:00 UTC", fontSize=8, fillColor=MUTED))
    return result


def main():
    with (HERE / "results/summary.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 16
    chart = plot(rows)
    renderSVG.drawToFile(chart, str(HERE / "comparison.svg"))
    c = Canvas(str(STUDY / "Cap-and-Select.pdf"), pagesize=(612, 792), invariant=1)
    c.setTitle("Cap and Select - discovery on Wikimedia page counts")
    c.setAuthor("Algorithms Research")
    y = header(c, "Selection / Discovery", TITLE, "Exact percentiles of hourly Wikipedia page counts")
    right(c, 558, 742, "SPEED  /  CONFIRMATION PENDING", 8.4, "Helvetica-Bold", ORANGE)
    y = section(c, y, "What problem does this solve?",
                "An analyst needs exact cutoffs for the distribution of hourly views across pages. These cutoffs can distinguish typical observed traffic from the high end without requiring all page titles to be sorted.")
    y = section(c, y, "Worked example",
                "For observed counts 1, 1, 2, 4 and 20, the rank floor(p times (n minus 1)) gives a median of 2 and a 90th percentile of 4.")
    y = section(c, y, "Verified result",
                "The striped kernel took 0.266x and 0.264x the fastest measured control's time at the paired medians across two workers, winning all eight hours in each. This is a discovery lead. The same-contract upstream histogram challenge and independent July confirmation are pending.")
    renderPDF.draw(chart, c, 54, y - chart.height)
    source(c, 54, y - 232, "Raw timings, source and reproduction", BASE + "/python/benchmarks")
    footer(c, TITLE, 1)
    y = header(c, "Paired comparison", "Cost, scope and experiment")
    y = section(c, y, "Exact capped selection",
                "Count values 0 through 255 and assign the rest to a spill bin. Reduce four private count tables. Return each rank that falls in those bins. For higher ranks, collect the original tail values and subtract the ordinary-bin count before exact selection.")
    y = section(c, y, "Controls and timing",
                "Two Python processes on Apple M1 Pro ran nine randomized paired rounds on each of eight independently archived hourly arrays, using roughly one million counts per array. Controls included a matched single-table kernel, C++ nth_element and MSD radix, NumPy multi-rank partition, full sort and a fitted histogram. Every output matched full sort.")
    y = section(c, y, "Why the screen passed",
                "Every selected value was at most 124. The native path returned all four results without a tail copy on all eight hours. Four private count tables reduce updates to the same dependent counter on duplicate-heavy data. Zstandard already uses four intermediate histograms for byte counts. The measured result motivates a challenge using that upstream kernel with uint32 conversion, spill recovery and tail selection included.")
    y = section(c, y, "Proof and checks",
                "Lean verifies lane reduction, exact histogram selection and tail-rank adjustment against a full sort. Executable tests on 952 fixtures exercised the Python and C++ entry points. Neither proof nor discovery establishes performance on other runtimes, machines, distributions or dates.")
    for label, url in [
        ("Wikimedia hourly pageviews and usage terms", "https://dumps.wikimedia.org/other/pageviews/readme.html"),
        ("Zstandard four-table histogram", "https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c"),
        ("Frozen protocol", BASE.replace("/main/", "/6aa35ec/") + "/python/benchmarks/PROTOCOL.md"),
        ("Lean proof", BASE + "/CapAndSelect.lean"),
    ]:
        source(c, 54, y, label, url)
        y -= 14
    assert y > 48
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
