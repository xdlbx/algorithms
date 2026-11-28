"""Render the research note from the sealed road discovery tables (requires ReportLab)."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
LEAF = HERE.parents[1]
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import (
    INK,
    LIGHT,
    MUTED,
    ORANGE,
    TEAL,
    footer,
    header,
    para,
    right,
    rule,
    source,
    text,
)

TITLE = "Road Frontier Tiles"
FROZEN = "https://github.com/xdlbx/algorithms/tree/e0b7c7039d0fb8a7a466485294428bcc21703f31/graphs/road-frontier-tiles/cpp/discovery"
GAP = "https://github.com/sbeamer/gapbs/blob/941462c7c42e786e4e006a9211b0576ef78d23f7/src/bfs.cc"
LAG = "https://github.com/GraphBLAS/LAGraph/blob/7543de1f310371c540c23ff5da82705aa4e94ea0/src/algorithm/LAGr_BreadthFirstSearch.c"
SNAP = "https://snap.stanford.edu/data/roadNet-PA.html"
PROOF = "https://github.com/xdlbx/algorithms/blob/research/road-frontier-tiles/graphs/road-frontier-tiles/RoadFrontierTiles.lean"
METHODS = (
    ("frontier", "Ordinary frontier"),
    ("fifo", "FIFO queue"),
    ("tiles", "256-ID tiles"),
    ("gap-levels", "GAPBS direct levels"),
    ("gap-parents", "GAPBS parent conversion"),
    ("sorted-frontier", "Sorted frontier"),
    ("lagraph-levels", "LAGraph level export"),
)


def rows(name):
    with (HERE / "results" / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


def links(c, y, items):
    x = 54
    for label, url in items:
        source(c, x, y, label, url)
        x += c.stringWidth(label, "Helvetica", 8.5) + 17


def heading(c, y, title):
    text(c, 54, y, title, 14, "Helvetica-Bold")
    return y - 11


def methods_chart(c, y, methods):
    left, width = 210, 227
    scale = lambda t: left + width * t / 65
    baseline = y - 20
    x_a, x_b = 495, 558
    for t in (0, 20, 40, 60):
        xx = scale(t)
        c.setStrokeColor(LIGHT)
        c.setLineWidth(0.6)
        c.line(xx, baseline - 153, xx, baseline - 3)
        right(c, xx + 5, baseline, str(t), 8, color=MUTED)
    right(c, x_a, baseline, "Worker A", 8.5, "Helvetica-Bold", MUTED)
    right(c, x_b, baseline, "Worker B", 8.5, "Helvetica-Bold", MUTED)
    for i, (method, name) in enumerate(METHODS):
        yy = baseline - 18 - i * 21
        a, b = (float(methods[w, "single", method]["median_ns"]) / 1e6 for w in "AB")
        color = ORANGE if method == "tiles" else TEAL
        font = "Helvetica-Bold" if method == "tiles" else "Helvetica"
        text(c, 54, yy - 2, name, 9.5, font, INK)
        if method.startswith("gap-") or method == "lagraph-levels":
            c.linkURL(
                LAG if method == "lagraph-levels" else GAP,
                (54, yy - 4, 193, yy + 7),
                relative=0,
            )
        c.setStrokeColor(color)
        c.setLineWidth(1)
        c.line(scale(a), yy - 2, scale(b), yy + 2)
        c.setFillColor(color)
        c.circle(scale(a), yy - 2, 2.3, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1)
        c.circle(scale(b), yy + 2, 2.3, stroke=1, fill=1)
        right(c, x_a, yy - 2, f"{a:.2f}", 9.5, font)
        right(c, x_b, yy - 2, f"{b:.2f}", 9.5, font)
    return baseline - 166


def performance(c, summary, methods, graph):
    y = header(
        c,
        "Graphs / C++ / discovery study",
        TITLE,
        "Does grouping one breadth-first level by vertex ID improve road-network traversal?",
    )
    y = para(c, 54, heading(c, y, "What problem does this solve?"), 504,
             "A road-network analyst can count how many road segments separate a chosen junction from every "
             "other junction, including which ones are unreachable. The Pennsylvania map is real. The eight "
             "origins are experimental queries. Hop counts ignore road length, traffic and travel time.",
             10.7, 14.2) - 12
    a, b = (summary[w] for w in "AB")
    result = (
        f"On the Pennsylvania road network, tiling took {100 * (float(a['median_ratio']) - 1):.1f}% and "
        f"{100 * (float(b['median_ratio']) - 1):.1f}% longer than the fastest single-threaded control on the "
        "median root in two fresh processes. It lost every root in both. An ordinary two-vector frontier "
        "won 13 of 16 comparisons. A FIFO queue won the other three."
    )
    y = para(c, 54, y, 504, result, 12.8, 17, "Times-Roman") - 15
    links(
        c,
        y,
        [
            ("Pennsylvania road data", SNAP),
            ("Sealed per-root timings", FROZEN + "/results/pairs.csv"),
        ],
    )
    y -= 28
    text(c, 54, y, "Query latency on eight road vertices", 15, "Helvetica-Bold")
    text(
        c,
        54,
        y - 17,
        "Median milliseconds per complete vector. Lower is faster. Worker A is filled. Worker B is open.",
        9.3,
        color=MUTED,
    )
    end = methods_chart(c, y - 18, methods)
    links(
        c,
        end,
        [
            ("GAP Benchmark Suite BFS", GAP),
            ("LAGraph BFS", LAG),
            ("All method medians", FROZEN + "/results/methods.csv"),
        ],
    )
    y = end - 23
    y = (
        para(
            c,
            54,
            heading(c, y, "What was timed"),
            504,
            f"The graph had {graph['unique_arcs'] // 2:,} undirected edges and {graph['output_id_slots']:,} original ID slots. "
            "Eight sources were fixed at stratum midpoints. Every method returned one newly allocated int32 distance per slot, "
            "including -1 for unreachable IDs. Graph preparation preceded timing. Two fresh processes on one Apple "
            "M1 Pro each measured three randomized rounds per root and method at one thread.",
            10.6,
            14.3,
        )
        - 22
    )
    y = (
        para(
            c,
            54,
            heading(c, y, "Why discovery stopped"),
            504,
            f"For each root and worker, the candidate time was divided by the fastest independent time across six controls. "
            f"The median ratios were {float(a['median_ratio']):.3f} and {float(b['median_ratio']):.3f}. Advancement required "
            "a ratio of 0.90 or less and a strict win at every root in both workers. California confirmation stayed sealed. "
            "The observed slowdown applies to this graph, representation and host.",
            10.6,
            14.3,
        )
        - 14
    )
    links(
        c,
        y,
        [
            ("Preregistered gate", FROZEN + "/PLAN.md"),
            ("Workers and decisions", FROZEN + "/results/summary.csv"),
        ],
    )
    y -= 18
    links(
        c,
        y,
        [
            (
                "Original paper: CC0 1.0",
                "https://creativecommons.org/publicdomain/zero/1.0/",
            ),
            ("Dataset credit: Stanford Network Analysis Project", SNAP),
        ],
    )
    if y < 61:
        raise ValueError("performance page exceeds live area")
    footer(c, TITLE, 1)


def formal(c, methods, graph):
    y = header(
        c,
        "Graphs / correctness and scope",
        "Why the order can change",
        "Traversal order inside one BFS level is separate from the distances that level assigns.",
    )
    y = (
        para(
            c,
            54,
            heading(c, y, "Tiled representation"),
            504,
            "A tile covers 256 consecutive vertex IDs with four 64-bit masks. The candidate records which tiles are touched "
            "and enumerates set bits within each touched tile. As soon as it first enqueues an unseen neighbor, it labels "
            "that vertex with the next distance. The ordinary frontier uses the same rule and preserves enqueue order "
            "in two vectors. Numeric sorting of every level was also measured.",
            11,
            15,
        )
        - 13
    )
    links(c, y, [("Measured traversal source", FROZEN + "/traversal.hpp")])
    y -= 34
    y = (
        para(c, 54, heading(c, y, "Machine-checked result"), 504, FORMAL_SCOPE, 11, 15)
        - 13
    )
    links(c, y, [("RoadFrontierTiles.lean", PROOF)])
    y -= 34
    checks = sum(len(rows("worker-" + w)) for w in "AB")
    y = (
        para(
            c,
            54,
            heading(c, y, "Full-output checks"),
            504,
            f"The workers compared {checks:,} complete vectors element by element, spanning {checks * graph['output_id_slots']:,} "
            "distance entries across eight distinct roots. An independent Python traversal reproduced all eight stored "
            "distance signatures. This checks the compiled programs on these inputs. The Lean statements concern the "
            "mathematical model described above.",
            11,
            15,
        )
        - 13
    )
    links(
        c,
        y,
        [
            ("Independent oracle", FROZEN + "/verify_graph.py"),
            ("Oracle results", FROZEN + "/results/independent-oracle.csv"),
        ],
    )
    y -= 34
    y = (
        para(
            c,
            54,
            heading(c, y, "Library comparisons and thread settings"),
            504,
            "The seven single-thread methods included the GAP Benchmark Suite parent-returning BFS plus complete level "
            "conversion, a GAPBS adaptation that directly produces levels, and LAGraph level-only BFS with dense export. "
            "A separate one-call-per-root panel allowed each library its default limit of ten threads.",
            10.8,
            14.5,
        )
        - 15
    )
    links(
        c,
        y,
        [
            ("Original GAPBS kernel", GAP),
            ("Pinned GAPBS adaptation", FROZEN + "/gap_source.py"),
            ("LAGraph level extraction", FROZEN + "/lagraph.md"),
        ],
    )
    y -= 25
    for name in ["gap-parents", "gap-levels", "lagraph-levels"]:
        label = dict(METHODS)[name]
        a, b = (float(methods[w, "default", name]["median_ns"]) / 1e6 for w in "AB")
        text(c, 54, y, label, 9.4)
        right(
            c, 558, y, f"10-thread limit, medians A / B     {a:.2f} / {b:.2f} ms", 9.1
        )
        y -= 15
    rule(c, y + 4)
    y -= 13
    y = (
        para(
            c,
            54,
            y,
            504,
            "Component memory measurements and construction costs are available with the evidence. The default-thread "
            "measurements are descriptive. The primary gate used one thread, repeated queries and a prepared graph.",
            9.7,
            13,
            "Times-Roman",
            MUTED,
        )
        - 12
    )
    links(
        c,
        y,
        [
            ("Construction and storage", FROZEN + "/README.md"),
            ("Pinned evidence and replay", FROZEN),
        ],
    )
    if y < 59:
        raise ValueError("formal page exceeds live area")
    footer(c, TITLE, 2)


FORMAL_SCOPE = (
    "Lean 4.36.0 proves each mask fits in UInt64, every frontier member survives the tile scan, "
    "and immediately marking neighbors enqueues each new vertex once. For a graph given by adjacency lists, "
    "tiled_labels_eq_ordinary proves identical tiled and ordinary labels after every round. "
    "For a root in an adjacency-closed domain of N slots, finite_exhaustion proves the frontier is empty by round N. Reachable labels give shortest-hop distances and unreachable slots remain -1. In a checked graph with "
    "one edge from 0 to 256, omitting the source tile changes the neighbor's label from 1 to -1."
)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=LEAF / "Road-Frontier-Tiles.pdf")
    args = ap.parse_args()
    subprocess.run(
        [sys.executable, str(HERE / "analyze.py"), str(HERE / "results"), "--verify"],
        check=True,
    )
    methods = {(r["worker"], r["panel"], r["method"]): r for r in rows("methods")}
    summary = {r["worker"]: r for r in rows("summary")}
    graph = json.loads((HERE / "results/graph.json").read_text())
    c = canvas.Canvas(str(args.out), pagesize=letter, invariant=1)
    c.setTitle("Road Frontier Tiles: a Pennsylvania road-network discovery study")
    c.setAuthor("Algorithms research collection")
    performance(c, summary, methods, graph)
    formal(c, methods, graph)
    c.save()


if __name__ == "__main__":
    main()
