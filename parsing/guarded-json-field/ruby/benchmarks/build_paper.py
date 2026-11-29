"""Render the Guarded JSON Field discovery note from its verified worker summary."""

import json
from pathlib import Path
import sys

from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
ROOT = STUDY.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, TEAL, footer, header, section, source, text

TITLE = "Guarded JSON Field"
BASE = "https://github.com/xdlbx/algorithms/tree/main/parsing/guarded-json-field"


def chart(canvas, top, workers):
    """Show the range of group medians and the overall paired median per worker."""
    left, right = 168, 496

    def x(ratio):
        return left + (ratio - 0.88) * (right - left) / 0.14

    canvas.setFillColor(GREY)
    canvas.rect(54, top - 150, 504, 150, stroke=0, fill=1)
    text(canvas, 67, top - 20, "Elapsed time relative to the fastest control", 11, "Helvetica-Bold")
    for ratio in (0.90, 0.94, 0.98, 1.00):
        canvas.setStrokeColor(TEAL if ratio == 0.90 else LIGHT)
        canvas.line(x(ratio), top - 122, x(ratio), top - 38)
        text(canvas, x(ratio) - 11, top - 135, f"{ratio:.2f}x", 8, color=MUTED)
    for index, worker in enumerate(workers):
        y = top - 48 - 20 * index
        mode = "YJIT" if worker["yjit"] else "JIT off"
        number = "A" if worker["seed"] == 71821 else "B"
        text(canvas, 67, y - 3, f"{mode} / {number}", 9)
        low, high = min(worker["group_medians"]), max(worker["group_medians"])
        canvas.setStrokeColor(MUTED)
        canvas.line(x(low), y, x(high), y)
        canvas.setFillColor(INK)
        ratio = worker["median_ratio"]
        canvas.circle(x(ratio), y, 3, stroke=0, fill=1)
        text(canvas, 501, y - 3, f"{ratio:.3f}x", 8)
    text(canvas, 68, top - 135, "0.90x is required", 8, color=MUTED)
    return top - 172


def main():
    workers = json.loads((HERE / "discovery-summary.json").read_text())["workers"]
    refined = json.loads((HERE / "refinement-summary.json").read_text())["workers"]
    assert len(workers) == 4 and all(not worker["pass_gate"] for worker in workers)
    assert len(refined) == 4 and all(not worker["pass_gate"] for worker in refined)
    savings = [100 * (1 - worker["median_ratio"]) for worker in workers]
    refined_savings = [100 * (1 - worker["median_ratio"]) for worker in refined]
    fastest_plain = sum(worker["fastest_controls"]["plain"] for worker in workers)
    c = Canvas(str(STUDY / "Guarded-JSON-Field.pdf"), pagesize=(612, 792), invariant=1)
    c.setAuthor("Algorithms Research")
    c.setTitle(TITLE)
    y = header(c, "Parsing / Discovery", TITLE, "Counting one decoded field in a batch of JSON lines")
    y = section(c, y, "What problem does this solve?",
                "A dashboard needs a count of pull-request events in one hour. "
                "A regular JSON parser builds an object for every record even when the answer uses one field.")
    y = section(c, y, "Worked example",
                'A record with top-level type "PullRequestEvent" counts once. A record with type '
                '"IssuesEvent" counts zero, even when its payload contains the text "PullRequestEvent".')
    y = section(c, y, "Verified result",
                f"The guarded Ruby entry point took {min(savings):.1f}% to {max(savings):.1f}% less median time "
                "than the fastest control on eight groups from one GH Archive hour. All four workers missed "
                "the preregistered 10% criterion. A scanner refinement also missed. The August confirmation hour "
                "stayed sealed.")
    y = chart(c, y - 1, workers)
    y = section(c, y, "Reading the comparison",
                "Each dot is an overall paired median. Each line spans the eight within-hour group medians. "
                "The groups describe one hour. Both workers in each runtime mode used the same groups.")
    source(c, 54, y, "Frozen protocol, raw timings and runnable study", BASE)
    assert y > 52
    footer(c, TITLE, 1)
    y = header(c, "Paired comparison", "Cost, scope and experiment")
    y = section(c, y, "Guarded prefix",
                "A fixed opening proves that an unescaped value belongs to the top-level type key. "
                "A bounded native scan checks the opening. Other layouts use exact decoded lookup. "
                "The API requires valid UTF-8 JSON objects and at most one decoded top-level type key.")
    y = section(c, y, "Same-call controls",
                f"The plain prefix won {fastest_plain} of 288 control rounds. The other controls included Ruby JSON, "
                "simdjson On-Demand, RapidJSON SAX, Sparser fixed raw search and an exact native field walker. "
                "The timer included line discovery, required padding, fallback and the returned scalar. "
                "The comparison used CRuby 4.0.6 on Apple M1 Pro and considered YJIT separately.")
    y = section(c, y, "Proof and checks",
                "Lean checks the fixed-width digit predicate, decoded-prefix decision and count composition. "
                "Executable tests compare the adapters on escaped keys, escaped values, unusual numbers and nested "
                "decoys. An independent Python decoder produced complete group counts for all 32,768 sampled records.")
    y = section(c, y, "Same-scanner refinement",
                f"The integrated NEON refinement took {min(refined_savings):.1f}% to {max(refined_savings):.1f}% "
                "less median time under the paired comparison with ten controls, including two that used the "
                "same scanner. The refined groups all favored the candidate. Reusing February made this a "
                "development result. Both versions missed their original preregistered threshold.")
    y = section(c, y, "Release decision",
                "The result covers a favorable fixed prefix found in every sampled record. "
                "The current rule accepts any reproducible improvement. The existing measurements justify "
                "a fresh preregistered replication under that rule before release. Wider JSON inputs require "
                "their own measurement.")
    for label, url in (
        ("GH Archive hourly dataset", "https://www.gharchive.org/"),
        ("Sparser fixed raw search", "https://github.com/stanford-futuredata/sparser/tree/2be82e3d59a4c0e1d39eaf21b116ab2439f4ce7d"),
        ("Benchmark protocol", BASE + "/ruby/benchmarks/PLAN.md"),
        ("Lean model", BASE + "/GuardedJSONField.lean"),
    ):
        source(c, 54, y, label, url)
        y -= 14
    assert y > 52
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
