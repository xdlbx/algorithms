"""Write the scoped research paper and comparison graphic from paired evidence."""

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


def plot(panels):
    result = Drawing(504, 211)
    result.add(Rect(0, 0, 504, 211, fillColor=GREY, strokeColor=None))
    result.add(String(20, 189, "Elapsed time relative to the fastest measured control",
                      fontName="Helvetica-Bold", fontSize=12, fillColor=INK))
    result.add(String(20, 172, "Paired medians for each hour, with both upstream adapters included",
                      fontSize=9, fillColor=MUTED))
    for step in range(4):
        y = 55 + 32 * step
        result.add(Line(50, y, 477, y, strokeColor=TEAL if step == 3 else LIGHT))
        result.add(String(44, y - 3, f"{(step + 7) / 10:g}x", textAnchor="end", fontSize=8, fillColor=MUTED))
    for panel, (label, rows) in enumerate(panels):
        first = 65 + 218 * panel
        result.add(String(first + 90, 26, label, textAnchor="middle", fontSize=8, fillColor=MUTED))
        for row in rows:
            x = first + 25 * (int(row["day"]) - 1)
            ratio = float(row["median_ratio"])
            assert 0.7 <= ratio <= 1
            y = 55 + 320 * (ratio - 0.7)
            if row["worker"] == "A":
                result.add(String(x, 42, row["day"], textAnchor="middle", fontSize=8, fillColor=MUTED))
                result.add(Circle(x - 3, y, 2.5, fillColor=INK, strokeColor=None))
            else:
                result.add(Rect(x + 1, y - 2, 4, 4, fillColor=ORANGE, strokeColor=None))
    result.add(Circle(109, 15, 3, fillColor=INK, strokeColor=None))
    result.add(String(118, 12, "Worker A", fontSize=8, fillColor=MUTED))
    result.add(Rect(178, 12.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    result.add(String(189, 12, "Worker B", fontSize=8, fillColor=MUTED))
    result.add(String(263, 12, "Day of month, 00:00 UTC", fontSize=8, fillColor=MUTED))
    return result


def main():
    panels = []
    for label, slug in (("January upstream challenge", "january-challenge"),
                        ("July confirmation", "july-confirmation")):
        with (HERE / f"results/{slug}/summary.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 16
        panels.append((label, rows))
    chart = plot(panels)
    renderSVG.drawToFile(chart, str(HERE / "comparison.svg"))
    c = Canvas(str(STUDY / "Cap-and-Select.pdf"), pagesize=(612, 792), invariant=1)
    c.setTitle("Cap and Select - discovery and confirmation on Wikimedia page counts")
    c.setAuthor("Algorithms Research")
    y = header(c, "Selection / Confirmation", TITLE, "Exact percentiles of hourly Wikipedia page counts")
    right(c, 558, 742, "SPEED  /  TAGGED RELEASE PENDING", 8.4, "Helvetica-Bold", ORANGE)
    y = section(c, y, "What problem does this solve?",
                "An analyst needs exact cutoffs for the distribution of hourly views across pages. These cutoffs can distinguish typical observed traffic from the high end without requiring all page titles to be sorted.")
    y = section(c, y, "Worked example",
                "For observed counts 1, 1, 2, 4 and 20, the rank floor(p times (n minus 1)) gives a median of 2 and a 90th percentile of 4.")
    y = section(c, y, "Verified result",
                "The unchanged striped kernel used 16.2% and 16.3% less time at the paired medians on held-out July hours, winning every hour in both workers on Apple M1 Pro. The installed wheel retained a 16.1% saving on those inputs and passed six native consumer tests. The final tagged release remains pending.")
    renderPDF.draw(chart, c, 54, y - chart.height)
    source(c, 54, y - 232, "Raw timings, source and reproduction", BASE + "/python/benchmarks")
    footer(c, TITLE, 1)
    y = header(c, "Paired comparison", "Cost, scope and experiment")
    y = section(c, y, "Exact capped selection",
                "Count values 0 through 255 and assign the rest to a spill bin. Reduce four private count tables. Return each rank that falls in those bins. For higher ranks, collect the original tail values and subtract the ordinary-bin count before exact selection.")
    y = section(c, y, "Controls and timing",
                "Each arm used eight archived hours, two fresh Python processes and nine randomized paired rounds at five complete calls apiece. The final control set includes original Zstandard histograms over packed bytes, with exact spill counts and the cost of packing, plus single-table, partition, radix, sort and fitted histogram controls. Every output matched full sort.")
    y = section(c, y, "Why the screen passed",
                "The original 74% January lead fell to 16.8%-16.9% with the upstream adapters. All selected values were at most 124, so tail selection was unnecessary on all 16 hours. Held-out hourly medians saved 13.6%-17.6% across workers. The sample covers midnight UTC at one site and the workers share the same fixtures. The spread is descriptive.")
    y = section(c, y, "Proof and checks",
                "Lean verifies lane reduction, exact histogram selection, tail-rank adjustment and every bin of the upstream saturation correction. Executable tests checked 952 fixtures across nine implementations and added 40 adapter boundary comparisons. Package correctness passed on Linux, Windows and macOS, each on x64 and Arm64. Speed on other machines and traffic distributions remains open.")
    for label, url in [
        ("Wikimedia hourly pageviews and usage terms", "https://dumps.wikimedia.org/other/pageviews/readme.html"),
        ("Zstandard four-table histogram", "https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c"),
        ("Frozen protocol", BASE.replace("/main/", "/6aa35ec/") + "/python/benchmarks/PROTOCOL.md"),
        ("Upstream and confirmation plan", BASE.replace("/main/", "/6596da7/") + "/python/benchmarks/CHALLENGE.md"),
        ("Lean proof", BASE + "/CapAndSelect.lean"),
        ("Native wheel checks and installed-call timings", BASE + "/python/benchmarks/PACKAGE.md"),
    ]:
        source(c, 54, y, label, url)
        y -= 14
    assert y > 48
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
