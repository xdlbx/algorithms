"""Render the Go port's paired replication experiments and limitations."""
import csv
import json
from pathlib import Path
from paper_style import comparison_plot, footer, header, para, source

def go_page(canvas, leaf, title):
    root = leaf.parents[1]
    sorting = leaf.parent.name == "sorting"
    base = root / ("sorting/exact-slot-sort/go/study" if sorting else "intervals/anchor-mask-counter/go/study")
    method = leaf.name if sorting else leaf.name.removesuffix("-counter")
    with (base/"comparisons.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["method"] == method]
    n = 4096 if sorting else 8192
    chosen = ("nondyadic_triple","one_late","two_late","trace_seconds","stride_three","uniform64","aligned_jitter") if sorting else ("broad_shared","early_ordinary","early_wrap","late_wrap","no_short_empty","ordinary_alternating","ordinary_contiguous")
    versions = ("confirmation",) if sorting else ("primary","interior-holes")
    by_family = {r["family"]:r for r in rows if int(r["n"])==n and r["panel"] in versions}
    table=[]
    for fam in chosen:
        r=by_family[fam]; ratio=1/float(r["paired_median_fraction"])
        cost=float(r["method_median_ns"])/1000
        table.append((fam.replace("_"," "),None if r["short_call_sensitive"]=="1" else ratio,
                      r["fastest_other"],f"{cost:.2f}"))
    y=header(canvas,"Language replication","Go performance")
    subtitle=(f"The first Go panel timed five independent fixtures in each of 44 sorting cells. Its independent confirmation timed nine inputs in each of eighteen cells. The rows below show {n:,} keys." if sorting else f"The Go study timed 28 original and eight supplemental family/size cells. All comparisons used identical presorted keys and included each method's setup cost. The rows below show {n:,} keys.")
    y=para(canvas,54,y,505,subtitle,10.5,14)-22
    y=comparison_plot(canvas,y,table,"Candidate (µs)",row_height=23)
    y=para(canvas,54,y-7,502,"The marker is the reciprocal of median candidate time divided by each fixture's fastest eligible competitor time. Values above one favor the candidate. The control name identifies the method with the best median time in that cell. The two ways of selecting a control can give different ratios.",9.9,14)-22
    audit=json.loads((leaf/"python/paper/eligibility.json").read_text())
    y=para(canvas,54,y,505,"Release decision. "+audit["entries"]["go"]["reason"],10.5,15)-18
    source(canvas,54,y,"All measured inputs, comparator implementations, per-repetition timings and sorted-output checks.",
           "https://github.com/xdlbx/algorithms/tree/main/"+str(base.relative_to(root)).replace("\\","/"))
    footer(canvas,title,canvas.getPageNumber())
