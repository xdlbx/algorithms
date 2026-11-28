"""Render the recorded-event holding-window results in both interval reports."""

import csv
import io
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[4]
SHARED = ROOT / "sorting/exact-slot-sort/python/paper"
sys.path.insert(0, str(SHARED))
from paper_style import MUTED, TEAL, footer, header, para, source, text

DATA = ROOT / "intervals/phase-window-counter/python/benchmarks/public-workloads"
URL = "https://github.com/xdlbx/algorithms/tree/main/intervals/phase-window-counter/python/benchmarks/public-workloads"
LANGS = {"python": "Python", "ruby": "Ruby", "java": "Java", "rust": "Rust", "go": "Go"}
CASES = [
    ("meter", 60, 1),
    ("meter", 61, 1),
    ("meter", 300, 5),
    ("meter", 900, 6),
    ("quakes", 60, 1),
    ("quakes", 300, 1),
    ("quakes", 900, 2),
    ("quakes", 3600, 3),
]


def recorded():
    with (DATA / "results/summary.csv").open() as handle:
        return list(csv.DictReader(handle))


def truth(value):
    return value.lower() in ("true", "yes", "1")


def heatmap(c, leaf, y):
    data = {
        (r["source"], int(r["w"]), int(r["c"]), r["language"]): r
        for r in recorded()
        if r["algorithm"] == leaf.name
    }
    assert len(data) == len(LANGS) * len(CASES)
    xs = [235, 313, 391, 469, 547]
    text(c, 54, y, "Source  /  width  /  capacity", 8.6, "Helvetica-Bold", MUTED)
    for x, lang in zip(xs, LANGS.values()):
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(x - 10, y, lang)
    for src, width, cap in CASES:
        y -= 22
        if src == "quakes" and width == 60:
            y -= 4
        desc = "Household meter" if src == "meter" else "Earthquakes"
        text(c, 54, y, f"{desc}  /  {width}s  /  {cap}", 9)
        for x, lang in zip(xs, LANGS):
            r = data[src, width, cap, lang]
            valid = truth(r["timing_resolved"])
            save = 100 * (1 - float(r["confirmation_fraction"]))
            qualified = truth(r["external_pass"])
            label = f"{save:+,.0f}%" if abs(save) >= 0.5 else f"{save:+.2f}%"
            if not valid:
                label = "Timer limit"
            color = ("#b9e2d9" if qualified else "#e7f2ef") if save >= 0 else "#f6e5d7"
            c.setFillColor(HexColor(color if valid else "#eef0f0"))
            c.roundRect(x - 46, y - 4, 72, 16, 2.5, fill=1, stroke=0)
            c.setFillColor(HexColor("#1d3940"))
            c.setFont("Helvetica-Bold" if qualified else "Helvetica", 8.5)
            c.drawCentredString(x - 10, y, label)
    return y - 19


def paper(c, leaf, title):
    y = header(c, "Public application workloads", "Capacity queries on recorded events")
    y = (
        para(
            c,
            54,
            y,
            504,
            "Each query counts feasible integer-second grid offsets for 256 recorded events, a fixed bin width and a capacity. The inputs come from two independent public archives. We chose the eight capacity queries and the calendar holdouts before timing. This is an application benchmark for the counter API.",
            10.5,
            15,
        )
        - 20
    )
    y = heatmap(c, leaf, y)
    y = (
        para(
            c,
            54,
            y,
            504,
            "Cells show median percent time saved on six confirmation months versus the fastest same-language alternative in each month. A negative value means the candidate took longer. The release decision also uses the six discovery months, the timing resolution and replication checks. Timings are from one machine.",
            10.2,
            14,
        )
        - 13
    )
    y = (
        para(
            c,
            54,
            y,
            504,
            "Household meter. Select the first 256 valid observations of at least 3 kW in each of January through June of 2007 and of 2008. Keep chronological order and the original one-minute observation cadence.",
            10.2,
            14,
        )
        - 10
    )
    y = (
        para(
            c,
            54,
            y,
            504,
            "Earthquakes. Select the first 256 worldwide ComCat earthquakes of magnitude 2.5 or greater in each month of 2019. Use January through June for discovery and July through December for confirmation. Round origin times down to UTC seconds and retain duplicates.",
            10.2,
            14,
        )
        - 10
    )
    y = (
        para(
            c,
            54,
            y,
            504,
            "For every fixture, an independent oracle enumerates the possible offsets and checks actual bin occupancies. The comparator panel includes the other candidate and a direct early-decision control for impossible and unconstrained queries.",
            10.2,
            14,
        )
        - 14
    )
    source(
        c,
        54,
        y,
        "Public sources, calendar splits, exact counts, controls, all monthly timings and confirmation.",
        URL,
    )
    assert y > 51
    footer(c, title, c.getPageNumber())
    if leaf.name == "anchor-mask-counter":
        near_win_page(c, title)


