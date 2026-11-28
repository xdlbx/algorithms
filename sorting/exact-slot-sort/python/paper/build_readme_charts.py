#!/usr/bin/env python3
"""Build the six README figures from raw timings. Requires Python 3.9+ and Pillow.

Run this file from any working directory. Pass a leaf slug to rebuild one figure.
Use --update-readmes to refresh the figures' Markdown captions and source links.
"""
import argparse
import csv
import math
import os
from collections import defaultdict
from pathlib import Path
from statistics import median
from PIL import Image, ImageDraw, ImageFont

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[4]
LANGUAGES = ("python", "java", "rust", "ruby")
TITLES = {"python":"Python", "java":"Java", "rust":"Rust", "ruby":"Ruby"}
STUDIES = {
    "exact-slot-sort": ("Exact Slot Sort", "dyadic-strict"),
    "one-spill-sort": ("One-Spill Sort", "dyadic-one-spill"),
    "twin-bucket-sort": ("Twin-Bucket Sort", "dyadic-pair-buckets"),
    "any-spacing-pair-sort": ("Any-Spacing Pair Sort", "spacing-pair-sort"),
    "mean-width-pair-sort": ("Mean-Width Pair Sort", "mean-width-pair-sort"),
    "phase-window-counter": ("Phase Window Counter", "phase-window-counter"),
}
CANDIDATES = {method for _, method in STUDIES.values()}
SORT_FAMILIES = {
    "aligned_jitter":"Aligned jitter", "half_shift":"Half-cell shift",
    "nondyadic_jitter":"Jitter, spacing 7,501", "nondyadic_triple":"Forced triple, spacing 5",
    "one_late":"One late collision", "two_late":"Two late collisions",
    "many_pairs":"Many disjoint pairs", "one_triple":"One triple",
    "dense":"Dense distinct", "stride_three":"Stride three", "uniform64":"Uniform uint64",
    "low_cardinality":"Low cardinality", "sorted":"Already sorted", "reverse":"Reverse order",
    "nearly_sorted":"1% adjacent swaps", "skewed_outliers":"Skew + outliers",
    "trace_minutes":"Meter clock, minutes", "trace_seconds":"Meter clock, seconds",
    "trace_voltage":"Measured voltage",
}
PHASE_FAMILIES = {
    "shared_window":"Shared window", "disjoint_windows":"Disjoint windows",
    "duplicate_cluster":"Duplicate cluster", "wide_gaps":"Wide gaps",
    "sparse_exclusions":"Sparse exclusions", "dense_exclusions":"Dense exclusions",
    "mixed_arcs":"Mixed arcs", "tiny_width":"Tiny width",
    "trillion_width":"Trillion width", "trace_clock":"Clock trace",
}
METHODS = {
    "numpy-bounded-histogram-or-stable-list-roundtrip":"NumPy histogram / stable",
    "numpy-heapsort-list-roundtrip":"NumPy heapsort",
    "numpy-quicksort-list-roundtrip":"NumPy quicksort",
    "numpy-stable-list-roundtrip":"NumPy stable sort",
    "python-list-sort":"list.sort", "byte-lsd-radix":"Byte LSD radix",
    "compressed-counting":"Compressed counting", "jdk-arrays-parallel-sort":"JDK parallel sort",
    "jdk-arrays-sort":"JDK sequential sort", "fastutil-radix":"fastutil radix",
    "jdk-sort-rotate":"JDK sort + rotate", "matched-bucket":"Matched bucket",
    "radsort-0.1.1":"radsort", "std-stable":"Rust stable sort", "std-unstable":"Rust unstable sort",
    "numo-uint64-array-roundtrip":"Numo round trip", "ruby-array-sort":"Array#sort!",
    "ruby-prescan-array-sort":"Ruby prescan + sort", "ruby-tally-sort":"Ruby tally sort",
    "dense-difference":"Dense difference", "full-event-sweep":"Full event sweep",
    "integer-bitset":"Integer bitset", "bitset":"Bitset", "sparse-event-sweep":"Sparse event sweep",
    "direct-binning":"Direct binning", "direct-enumeration":"Direct enumeration",
    "key-occupancy-sweep":"Key occupancy sweep",
}

def raw_paths(phase):
    if phase:
        base = ROOT / "intervals/phase-window-counter"
        return {lang:base/lang/"timings.csv" for lang in LANGUAGES}
    base = ROOT / "sorting/exact-slot-sort"
    return {lang:base/lang/"benchmarks/timings.csv" for lang in LANGUAGES}

