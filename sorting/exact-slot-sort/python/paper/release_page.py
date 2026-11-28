"""Render the common release-decision appendix from the same manifest used for packaging."""

import json
from pathlib import Path
from reportlab.lib.utils import ImageReader
from paper_style import TEAL, ORANGE, MUTED, text, para, header, footer, rule, source

NAMES = {
    "go": "Go",
    "python": "Python",
    "java": "Java",
    "rust": "Rust",
    "ruby": "Ruby",
    "cpp": "C++",
    "csharp": "C#",
    "swift": "Swift",
    "javascript": "JavaScript",
}


def release_pages(canvas, leaf):
    data = json.loads((leaf / "python/paper/eligibility.json").read_text())
    title = (leaf / "README.md").read_text().splitlines()[0].removeprefix("# ")
    y = header(
        canvas,
        "Release evidence  /  28 November 2026" if "csharp" in data["entries"] else "Release evidence  /  27 November 2026",
        "Which implementations qualify?",
    )
    y = (
        para(
            canvas,
            54,
            y,
            504,
            "A release requires correct outputs and at least 10% less median paired time than the strongest applicable alternatives on a relevant public workload, in discovery and independent confirmation. Every confirmation pair must favor the candidate in the claimed mode. Ratios below 1.0x in this table favor the control. All timings are from one Apple M1 Pro.",
            10.5,
            14,
        )
        - 18
    )
    for lang, item in data["entries"].items():
        promoted = lang in data["qualified"]
        text(canvas, 54, y, NAMES[lang], 11, "Helvetica-Bold")
        text(
            canvas,
            148,
            y,
            "Qualified" if promoted else "Research only",
            9.2,
            "Helvetica-Bold",
            TEAL if promoted else ORANGE,
        )
        y = para(canvas, 148, y - 6, 405, item["reason"], 9.6, 12) - 12
        rule(canvas, y + 10)
    y = (
        para(
            canvas,
            54,
            y - 3,
            505,
            "The repository retains the unsuccessful implementations, differential tests and original timings. Reported gains apply to the measured input representation and workload. A qualifying language build receives its own version pin. A withheld port can qualify in a later benchmark audit.",
            9.8,
            13,
        )
        - 15
    )
    assert y > 62, (title, y)
    url = (
        "https://github.com/xdlbx/algorithms/tree/main/"
        + leaf.parent.name
        + "/"
        + leaf.name
    )
    source(
        canvas,
        54,
        y,
        "Language decisions, complete paired results and reproducible tests.",
        url,
    )
    if leaf.parent.name == "intervals":
        y = para(canvas, 54, y - 18, 505, "The public application workload uses UCI meter records and the USGS earthquake catalog. We have not identified a maintained reference suite that ranks this exact one-dimensional offset-counting contract. Related planar work asks for an optimizing or feasible translation.", 9.8, 13) - 14
        source(canvas, 54, y, "Bose et al. Translating a Regular Grid over a Point Set.", "https://cglab.ca/~morin/publications/facility/placement-cgta.pdf")
        assert y > 49
    footer(canvas, title, canvas.getPageNumber())
    if leaf.name == "mean-width-pair-sort":
        y = header(
            canvas, "Language replication", "Swift and JavaScript on meter timestamps"
        )
        y = (
            para(
                canvas,
                54,
                y,
                504,
                "The first screen used the library sort, adaptive byte radix and a counting control. Confirmation included fitted-grid siblings and a verified regular-progression control. New shuffled windows came from a different part of the measured trace. Each timed run verified the entire sorted output.",
                10.5,
                15,
            )
            - 15
        )
        image = ImageReader(
            str(leaf / "python/benchmarks/language-expansion/qualification.png")
        )
        w, h = image.getSize()
        height = min(340, 505 * h / w)
        width = height * w / h
        canvas.drawImage(
            image, 54 + (505 - width) / 2, y - height, width, height, mask="auto"
        )
        y -= height + 18
        for lang in ("swift", "javascript"):
            y = (
                para(
                    canvas,
                    54,
                    y,
                    504,
                    NAMES[lang] + ". " + data["entries"][lang]["reason"],
                    10.3,
                    15,
                )
                - 13
            )
        source(
            canvas,
            54,
            y,
            "All fixtures, individual timings, full control panel and correctness checks.",
            url + "/python/benchmarks/language-expansion",
        )
        assert y > 56
        footer(canvas, title, canvas.getPageNumber())

    if (leaf / "go").is_dir():
        from go_page import go_page
        go_page(canvas, leaf, title)
    if leaf.parent.name == "sorting":
        from public_page import public_pages, strengthened_page
        strengthened_page(canvas, leaf, title)
        public_pages(canvas, leaf, title)
    else:
        import sys
        sys.path.insert(0, str(leaf.parents[1] / "intervals/phase-window-counter/python/paper"))
        from public_page_intervals import paper as public_interval_paper
        public_interval_paper(canvas, leaf, title)
    runtime_page(canvas, leaf, title)