def near_win_page(c, title):
    y = header(c, "Public workload follow-up", "When the Java lead repeated")
    y = (
        para(
            c,
            54,
            y,
            502,
            "The 61-second, capacity-one query on household meter events favored the warmed Java implementation on 11 of 12 original months. We held its settings fixed and tested twelve previously unmeasured monthly windows from 2009 and 2010. Every query used 256 events and all eleven competing methods. Two independently started, warmed JVMs ran the same new inputs.",
            10.7,
            15,
        )
        - 24
    )
    with (DATA / "results/summary.csv").open() as handle:
        original = next(
            r
            for r in csv.DictReader(handle)
            if r["algorithm"] == "anchor-mask-counter"
            and r["language"] == "java"
            and r["source"] == "meter"
            and r["w"] == "61"
            and r["c"] == "1"
        )
    with (DATA / "near-wins/results/summary.csv").open() as handle:
        extra = list(csv.DictReader(handle))
    rows = [
        (
            "2007 discovery",
            "Original",
            float(original["discovery_fraction"]),
            original["discovery_wins"],
        ),
        (
            "2008 confirmation",
            "Original",
            float(original["confirmation_fraction"]),
            original["confirmation_wins"],
        ),
    ]
    rows += [
        (
            r["year"] + " follow-up",
            "Worker " + r["worker"],
            float(r["median_fraction"]),
            r["wins"],
        )
        for r in extra
    ]
    for x, label in (
        (54, "January through June"),
        (205, "Java process"),
        (326, "Median time saved"),
        (465, "Winning months"),
    ):
        text(c, x, y, label, 9, "Helvetica-Bold", MUTED)
    for label, worker, fraction, wins in rows:
        y -= 23
        for x, value in (
            (54, label),
            (205, worker),
            (326, f"{100 * (1 - fraction):.1f}%"),
            (465, f"{wins} / 6"),
        ):
            text(c, x, y, value, 10.1)
    y = (
        para(
            c,
            54,
            y - 26,
            504,
            "The median advantage repeated in both new years. January 2009 was slower in both JVMs. The candidate took 1.37 times the fastest control time in the first process and 1.05 times in the second. Both returned the same exact answer of five valid offsets. January 2007 also lost in the original discovery panel. Those months explain the research-only decision under the predeclared consistency requirement.",
            10.4,
            15,
        )
        - 18
    )
    source(
        c,
        54,
        y,
        "Fixed follow-up protocol, fresh JVM observations and month-by-month ratios.",
        URL + "/near-wins",
    )
    footer(c, title, c.getPageNumber())


def readme_figures():
    import pypdfium2 as pdfium

    for leaf in (ROOT / "intervals").iterdir():
        if not (leaf / "python/paper/eligibility.json").is_file():
            continue
        stream = io.BytesIO()
        c = Canvas(stream, pagesize=(612, 315), invariant=1)
        title = (leaf / "README.md").read_text().splitlines()[0].removeprefix("# ")
        text(c, 54, 287, title + " on recorded events", 16, "Helvetica-Bold")
        text(
            c,
            54,
            268,
            "Median confirmation time saved against the fastest alternative. Positive values favor the candidate.",
            9,
            color=MUTED,
        )
        heatmap(c, leaf, 243)
        text(
            c,
            54,
            34,
            "Each cell uses six disjoint months. Width is in seconds. Capacity is the maximum number of events per bin.",
            8.3,
            color=MUTED,
        )
        c.showPage()
        c.save()
        doc = pdfium.PdfDocument(stream.getvalue())
        page = doc[0]
        page.render(scale=2.5).to_pil().convert("RGB").save(
            leaf / "python/paper/public-workloads.png"
        )
        page.close()
        doc.close()


if __name__ == "__main__":
    readme_figures()