def read_results(slug, sources):
    phase = slug == "phase-window-counter"
    size = 8192 if phase else 65536
    families = PHASE_FAMILIES if phase else SORT_FAMILIES
    sample_count = 4 if phase else 5
    candidate = STUDIES[slug][1]
    rows = []
    for lang, source in sources.items():
        records = defaultdict(lambda:defaultdict(dict))
        with source.open() as f:
            for r in csv.DictReader(f):
                if int(r["n"]) != size:
                    continue
                assert r["language"] == lang
                samples = records[r["family"]][r["method"]]
                rep = int(r["rep"])
                assert rep not in samples
                samples[rep] = int(r["elapsed_ns"])
        assert set(records) == set(families)
        for family in families:
            methods = records[family]
            cand = methods[candidate]
            controls = [m for m in methods if m not in CANDIDATES and not m.endswith("-native")]
            assert len(cand) == sample_count and all(methods[m].keys() == cand.keys() for m in controls)
            best = min(controls, key=lambda m:(median(methods[m].values()), m))
            baseline = methods[best]
            zero = sum(t == 0 for t in cand.values())
            assert all(t >= 0 for t in cand.values()) and all(t >= 0 for t in baseline.values())
            ratio = None if zero else median(baseline[i] / cand[i] for i in cand)
            rows.append(dict(language=lang, family=family, n=size, pairs=sample_count, candidate=candidate,
                             baseline=best, candidate_median_ns=median(cand.values()),
                             baseline_median_ns=median(baseline.values()), paired_median=ratio,
                             zero_candidate=zero))
    return rows

def cross_check(paper, phase, rows):
    source = paper / ("best-baselines.csv" if phase else "comparison.csv")
    with source.open() as f:
        old = {(r["language"], r["family"], int(r["n"])):r for r in csv.DictReader(f)}
    for r in rows:
        other = old[r["language"],r["family"],r["n"]]
        assert r["baseline"] == other["baseline"]
        field = "median_paired_baseline_over_candidate" if phase else "paired_median"
        if r["paired_median"] is None:
            assert other[field] == "" and int(other["zero_candidate"]) > 0
        else:
            assert math.isclose(r["paired_median"], float(other[field]), rel_tol=1e-12)
        for which in ("candidate", "baseline"):
            other_value = float(other[which + ("_median_ns" if phase else "_ns")])
            assert math.isclose(r[which+"_median_ns"], other_value * (1 if phase else r["n"]), rel_tol=1e-12)

def font(size, bold=False):
    filenames = ("/System/Library/Fonts/Supplemental/Arial" + (" Bold.ttf" if bold else ".ttf"),
                 "DejaVuSans" + ("-Bold.ttf" if bold else ".ttf"))
    for name in filenames:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans for chart labels")

def color(r):
    if r is None:
        return "#e5e9ed"
    if r == 1:
        return "#f4f3ed"
    end = (118, 190, 181) if r > 1 else (235, 169, 141)
    start = (244, 248, 245) if r > 1 else (251, 245, 238)
    weight = min(1, abs(math.log2(max(r, 0.000001))) / 3)
    return tuple(round(a + (b-a)*weight) for a,b in zip(start,end))

def ratio_text(r):
    if r is None:
        return "Timer limit"
    if 0 < r < .01:
        return f"{r:.2g}×"
    if 0 < abs(r-1) < .00005:
        return ">1.0000×" if r > 1 else "<1.0000×"
    if 0 < abs(r-1) < .005:
        return f"{r:.4f}×"
    if r >= 100:
        return f"{r:,.0f}×"
    return f"{r:.2f}×"

def draw_chart(path, slug, rows):
    phase = slug == "phase-window-counter"
    families = PHASE_FAMILIES if phase else SORT_FAMILIES
    foot = "Zero-duration candidate calls mask the Rust disjoint-window ratio." if phase else "Python list and Ruby Array comparisons include conversion costs for typed-library controls."
    draw_comparison_grid(path, STUDIES[slug][0], rows, families, METHODS, foot)


