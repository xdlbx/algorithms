"""Render the 900-second Python study as a README PNG or a vector figure in the paper."""
import argparse
from collections import Counter
import csv
import math
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
MODES = (("pypy-jit", "PyPy, JIT on"), ("pypy-nojit", "PyPy, JIT off"), ("cpython", "CPython"))
COLUMNS = [(worker, stage) for stage in ("discovery", "confirmation") for worker in ("A", "B")]
SCOPES = ("python-source", "all")
FULL_SCOPES = (*SCOPES, "legacy-histogram", "independent")
WIDTH, HEIGHT = 600, 308
INK, MUTED, TEAL = "#17303a", "#4e656e", "#08786e"


def measurements(path):
    rows = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["scope"] not in FULL_SCOPES:
                continue
            key = row["mode"], row["worker"], row["stage"], row["scope"]
            if key in rows:
                raise ValueError(f"duplicate timing group {key}")
            row["dates"], row["wins"] = int(row["dates"]), int(row["wins"])
            if row["dates"] != 8 or not 0 <= row["wins"] <= row["dates"]:
                raise ValueError(f"unexpected date counts in {key}")
            resolved_dates = int(row["resolved"])
            if not 0 <= resolved_dates <= row["dates"]:
                raise ValueError(f"invalid resolved-date count in {key}")
            row["resolved"] = resolved_dates == row["dates"]
            if row["resolved"]:
                for field in ("median_ratio", "median_candidate_ns", "median_best_ns"):
                    row[field] = float(row[field])
                    if not math.isfinite(row[field]) or row[field] <= 0:
                        raise ValueError(f"invalid {field} in {key}")
            rows[key] = row
    expected = {(m, w, t, s) for m, _ in MODES for w, t in COLUMNS for s in FULL_SCOPES}
    if set(rows) != expected:
        raise ValueError(f"unexpected or missing groups: {set(rows) ^ expected}")
    return rows


def label(canvas, x, y, value, size=10, bold=False, color=INK, center=False):
    canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    canvas.setFillColor(HexColor(color))
    (canvas.drawCentredString if center else canvas.drawString)(x, y, value)


def draw(canvas, rows):
    left, step = 121, 117
    label(canvas, 9, 286, "Pure-Python Rank Raster on 900-second taxi bins", 17, True)
    label(canvas, 9, 269, "Candidate time / fastest comparator time on the same date. Smaller ratios favor Rank Raster.", 10, color=MUTED)
    for i, month in enumerate(("March 2019  /  discovery", "September 2019  /  confirmation")):
        x = left + 2 * i * step
        label(canvas, x + step, 249, month, 11, True, center=True)
        canvas.setStrokeColor(HexColor("#c5d4d5"))
        canvas.line(x + 4, 244, x + 2 * step - 4, 244)
    for j, (worker, _) in enumerate(COLUMNS):
        label(canvas, left + (j + .5) * step, 231, "Worker " + worker, 9, color=MUTED, center=True)
    for scope, group, title in zip(SCOPES, (0, 1), ("Python-source competitors", "All tested competitors")):
        top = 211 - 97 * group
        label(canvas, 9, top, title, 11, True, TEAL)
        for i, (mode, mode_label) in enumerate(MODES):
            y = top - 22 - 23 * i
            label(canvas, 12, y + 1, mode_label, 10)
            for j, (worker, stage) in enumerate(COLUMNS):
                row = rows[mode, worker, stage, scope]
                x = left + j * step
                if row["resolved"]:
                    ratio = row["median_ratio"]
                    color = ("#bcdfd5" if ratio <= .9 else "#e2f1eb" if ratio < 1 else
                             "#e8eded" if ratio == 1 else "#f7ecdf" if ratio < 2 else "#efd3bd")
                    caption = f"{ratio:.2f}x" if ratio < 100 else f"{ratio:,.1f}x"
                else:
                    color, caption = "#e8eded", "Timer limit"
                canvas.setFillColor(HexColor(color))
                canvas.roundRect(x + 2, y - 5, step - 4, 20, 3, stroke=0, fill=1)
                label(canvas, x + step * .33, y + 1, caption, 10.3, True, center=True)
                label(canvas, x + step * .77, y + 1, f"{row['wins']}/{row['dates']}", 9, color=MUTED, center=True)
    label(canvas, 9, 26, "Each cell reports the median paired ratio and the number of dates faster than every comparator in that scope.", 9.4, color=MUTED)
    label(canvas, 9, 11, "Equal time is 1.00x. A ratio of 0.90 means 10% less time. The release test uses a separate set of independent competitors.", 9.4, color=MUTED)


def png(path, rows):
    # The README and the paper share one set of vector figure coordinates.
    import pypdfium2 as pdfium
    stream = BytesIO()
    canvas = Canvas(stream, pagesize=(WIDTH, HEIGHT), invariant=1)
    draw(canvas, rows)
    canvas.save()
    with pdfium.PdfDocument(stream.getvalue()) as document:
        document[0].render(scale=2.5).to_pil().save(path)


