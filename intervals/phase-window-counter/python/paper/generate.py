#!/usr/bin/env python3
"""Validate the four timing sources and regenerate all numeric paper material."""
import csv
import hashlib
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import shutil
from collections import defaultdict

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
LANGUAGES = {"python":384, "ruby":384, "java":468, "rust":468}
SIZES = (1024, 8192, 32768)
CANDIDATE = "phase-window-counter"
FAMILIES = {
    "shared_window": "Shared window", "disjoint_windows": "Disjoint windows",
    "duplicate_cluster": "Triplicate", "wide_gaps": "Wide gaps",
    "sparse_exclusions": "Sparse holes", "dense_exclusions": "Dense holes",
    "mixed_arcs": "Mixed arcs", "tiny_width": "Tiny width",
    "trillion_width": "Trillion width", "trace_clock": "Clock trace",
}
LARGE = {"wide_gaps", "shared_window", "dense_exclusions", "trillion_width"}
LABEL = {"full-event-sweep":"E", "sparse-event-sweep":"E", "dense-difference":"D",
         "bitset":"B", "integer-bitset":"B", "direct-binning":"P", "direct-enumeration":"P",
         "key-occupancy-sweep":"K"}
def write_csv(name, rows):
    with (HERE/name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
def tex_number(x):
    if x < 0.01:
        return f"{x:.4f}".rstrip("0")
    if x < 0.1:
        return f"{x:.3f}"
    if x >= 1000:
        return f"{x/1000:.1f}k"
    if x >= 100:
        return f"{x:.0f}"
    if x >= 10:
        return f"{x:.1f}"
    return f"{x:.2f}"
def color(x):
    z = math.log2(x)
    target = (12, 96, 91) if z>=0 else (151, 70, 34)
    t = min(1, abs(z)/3) ** 0.66
    rgb = tuple(round(249+(c-249)*t) for c in target)
    ink = "white" if sum(a*b for a,b in zip(rgb,(.213,.715,.072)))<140 else "ink"
    return "".join(f"{i:02X}" for i in rgb), ink
def heat_cell(record):
    value = record["median_paired_baseline_over_candidate"]
    if value is None:
        return r"\textcolor{muted}{limit}"
    fill, ink = color(float(value))
    return (r"\cellcolor[HTML]{%s}\textcolor{%s}{\sffamily\bfseries %s"
            r"\hspace{1pt}{\tiny %s}}" % (fill, ink, tex_number(float(value)), LABEL[record["baseline"]]))
def heatmap(records, lang):
    rows=[r"\begin{tabular}{@{}lrrr@{}}",
          r"\toprule Workload & 1,024 & 8,192 & 32,768 \\ \midrule"]
    for family,title in FAMILIES.items():
        cells=[]
        for size in SIZES:
            rec=records.get((lang,family,size))
            cells.append(heat_cell(rec) if rec else r"\textcolor{muted}{--}")
        rows.append(title+" & "+" & ".join(cells)+r" \\")
    rows.append(r"\bottomrule\end{tabular}")
    return "\n".join(rows)
def summarize():
    comparisons=[]
    strongest={}
    blocks=defaultdict(dict)
    manifest=[]
    for lang, expected in LANGUAGES.items():
        path=STUDY/lang/"timings.csv"
        with path.open(newline="") as f: rows=list(csv.DictReader(f))
        assert len(rows)==expected, (lang, len(rows))
        manifest.append({"language":lang,"rows":len(rows),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
        groups=defaultdict(lambda: defaultdict(dict))
        for r in rows:
            assert r["language"]==lang and ("verified" not in r or r["verified"]=="yes")
            family, size, rep, method = r["family"], int(r["n"]), int(r["rep"]), r["method"]
            assert family in FAMILIES and size in SIZES and (size<32768 or family in LARGE)
            assert method==CANDIDATE or method in LABEL
            assert rep in range(1,5) and rep not in groups[family,size][method]
            t=int(r["elapsed_ns"])
            assert t>=0
            groups[family,size][method][rep]=t
            ident=(family,size,rep)
            values=(int(r["w"]),int(r["c"]),int(r["result"]))
            if ident in blocks[lang]: assert values==blocks[lang][ident]
            blocks[lang][ident]=values
        assert len(groups)==24 and len(blocks[lang])==96
        for (family,n), methods in groups.items():
            assert all(set(v)=={1,2,3,4} for v in methods.values())
            cand=methods[CANDIDATE]
            stats=[]
            for method, obs in methods.items():
                if method==CANDIDATE: continue
                paired=[obs[i]/cand[i] for i in (1,2,3,4) if cand[i]>0]
                complete=len(paired)==4
                stats.append(dict(language=lang,family=family,n=n,
                    w=blocks[lang][family,n,1][0],c=blocks[lang][family,n,1][1], baseline=method,pairs=4,
                    candidate_median_ns=statistics.median(cand.values()),baseline_median_ns=statistics.median(obs.values()),
                    median_paired_baseline_over_candidate=statistics.median(paired) if complete else None,
                    paired_min=min(paired) if complete else None,paired_max=max(paired) if complete else None,
                    zero_candidate=sum(t==0 for t in cand.values()),
                    candidate_wins=sum(cand[i]<obs[i] for i in cand),ties=sum(cand[i]==obs[i] for i in cand)))
            best=min(stats,key=lambda z:(z["baseline_median_ns"],z["baseline"]))
            strongest[lang,family,n]=best
            comparisons.extend(stats)
    assert all(mapping==blocks["python"] for mapping in blocks.values()), "cross-language results differ"
    assert len(comparisons)==330 and len(strongest)==96
    ordering=lambda z:(list(LANGUAGES).index(z["language"]),list(FAMILIES).index(z["family"]),z["n"],z["baseline"])
    write_csv("method-comparisons.csv",sorted(comparisons,key=ordering))
    write_csv("best-baselines.csv",sorted(strongest.values(),key=ordering))
    write_csv("source-checksums.csv",manifest)
    tex=[]
    for lg in LANGUAGES:
        tex.append(r"\expandafter\def\csname heat%s\endcsname{%s}" % (lg,heatmap(strongest,lg)))
    for pair, langs in (("Interpreted",("python","ruby")),("Compiled",("java","rust"))):
        tab=[r"\begin{tabular*}{\linewidth}{@{}l@{\extracolsep{\fill}}llrrr@{}}",
             r"\toprule Runtime & Workload & Comparator & Counter ($\mu$s) & Comparator ($\mu$s) & Paired ratio \\ \midrule"]
        for j,lg in enumerate(langs):
            if j: tab.append(r"\addlinespace[3pt]")
            for fam in ("wide_gaps","shared_window","dense_exclusions","trillion_width"):
                rec=strongest[lg,fam,32768]
                tab.append(f"{lg.title()} & {FAMILIES[fam]} & {LABEL[rec['baseline']]} & "
                           f"{rec['candidate_median_ns']/1000:,.1f} & {rec['baseline_median_ns']/1000:,.1f} & "
                           f"{rec['median_paired_baseline_over_candidate']:.2f}" + r"\, $\times$ \\")
        tab.append(r"\bottomrule\end{tabular*}")
        tex.append(r"\expandafter\def\csname table%s\endcsname{%s}" % (pair,"\n".join(tab)))
    supplement=STUDY/"rust"/"short-call-batches.csv"
    with supplement.open(newline="") as f: batches=list(csv.DictReader(f))
    assert len(batches)==44
    times=defaultdict(lambda:defaultdict(dict))
    for row in batches:
        family=row["family"]
        n,rep,calls,elapsed=map(int,(row["n"],row["rep"],row["batch_calls"],row["batch_elapsed_ns"]))
        assert elapsed>=1_000_000 and calls>0 and int(row["result"])==blocks["rust"][family,n,rep][2]
        assert abs(float(row["ns_per_call"])-elapsed/calls)<0.000001
        assert rep not in times[family][row["method"]]
        times[family][row["method"]][rep]=elapsed/calls
    batch_stats=[]
    for family,methods in sorted(times.items()):
        cand=methods[CANDIDATE]; bit=methods["bitset"]
        assert set(cand)==set(bit)=={1,2,3,4}
        assert all(bit[i]==min(v[i] for name,v in methods.items() if name!=CANDIDATE) for i in cand)
        batch_stats.append(dict(family=family,baseline="bitset",fixtures=len(cand),
            candidate_median_ns_per_call=statistics.median(cand.values()),
            baseline_median_ns_per_call=statistics.median(bit.values()),
            median_paired_baseline_over_candidate=statistics.median(bit[i]/cand[i] for i in cand)))
    write_csv("supplement-summary.csv",batch_stats)
    (HERE/"figures.tex").write_text("\n".join(tex)+"\n")
    return strongest,comparisons

def check_large_cases():
    expected = {
        "nonwrapping-pairs": (37, 1, 9),
        "translated-pairs-near-uint64-max": (37, 1, 13),
        "minute-clock-in-seconds": (60, 1, 60),
        "duplicate-triplet-at-tail": (257, 2, 0),
        "capacity-covers-all-full-width": (2**64 - 1, 2**20, 2**64 - 1),
        "two-incompatible-windows": (37, 1, 0),
    }
    with (STUDY / "python/benchmarks/large-inputs/checks.csv").open(newline="") as f:
        cases = list(csv.DictReader(f))
    assert len(cases) == len(expected) and {r["family"] for r in cases} == set(expected)
    for case in cases:
        assert int(case["n"]) == 2**20
        assert tuple(int(case[k]) for k in ("width", "capacity", "expected")) == expected[case["family"]]
        assert all(case[lang] == case["expected"] for lang in LANGUAGES)
        assert len(bytes.fromhex(case["input_sha256"])) == 32

if __name__=="__main__":
    check_large_cases()
    strongest,comparisons=summarize()
    for lang in LANGUAGES:
        rec=[r for r in strongest.values() if r["language"]==lang]
        print(lang,"lowest-median",sum(r["candidate_median_ns"] < r["baseline_median_ns"] for r in rec),
              "paired > 1",sum((r["median_paired_baseline_over_candidate"] or 0)>1 for r in rec))
        print("32k",[(r["family"],r["baseline"],round(r["candidate_median_ns"]/1000,1),
             round(r["baseline_median_ns"]/1000,1),round(r["median_paired_baseline_over_candidate"],2)) for r in rec if r["n"]==32768])
    if "--pdf" in sys.argv:
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(["tectonic","--outdir",out,"paper.tex"],cwd=HERE,check=True)
            shutil.copy2(Path(out)/"paper.pdf",STUDY/"Phase-Window-Counter.pdf")
