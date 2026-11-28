"""Generate the Line Seek discovery paper and its README chart from checked CSV evidence."""

import csv
from pathlib import Path
from statistics import median
import sys

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
ROOT = STUDY.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, ORANGE, TEAL, footer, header, right, section, source

TITLE = "Line Seek"
BASE = "https://github.com/xdlbx/algorithms/tree/main/compression/line-seek"
LOGHUB = "https://zenodo.org/records/8196385"


def read(name):
    with (HERE / "results" / name).open() as stream:
        return list(csv.DictReader(stream))


def ratios():
    result = []
    for worker in ("A", "B"):
        groups = {}
        for r in read(worker + ".csv"):
            groups.setdefault((r["fixture"], r["round"]), {})[r["method"]] = r
        paired = []
        for sample in groups.values():
            controls = [float(r["batch_ns"]) for method, r in sample.items()
                        if (method.startswith("zstd-") or method.startswith("bgzf") or method.startswith("plain"))
                        and r["eligible"] == "1"]
            if controls:
                paired.append(float(sample["line-seek"]["batch_ns"]) / min(controls))
        result.append(median(paired) if len(paired) == 72 else None)
    return result


def chart(rows):
    drawing = Drawing(504, 222)
    drawing.add(Rect(0, 0, 504, 222, fillColor=GREY, strokeColor=None))
    drawing.add(String(21, 200, "Query time relative to fastest eligible control", fontName="Helvetica-Bold",
                       fontSize=12, fillColor=INK))
    drawing.add(String(21, 183, "64 starts, two lengths per start   |   One point per worker and fixture",
                       fontSize=9, fillColor=MUTED))
    scale_max = max(3, int(max(float(r["median_paired_ratio"] or 0) for r in rows)) + 1)
    bottom = 51
    def y(value):
        return bottom + value * 113 / scale_max

    for mark in range(scale_max + 1):
        color = TEAL if mark == 1 else LIGHT
        drawing.add(Line(53, y(mark), 476, y(mark), strokeColor=color, strokeWidth=1))
        drawing.add(String(46, y(mark) - 3, f"{mark}x", textAnchor="end", fontSize=8, fillColor=MUTED))
    for row in rows:
        worker, fixture = row["worker"], int(row["fixture"])
        x = 76 + fixture * 54
        if worker == "A":
            drawing.add(String(x, 36, str(fixture + 1), textAnchor="middle", fontSize=8, fillColor=MUTED))
        if not row["median_paired_ratio"]:
            continue
        pos = y(float(row["median_paired_ratio"]))
        if worker == "A":
            drawing.add(Circle(x - 4, pos, 3, fillColor=INK, strokeColor=None))
        else:
            drawing.add(Rect(x + 1, pos - 2.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    drawing.add(Circle(100, 16, 3, fillColor=INK, strokeColor=None))
    drawing.add(String(109, 13, "Worker A", fontSize=8, fillColor=MUTED))
    drawing.add(Rect(164, 13.5, 5, 5, fillColor=ORANGE, strokeColor=None))
    drawing.add(String(175, 13, "Worker B", fontSize=8, fillColor=MUTED))
    drawing.add(String(248, 13, "HDFS v1 fixture (32,768 lines each)", fontSize=8, fillColor=MUTED))
    return drawing


def main():
    rows = read("summary.csv")
    assert len(rows) == 16
    worker_ratios = ratios()
    eligible = sum(row["candidate_eligible"] == "1" for row in rows[:8])
    speed_wins = [sum(float(row["median_paired_ratio"]) < 1 for row in rows if row["worker"] == w)
                  for w in ("A", "B")]
    storage = [100 * int(r["candidate_bytes"]) / int(r["single_frame_bytes"]) for r in rows[:8]]
    without_checkpoints = [r for r in read("A.csv") if r["method"] == "line-no-index" and r["round"] == "0"]
    without_over_budget = sum(r["eligible"] == "0" for r in without_checkpoints)
    ablation = [median(float(r["candidate_over_no_index"]) for r in rows if r["worker"] == w) for w in ("A", "B")]
    fixed = [median(float(r["candidate_over_fixed_rows"]) for r in rows if r["worker"] == w) for w in ("A", "B")]
    ratio_text = " and ".join(f"{v:.2f}x" if v is not None else "unavailable" for v in worker_ratios)
    plot = chart(rows)
    renderSVG.drawToFile(plot, str(HERE / "comparison.svg"))
    c = Canvas(str(STUDY / "Line-Seek.pdf"), pagesize=(612, 792), invariant=1)
    c.setTitle("Line Seek - sparse reads from compressed logs")
    c.setAuthor("Algorithms Research")
    y = header(c, "Compression / Discovery", TITLE, "Sparse line ranges from compressed operational logs")
    right(c, 558, 742, "SPEED  /  RESEARCH ONLY", 8.4, "Helvetica-Bold", ORANGE)
    y = section(c, y, "What problem does this solve?",
                "An on-call engineer has a line number from an alert and needs the original excerpt. A compressed archive can return just that part without expanding the entire log.")
    y = section(c, y, "Worked example",
                "For alert line 80,000, read_lines(79968, 32) returns lines 79,969 through 80,000 with their original endings. Line indices in the call are zero-based.")
    y = section(c, y, "Verified result",
                f"Line Seek took {ratio_text} the quickest eligible comparator's time at the paired medians in the two workers. Its archive fit the storage budget in {eligible} of eight fixtures. In both workers, the quickest eligible control was faster on every fixture. The Ruby prototype remains research only and confirmation stays sealed.")
    assert speed_wins == [0, 0]
    renderPDF.draw(plot, c, 54, y - plot.height)
    source(c, 54, y - 241, "Raw rows, chart data and reproduction", BASE + "/ruby/benchmarks")
    footer(c, TITLE, 1)

    y = header(c, "Paired comparison", "Cost, scope and experiment")
    y = section(c, y, "One byte-exact query",
                "The Ruby API returns the original bytes. LF delimits a line, CR stays in the payload, and an unterminated tail counts as a line. The reader clips at EOF. Frames stop at a line boundary near 256 KiB. A long line gets its own frame. The row directory identifies the first frame and dense frames store decoded offsets every 32 lines.")
    y = section(c, y, "Controls and storage limit",
                "We used upstream seekable Zstandard at six fixed sizes, HTSlib BGZF with a compressed-block index, sparse row indexes at three strides, and an indexed plain file. The ablations used the same 256 KiB framing without checkpoints and 2,048-line frames with checkpoints. Every archive and index byte counted toward 110% of single-frame Zstandard level 3.")
    y = section(c, y, "Protocol",
                "Two fresh CRuby 4.0.6 processes on one Apple M1 Pro read eight public Loghub HDFS v1 fixtures. Each contained 32,768 consecutive lines. For 64 seeded starts each batch read one line and 32 lines. Nine paired randomized rounds each timed four complete batches from open archives with warm filesystem caches. All eligible independent controls competed per round. Measured ratios refer to this call and workload.")
    y = section(c, y, "What the ablations show",
                f"The archive used {min(storage):.1f}% to {max(storage):.1f}% of the single-frame reference size. Even without checkpoints, the archive exceeded the cap in {without_over_budget} of eight fixtures. The candidate used {ablation[0]:.2f}x and {ablation[1]:.2f}x the time of the no-checkpoint ablation, and {fixed[0]:.2f}x and {fixed[1]:.2f}x that of fixed-row framing, at the medians of fixture medians. A checkpoint saves LF scanning after decoding. The fixed-byte controls request a smaller decoded byte range.")
    y = section(c, y, "Proof and executable validation",
                "Lean 4.36 checks the checkpoint constructor and exact framing and slicing under valid decoded data, line boundaries and indexes. A checkpoint leaves at most 31 rows to skip in a dense frame. The proof models decoded bytes. Executable tests independently compared bytes at EOF, across frame boundaries and on binary data. Codec behavior, serialized index validity, and speed remain empirical.")
    for label, url in [
        ("Loghub data and attribution", LOGHUB),
        ("Zhu, He et al., Loghub (ISSRE 2023)", "https://arxiv.org/abs/2008.06448"),
        ("Pinned discovery plan", BASE.replace("/main/", "/cf1eb8b/") + "/ruby/benchmarks/PROTOCOL.md"),
        ("Lean model and proof", BASE + "/LineSeek.lean"),
    ]:
        source(c, 54, y, label, url)
        y -= 14
    assert y > 49
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