def runtime_page(canvas, leaf, title):
    import csv

    root = leaf.parents[1]
    folder = root / "sorting/exact-slot-sort/python/benchmarks/runtime-modes"
    with (folder / "summary.csv").open() as f:
        data = list(csv.DictReader(f))
    methods = {
        "exact-slot-sort": "dyadic-strict",
        "one-spill-sort": "dyadic-one-spill",
        "twin-bucket-sort": "dyadic-pair-buckets",
        "any-spacing-pair-sort": "spacing-pair-sort",
        "mean-width-pair-sort": "mean-width-pair-sort",
        "phase-window-counter": "phase-window",
        "anchor-mask-counter": "anchor-mask",
    }
    sorting = leaf.parent.name == "sorting"
    family, n = ("trace_seconds", 65536) if sorting else ("ordinary_alternating", 8192)
    cond = [r for r in data if r["family"] == family and int(r["n"]) == n]
    modes = [
        ("cpython", "CPython"),
        ("cython", "CPython + Cython"),
        ("pypy-interpreter", "PyPy interpreter"),
        ("pypy", "PyPy JIT"),
        ("ruby-interpreter", "CRuby interpreter"),
        ("ruby-yjit", "CRuby YJIT"),
        ("ruby-zjit", "CRuby ZJIT"),
        ("jruby-interpreter", "JRuby interpreter"),
        ("jruby-jit", "JRuby JIT"),
    ]
    y = header(canvas, "Execution modes", "Python and Ruby runtime sensitivity")
    desc = (
        "65,536 shuffled meter timestamps"
        if sorting
        else "8,192 presorted coordinates with alternating ordinary exclusions"
    )
    y = (
        para(
            canvas,
            54,
            y,
            500,
            "Matched observations on "
            + desc
            + ". Percent saved is the median of one minus candidate time divided by the fastest eligible competitor time in each paired observation. A negative value means the candidate took longer.",
            10.4,
            14,
        )
        - 17
    )
    text(canvas, 54, y, "Runtime", 8.6, "Helvetica-Bold")
    text(canvas, 198, y, "Source / compiled time", 8.6, "Helvetica-Bold")
    text(canvas, 326, y, "Percent saved", 8.6, "Helvetica-Bold")
    text(canvas, 430, y, "Winning pairs", 8.6, "Helvetica-Bold")
    y -= 6
    rule(canvas, y)
    relevant = {}
    for mode, label in modes:
        r = next(
            v for v in cond if v["mode"] == mode and v["method"] == methods[leaf.name]
        )
        relevant[mode] = r
        y -= 20
        text(canvas, 54, y, label, 9.4)
        text(canvas, 198, y, f"{float(r['median_nanoseconds']) / 1e6:.3f} ms", 9.2)
        text(canvas, 326, y, f"{float(r['median_percent_less_time']):+.1f}%", 9.3)
        text(canvas, 430, y, f"{r['wins']} / {r['pairs']}", 9.2)
    y -= 24
    if leaf.name == "mean-width-pair-sort":
        y = (
            para(
                canvas,
                54,
                y,
                500,
                "The table above measures the ordinary language API. For the same timestamp workload the optional native wrapper saved 53.2% on CPython (8/9 wins), 32.0% on CRuby with YJIT (9/9) and took 49.1% longer on PyPy with its JIT enabled (1/9). On CPython the separate stride-three workload retained nine wins in nine. The later comparison against identically wrapped progression and bitmap controls withdrew both language releases. The table records the earlier runtime panel.",
                10.3,
                14,
            )
            - 17
        )
    y = (
        para(
            canvas,
            54,
            y,
            500,
            "The Cython row compiles the unchanged Python algorithms with Python integer semantics. PyPy and JRuby were measured in separate processes with their language JIT enabled or disabled. CPython includes NumPy and CRuby includes Numo comparison methods in the sort experiments. The PyPy and JRuby panels use the controls available on those runtimes. Every sort includes complete output verification and every counter checks its exact answer outside or alongside the timed calls as specified by the harness.",
            10.3,
            14,
        )
        - 16
    )
    source(
        canvas,
        54,
        y,
        "Source, version information, costs, paired observations and all available controls.",
        "https://github.com/xdlbx/algorithms/tree/main/sorting/exact-slot-sort/python/benchmarks/runtime-modes",
    )
    footer(canvas, title, canvas.getPageNumber())