def duration_range(rows, key):
    times = [r[key] / 1_000_000 for r in rows if r["resolved"]]
    if not times:
        return "Timer limit"
    def fmt(value):
        return f"{value:,.3f}" if value < 1 else f"{value:,.2f}"
    limits = [fmt(min(times)), fmt(max(times))]
    return limits[0] if limits[0] == limits[1] else " to ".join(limits)


def jit_result(rows):
    outcomes = []
    for scope in ("legacy-histogram", "independent"):
        group = [rows["pypy-jit", w, t, scope] for w, t in COLUMNS]
        if not all(r["resolved"] for r in group):
            return "At least one PyPy JIT group had unresolved timings in the original-histogram or independent comparison."
        wins = sum(r["wins"] for r in group)
        ratios = [r["median_ratio"] for r in group]
        outcomes.append(f"{wins}/32 date/worker comparisons (median ratios {min(ratios):.3f} to {max(ratios):.3f})")
    independent = [rows["pypy-jit", w, t, "independent"] for w, t in COLUMNS]
    passed = all(r["wins"] == r["dates"] and r["median_ratio"] <= .9 for r in independent)
    verdict = "met" if passed else "missed"
    return (f"With the JIT, Rank Raster beat the original histogram in {outcomes[0]}. "
            f"It beat the fastest independent competitor in {outcomes[1]}. "
            f"The independent comparison {verdict} the rule requiring eight wins and a median ratio at most 0.90 in each worker and month.")


def paper_page(pdf, leaf, new, end):
    from paper_style import para, right, rule, source, text
    study = leaf / "python/benchmarks/pypy-900"
    rows = measurements(study / "summary.csv")
    y = new("Python runtime follow-up", "PyPy on a 15-minute taxi grid")
    y = para(pdf, 54, y, 504, "The first 32,768 yellow-taxi pickups from 07:00 on each of 16 dates supplied sorted lists of Python integers. Two fresh workers per runtime and month timed the public Python function on an Apple M1 Pro and checked every full histogram. Workers repeat the same eight dates within each month.") - 10
    scale = 504 / WIDTH
    y -= HEIGHT * scale
    pdf.saveState()
    pdf.translate(54, y)
    pdf.scale(scale, scale)
    draw(pdf, rows)
    pdf.restoreState()
    y -= 19
    text(pdf, 54, y, "Elapsed time per complete profile", 13.5, "Helvetica-Bold")
    y -= 20
    text(pdf, 54, y, "Runtime", 8.8, "Helvetica-Bold")
    for x, title in ((286, "Pure Rank Raster (ms)"), (423, "Best source (ms)"), (558, "Best overall (ms)")):
        right(pdf, x, y, title, 8.8, "Helvetica-Bold")
    rule(pdf, y - 5)
    for mode, name in MODES:
        y -= 17
        source_rows = [rows[mode, w, t, "python-source"] for w, t in COLUMNS]
        all_rows = [rows[mode, w, t, "all"] for w, t in COLUMNS]
        text(pdf, 54, y, name, 9.3)
        for x, group, key in ((286, source_rows, "median_candidate_ns"), (423, source_rows, "median_best_ns"), (558, all_rows, "median_best_ns")):
            right(pdf, x, y, duration_range(group, key), 9.3)
    y = para(pdf, 54, y - 12, 504, "Ranges span the four worker/month medians. The fastest comparator is chosen on each date. Ratios use paired date times, so dividing the endpoints of these ranges will not reproduce the figure.", 10, 13) - 15
    text(pdf, 54, y, "What the comparison measures", 13.5, "Helvetica-Bold")
    y = para(pdf, 54, y - 9, 504, "The nine source competitors include frequency histograms, sweeps and bounded bin pairs. The full comparison adds native paths and, on CPython, NumPy, including variants of Rank Raster. Each method pays its conversion costs and returns a fresh list of integer pairs.", 10.5, 14) - 13
    text(pdf, 54, y, "Original comparison and qualification test", 13.5, "Helvetica-Bold")
    with (study / "pairs.csv").open(newline="") as stream:
        leaders = Counter(r["best"] for r in csv.DictReader(stream)
                          if r["mode"] == "pypy-jit" and r["scope"] == "independent")
    if sum(leaders.values()) != 32:
        raise ValueError("PyPy JIT requires one independent comparator per date and worker")
    names = {"rolling-frequency": "sliding frequency window", "fused-frequency-cdf": "fused cumulative histogram"}
    leader_text = ", ".join(f"{names.get(method, method)} ({count})" for method, count in leaders.most_common())
    message = jit_result(rows) + f" The fastest methods were {leader_text}."
    y = para(pdf, 54, y - 9, 504, message, 10.5, 14) - 12
    source(pdf, 54, y, "Study protocol, complete timing records and comparator definitions", "https://github.com/xdlbx/algorithms/tree/main/intervals/rank-raster-profile/python/benchmarks/pypy-900")
    source(pdf, 382, y, "Lean proof of rolling counts and peaks", "https://github.com/xdlbx/algorithms/blob/main/intervals/rank-raster-profile/python/benchmarks/pypy-900/RollingWindow.lean")
    end()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=HERE / "summary.csv")
    parser.add_argument("--output", type=Path, default=HERE / "comparison.png")
    args = parser.parse_args()
    png(args.output, measurements(args.summary))
