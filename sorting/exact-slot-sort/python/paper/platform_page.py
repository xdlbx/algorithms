"""Append the source-test coverage for one algorithm from the measured public runner matrix."""
import csv
import json
import re
from pathlib import Path

from paper_style import MUTED, ORANGE, TEAL, footer, header, para, right, rule, source, text

STUDY = Path(__file__).resolve().parents[1] / "release/platforms"
BASE = "https://github.com/xdlbx/algorithms/tree/main/sorting/exact-slot-sort/python/release/platforms"
LABELS = ("ubuntu-24.04", "ubuntu-24.04-arm", "windows-2025", "windows-11-arm", "macos-15-intel", "macos-15")
NAMES = {"python": "Python", "rust": "Rust", "cpp": "C++", "ruby": "Ruby", "java": "Java",
         "go": "Go", "swift": "Swift", "javascript": "JavaScript", "csharp": "C#"}
MARKS = {"passed": "Passed", "failed": "Failed", "unavailable": "Unrun", "partial": "Partial"}


def portability_page(canvas, leaf):
    with (STUDY / "cells.csv").open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["algorithm"] == leaf.name]
    ports = list(json.loads((leaf / "python/paper/eligibility.json").read_text())["entries"])
    index = {(r["language"], r["platform"]): r for r in rows}
    keys = {(p, l) for p in ports for l in LABELS}
    if len(rows) != len(index) or set(index) != keys:
        raise ValueError(f"Incomplete or duplicate platform matrix for {leaf.name}")
    title = (leaf / "README.md").read_text().splitlines()[0][2:]
    y = header(canvas, "Replication  /  November 2026", "Native platform verification", title)
    count = sum(r["status"] == "passed" for r in rows)
    y = para(canvas,54,y,504,f"The catalog reran source-level correctness tests for {title} on six standard GitHub-hosted runners. Each cell identifies the result of the selected suite for one language and native operating-system/CPU combination. {count} of {len(rows)} cells passed.",10.8,15) - 22
    for col, label in enumerate(("Linux", "Windows", "macOS")):
        base = 196 + col * 142
        right(canvas,base+28,y,label,10,"Helvetica-Bold")
        right(canvas,base,y-15,"x64",8.5,color=MUTED)
        right(canvas,base+64,y-15,"Arm64",8.5,color=MUTED)
    text(canvas,54,y-15,"Implementation",8.5,"Helvetica-Bold",MUTED)
    y -= 24
    rule(canvas,y)
    for language in ports:
        y -= 22
        text(canvas,54,y,NAMES[language],10,"Helvetica-Bold")
        for i, platform in enumerate(LABELS):
            status = index[language,platform]["status"]
            color = TEAL if status == "passed" else ORANGE
            right(canvas,196+(i//2)*142+(i%2)*64,y,MARKS[status],9,color=color)
    y -= 28
    text(canvas,54,y,"What each cell covers",13.5,"Helvetica-Bold")
    y = para(canvas,54,y-9,504,"Passed means the named suite executed successfully for that source port on the recorded platform. An unrun cell identifies an unavailable native toolchain or other documented prerequisite. A failure records an attempted check that did not pass. The linked matrix lists test commands or suite names, versions, CPU targets and any limitation for each cell.",10.6,15) - 23
    text(canvas,54,y,"Performance claims",13.5,"Helvetica-Bold")
    if leaf.name == "rank-raster-profile":
        detail = "The C++ and Rust v0.1.0 release archives also passed their own tests and 127 independent consumer cases per language on each of the six platforms. The performance studies in this paper report the system, time-bin width and taxi workload for each measured lead. The Linux x86-64 replication on AMD and Intel missed the release criterion. A subsequent Lean proof connects Rust’s checked allocation and masked index to the raster theorem. All 7,128 boundary profiles matched a wide-integer oracle. One missing cell broke a two-key case."
    else:
        detail = "The benchmarks earlier in this paper identify the input families, machine, baselines and elapsed-time results. Extending a speed claim to another platform requires timing the same API against its strongest applicable controls there, including discovery and independent confirmation."
    y = para(canvas,54,y-9,504,detail,10.6,15) - 18
    source(canvas,54,y,"Full per-port matrix, exact source revisions, public run links and reproducible checks",BASE)
    if leaf.name == "rank-raster-profile":
        source(canvas,54,y-17,"Native tests of both original versioned release archives",
               "https://github.com/xdlbx/algorithms/actions/runs/46174619989")
    # The same measured verdict leads the web guide and the paper.
    guide = (leaf / "README.md").read_text().split("<!-- performance-verdict -->", 1)[1].split("<!-- /performance-verdict -->", 1)[0]
    verdict = next(line[2:] for line in guide.splitlines() if line.startswith("> **"))
    verdict = re.split(r"\s+\[[^]]+\]\(", verdict, maxsplit=1)[0].replace("**", "").replace("`", "")
    y -= 54 if leaf.name == "rank-raster-profile" else 34
    text(canvas,54,y,"Choosing an implementation",13.5,"Helvetica-Bold")
    y = para(canvas,54,y-9,504,verdict,10.6,14) - 16
    source(canvas,54,y,"Tested alternatives, implementation links and measured times by language",
           "https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md#" + leaf.name)
    if y < 52:
        raise ValueError("Platform table overlaps the page footer")
    footer(canvas,title,canvas.getPageNumber())
