"""Render the Guarded JSON Field discovery note from its verified worker summary."""

import json
from pathlib import Path
import sys

from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
ROOT = STUDY.parents[1]
sys.path.insert(0, str(ROOT / "sorting/exact-slot-sort/python/paper"))
from paper_style import GREY, INK, LIGHT, MUTED, ORANGE, TEAL, footer, header, section, source, text

TITLE = "Guarded JSON Field"
BASE = "https://github.com/xdlbx/algorithms/tree/main/parsing/guarded-json-field"


def chart(canvas, top, discovery, confirmation):
    """Show the paired medians in two disjoint public hours."""
    left, right = 168, 496

    def x(ratio):
        return left + (ratio - 0.86) * (right - left) / 0.23

    canvas.setFillColor(GREY)
    canvas.rect(54, top - 150, 504, 150, stroke=0, fill=1)
    text(canvas, 67, top - 20, "Elapsed time relative to the fastest control", 11, "Helvetica-Bold")
    for ratio in (0.90, 0.95, 1.00, 1.05):
        canvas.setStrokeColor(TEAL if ratio == 1.00 else LIGHT)
        canvas.line(x(ratio), top - 122, x(ratio), top - 38)
        text(canvas, x(ratio) - 11, top - 135, f"{ratio:.2f}x", 8, color=MUTED)
    for index, (worker, holdout) in enumerate(zip(discovery, confirmation, strict=True)):
        y = top - 48 - 20 * index
        mode = "YJIT" if worker["yjit"] else "JIT off"
        number = "A" if index % 2 == 0 else "B"
        text(canvas, 67, y - 3, f"{mode} / {number}", 9)
        canvas.setFillColor(INK)
        canvas.circle(x(worker["median_ratio"]), y, 3, stroke=0, fill=1)
        canvas.setFillColor(ORANGE)
        canvas.rect(x(holdout["median_ratio"]) - 2.5, y - 2.5, 5, 5, stroke=0, fill=1)
    canvas.setFillColor(INK)
    canvas.circle(70, top - 135, 2.5, stroke=0, fill=1)
    text(canvas, 78, top - 137, "March", 8, color=MUTED)
    canvas.setFillColor(ORANGE)
    canvas.rect(118, top - 137.5, 5, 5, stroke=0, fill=1)
    text(canvas, 128, top - 137, "October", 8, color=MUTED)
    return top - 172


def main():
    workers = json.loads((HERE / "discovery-summary.json").read_text())["workers"]
    refined = json.loads((HERE / "refinement-summary.json").read_text())["workers"]
    march = json.loads((HERE / "replication/march-summary.json").read_text())["workers"]
    october = json.loads((HERE / "replication/october-summary.json").read_text())["workers"]
    dual_march = json.loads((HERE / "dual-width/march-summary.json").read_text())["workers"]
    dual_october = json.loads((HERE / "dual-width/october-summary.json").read_text())["workers"]
    assert len(workers) == 4 and all(not worker["pass_gate"] for worker in workers)
    assert len(refined) == 4 and all(not worker["pass_gate"] for worker in refined)
    assert len(march) == len(october) == 4
    assert all(worker["pass_gate"] for worker in march) and all(not worker["pass_gate"] for worker in october)
    savings = [100 * (1 - worker["median_ratio"]) for worker in workers]
    refined_savings = [100 * (1 - worker["median_ratio"]) for worker in refined]
    march_savings = [100 * (1 - worker["median_ratio"]) for worker in march]
    october_overhead = [100 * (worker["median_ratio"] - 1) for worker in october]
    dual_march_overhead = [100 * (worker["median_ratio"] - 1) for worker in dual_march]
    dual_october_savings = [100 * (1 - worker["median_ratio"]) for worker in dual_october]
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
                f"The refined Ruby call used {min(march_savings):.1f}% to {max(march_savings):.1f}% less median time "
                f"in March and {min(october_overhead):.1f}% to {max(october_overhead):.1f}% more in October. "
                "Both comparisons included the fastest of twelve controls in each paired round. "
                "October missed the independent confirmation gate in every worker.")
    y = chart(c, y - 1, march, october)
    y = section(c, y, "Reading the comparison",
                "Each point is one worker's paired median over eight groups. Values below 1.00x favor the candidate. "
                "Both workers in each runtime mode used the same groups.")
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
                "Lean checks the packed digit predicate, decoded-prefix decision, newline enumeration and "
                "count composition using only the standard core axioms. "
                "Executable tests compare the adapters on escaped keys, escaped values, unusual numbers and nested "
                "decoys. An independent Python decoder produced complete group counts for all 32,768 sampled records.")
    y = section(c, y, "Same-scanner refinement",
                f"On the February development hour, median savings rose from {min(savings):.1f}%-{max(savings):.1f}% "
                f"to {min(refined_savings):.1f}%-{max(refined_savings):.1f}% with a 64-byte NEON newline scan. "
                "The comparison included controls with the same scanner. Both versions missed their original "
                "preregistered threshold.")
    y = section(c, y, "Release decision",
                "Every March record used an 11-digit ID and reached the fast path. Every October record used "
                "a 10-digit ID and reached the fallback. A closer general field walker led most October rounds. "
                "The fixed-width candidate remains research only. The August hour stayed sealed.")
    y = section(c, y, "Two-width diagnostic",
                f"A prototype handled both ID lengths. On the already observed inputs it saved "
                f"{min(dual_october_savings):.1f}%-{max(dual_october_savings):.1f}% in October and took "
                f"{min(dual_march_overhead):.1f}%-{max(dual_march_overhead):.1f}% more time in March. "
                "It missed the combined rule against controls that used the same scanner.")
    for label, url in (
        ("GH Archive hourly dataset", "https://www.gharchive.org/"),
        ("Sparser fixed raw search", "https://github.com/stanford-futuredata/sparser/tree/2be82e3d59a4c0e1d39eaf21b116ab2439f4ce7d"),
        ("Benchmark protocol", BASE + "/ruby/benchmarks/PLAN.md"),
        ("Prospective replication protocol", BASE + "/ruby/benchmarks/REPLICATION.md"),
        ("Two-width diagnostic plan", BASE + "/ruby/benchmarks/DUAL_WIDTH.md"),
        ("Lean model", BASE + "/GuardedJSONField.lean"),
    ):
        source(c, 54, y, label, url)
        y -= 14
    assert y > 52
    footer(c, TITLE, 2)
    c.save()


if __name__ == "__main__":
    main()
