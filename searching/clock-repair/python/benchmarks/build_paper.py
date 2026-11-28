"""Build the Clock Repair discovery paper and paired comparison graphic."""

from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import sys

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
LEAF = HERE.parents[1]
ROOT = LEAF.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, ORANGE, TEAL, footer, header, right, section, source

TITLE = "Clock Repair"
BASE = "https://github.com/xdlbx/algorithms/tree/main/searching/clock-repair"
CONTROLS = {"merge_point", "merge_group", "numpy", "pandas", "polars", "python"}


def read(name):
    with (HERE / "results" / name).open() as stream:
        return list(csv.DictReader(stream))


def worker_median(worker):
    rounds = defaultdict(dict)
    for row in read(worker + ".csv"):
        rounds[row["month"], row["round"]][row["method"]] = float(row["elapsed_ns"])
    return median(r["clock_group"] / min(r[name] for name in CONTROLS) for r in rounds.values())


def plot(rows):
    drawing = Drawing(504, 217)
    drawing.add(Rect(0, 0, 504, 217, fillColor=GREY, strokeColor=None))
    drawing.add(String(19, 195, "Grouped Clock Repair relative to the fastest control",
                       fontName="Helvetica-Bold", fontSize=12, fillColor=INK))
    drawing.add(String(19, 178, "One point per Python worker and NOAA month",
                       fontSize=9, fillColor=MUTED))
    def y(ratio):
        return 52 + (ratio - 0.5) * 56
    for tick in (0.5, 1, 1.5, 2, 2.5):
        color = TEAL if tick == 1 else LIGHT
        drawing.add(Line(49, y(tick), 480, y(tick), strokeColor=color))
        drawing.add(String(42, y(tick) - 2, f"{tick:g}x", textAnchor="end", fontSize=8, fillColor=MUTED))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]
    for row in rows:
        month = int(row["month"]) - 1
        x = 74 + month * 54
        pos = y(float(row["clock_group_ratio"]))
        if row["worker"] == "A":
            drawing.add(String(x, 37, months[month], textAnchor="middle", fontSize=8, fillColor=MUTED))
            drawing.add(Circle(x-4, pos, 3, fillColor=INK, strokeColor=None))
        else:
            drawing.add(Rect(x+1, pos-2.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    drawing.add(Circle(118, 16, 3, fillColor=INK, strokeColor=None))
    drawing.add(String(126, 13, "Worker A", fontSize=8, fillColor=MUTED))
    drawing.add(Rect(188, 13.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    drawing.add(String(199, 13, "Worker B", fontSize=8, fillColor=MUTED))
    drawing.add(String(276, 13, "BUZM3 discovery, 2023", fontSize=8, fillColor=MUTED))
    return drawing


def main():
    rows = read("summary.csv")
    ratio_a, ratio_b = (worker_median(w) for w in ("A", "B"))
    a = [r for r in rows if r["worker"] == "A"]
    n = sum(int(r["queries"]) for r in a)
    fallbacks = sum(int(r["binary"]) for r in a)
    grouped = [median(float(r["clock_group_over_clock_point"]) for r in rows if r["worker"] == w) for w in ("A", "B")]
    drawing = plot(rows)
    renderSVG.drawToFile(drawing, str(HERE / "comparison.svg"))
    c = Canvas(str(LEAF / "Clock-Repair.pdf"), pagesize=(612, 792), invariant=1)
    c.setTitle("Clock Repair - a discovery study of backward time alignment")
    c.setAuthor("Algorithms Research")
    y = header(c, "Searching / Discovery", TITLE, "Predicting predecessors in station time series")
    right(c, 558, 742, "SPEED  /  RESEARCH ONLY", 8.4, "Helvetica-Bold", ORANGE)
    y = section(c, y, "What problem does this solve?",
                "A weather analyst needs the conditions available when each wind sample was taken. A backward join finds the latest station report at or before the sample and discards stale reports.")
    y = section(c, y, "Worked example",
                "Reports at 10:00 and 11:00 give a 10:00 match for a 10:45 sample. A 12:05 sample is unmatched under an inclusive one-hour tolerance. The last row wins if two reports have the same timestamp.")
    y = section(c, y, "Verified result",
                f"Grouped Clock Repair took {ratio_a:.2f}x and {ratio_b:.2f}x the fastest applicable control's time at the paired medians across two workers. It lost all eight NOAA station-months in both workers. A simple native linear merge led most often. The implementation remains research only.")
    renderPDF.draw(drawing, c, 54, y - drawing.height)
    source(c, 54, y - 238, "Public study and reproducible timings", BASE + "/python/benchmarks")
    footer(c, TITLE, 1)
    y = header(c, "Paired comparison", "Cost, scope and experiment")
    y = section(c, y, "Prediction and grouped refinement",
                "An hourly prediction guesses the source index. Two actual neighbors certify a hit, then a nearby repair or binary upper bound handles a miss. The grouped version reuses a valid predecessor before its real successor and emits fresh and stale runs. That same emission code is used in the grouped merge control.")
    y = section(c, y, "Public discovery",
                f"Two Python 3.12 workers on one Apple M1 Pro matched {n:,} continuous-wind rows to archived standard reports at BUZM3 from January through August 2023. All returned indices matched the scalar oracle. There were nine randomized paired rounds per month, each averaging twenty full array calls per method. The DESW1 confirmation months remained sealed.")
    y = section(c, y, "Measured costs",
                f"Grouped prediction took {grouped[0]:.2f}x and {grouped[1]:.2f}x the time of per-query prediction at the medians of monthly medians. Per-query prediction fell back on {fallbacks:,} of {n:,} queries. Native pointwise and grouped merges led every paired round. NumPy, pandas, Polars and pure Python merge also returned the same results.")
    y = section(c, y, "Proof and next research question",
                "Lean verifies the exact predecessor, unsigned subtraction for ordered int64 values and grouped emission on sorted queries. Seven executable implementations also agreed on edge cases and realistic arrays. A stream with about six queries per observation favors a sequential merge. A different experiment needs sparse queries over many unused observations and an independent galloping comparator.")
    for label, url in [
        ("NOAA wind data, BUZM3 2023", "https://www.ndbc.noaa.gov/data/historical/cwind/buzm3c2023.txt.gz"),
        ("NOAA standard reports, BUZM3 2023", "https://www.ndbc.noaa.gov/data/historical/stdmet/buzm3h2023.txt.gz"),
        ("Preregistered plan", BASE.replace("/main/", "/2326a8f/") + "/python/benchmarks/PROTOCOL.md"),
        ("Lean proof", BASE + "/ClockRepair.lean"),
    ]:
        source(c, 54, y, label, url)
        y -= 13
    assert y > 45
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