def draw_comparison_grid(path, study_title, rows, families, methods, foot, masked_label="Timer limit"):
    lookup = {(r["language"],r["family"]):r for r in rows}
    width, left, margin, col, row, top = 1200, 238, 24, 234, 56, 177
    height = top + row*len(families) + 53
    img = Image.new("RGB", (width,height), "white")
    d = ImageDraw.Draw(img)
    ink, muted = "#152f3c", "#405862"
    def label(x,y,text,size,bold=False,anchor="lm",limit=None):
        f = font(size,bold)
        if limit:
            assert d.textlength(text,font=f) <= limit, text
        d.text((x,y),text,font=f,fill=ink if bold else muted,anchor=anchor)
    d.rectangle((0,0,width,7),fill="#216c69")
    label(margin,42,study_title,36,True)
    size = rows[0]["n"]
    label(margin,83,f"All {len(families)} input families at {size:,} keys  •  {rows[0]['pairs']} paired fixtures per cell",23)
    label(margin,119,"Baseline time ÷ candidate time. Above 1× favors the candidate. Below 1× favors the named baseline.",21)
    label(margin,158,"Input family",21,True)
    for j,lang in enumerate(LANGUAGES):
        label(left+col*(j+.5),158,TITLES[lang],22,True,"mm")
    for i,(family,title) in enumerate(families.items()):
        y = top + row*i
        d.line((margin,y,width-margin,y),fill="#d2dcdd")
        label(margin,y+row/2,title,18,True,limit=left-margin-4)
        for j,lang in enumerate(LANGUAGES):
            x = left+col*j
            r = lookup[lang,family]
            val = r["paired_median"]
            d.rounded_rectangle((x+2,y+3,x+col-2,y+row-3),radius=4,fill=color(val))
            label(x+col/2,y+18,masked_label if val is None else ratio_text(val),22,True,"mm",col-8)
            label(x+col/2,y+39,methods[r["baseline"]],16,False,"mm",col-8)
    label(margin,height-26,foot,17)
    img.save(path,optimize=True)

def write_readme(leaf, phase, rows, sources):
    def link(path):
        return Path(os.path.relpath(path, leaf)).as_posix()
    paper = leaf/"python/paper"
    title = STUDIES[leaf.name][0]
    kept = [r["paired_median"] for r in rows if r["paired_median"] is not None]
    wins, losses = sum(x>1 for x in kept), sum(x<1 for x in kept)
    ties, masked = len(kept)-wins-losses, len(rows)-len(kept)
    counts = f"The candidate was faster in {wins} cells, slower in {losses}"
    counts += f" and tied in {ties}." if ties else "."
    if masked:
        counts += f" One timer-limited cell is shaded gray."
    scope = ("Each fixture used the panel of baselines recorded for its size and grid width. The Rust supplement separately measures short calls in warm batches."
             if phase else "Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.")
    text = [
        "<!-- readme-comparison:start -->",
        f"[![{title} against the fastest measured baseline for each language and input family]({link(paper/'readme-comparison.png')})]({link(paper/'readme-comparison.png')})",
        f"Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to {title}. {counts} {scope}",
        " · ".join([f"[Chart values]({link(paper/'readme-comparison.csv')})", f"[Chart source]({link(SCRIPT)})"] +
                   [f"[{TITLES[lang]} timings]({link(path)})" for lang,path in sources.items()] +
                   ([f"[Rust short-call batches]({link(leaf/'rust/short-call-batches.csv')})"] if phase else [])),
        "<!-- readme-comparison:end -->",
    ]
    block = "\n\n".join(text)
    path = leaf/"README.md"
    content = path.read_text()
    start, end = text[0], text[-1]
    if start in content:
        assert content.count(start) == content.count(end) == 1
        a, rest = content.split(start, 1)
        _, b = rest.split(end,1)
        new = a + block + b
    else:
        anchor = "Given sorted " if phase else "This is a sorting algorithm"
        group = next(part for part in content.split("\n\n") if anchor in part)
        new = content.replace(group+"\n\n", group+"\n\n"+block+"\n\n", 1)
    if new != content:
        path.write_text(new)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", nargs="?", choices=list(STUDIES))
    parser.add_argument("--update-readmes", action="store_true")
    args = parser.parse_args()
    for slug in ([args.slug] if args.slug else STUDIES):
        phase = slug == "phase-window-counter"
        leaf = ROOT/("intervals" if phase else "sorting")/slug
        paper = leaf/"python/paper"
        sources = raw_paths(phase)
        rows = read_results(slug,sources)
        cross_check(paper,phase,rows)
        with (paper/"readme-comparison.csv").open("w",newline="") as f:
            writer = csv.DictWriter(f,fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        draw_chart(paper/"readme-comparison.png",slug,rows)
        if args.update_readmes:
            write_readme(leaf,phase,rows,sources)
        print(f"{slug}: {len(rows)} checked cells")
if __name__ == "__main__":
    main()
