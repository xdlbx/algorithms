"""Read the registered interval-study summaries for the common publication format."""
import csv
from pathlib import Path

MODES = {"cpython":"python","pypy":"python","cython":"python",
         "cruby":"ruby","ruby":"ruby","yjit":"ruby","zjit":"ruby","jruby":"ruby"}


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def entry(language, mode, source, w, capacity, worker, stage, groups, wins, ratio, time, leaders,
          representation="standard", comparison="independent", resolved=True):
    return dict(language=language, mode=mode, source=source, width=int(w), capacity=capacity, worker=worker,
                stage=stage, groups=int(groups), wins=int(wins), fraction=float(ratio), candidate_ns=float(time),
                leaders=leaders, representation=representation, comparison=comparison, resolved=int(resolved))


def cadence(leaf):
    base=leaf/"python/benchmarks"
    rows=[]
    for path in (base/"native/heldout/summary.csv",base/"rust-go/results/heldout/summary.csv"):
        for r in read(path):
            if r["method"] != "record-peak":
                continue
            for a in ("discovery","confirmation"):
                if not r[a+"_median_fraction"]:
                    continue
                rows.append(entry(r["language"],r["language"],r["family"].rsplit("_",2)[0],r["w"],r["c"],
                                  r["worker"],a,r[a+"_groups"],r[a+"_wins"],r[a+"_median_fraction"],
                                  r[a+"_candidate_ns"],r[a+"_fastest"],resolved=r[a+"_resolved"]=="1"))
    for r in read(base/"recorded-holdout/summary.csv"):
        if r["candidate"] == "excursion-fold":
            rows.append(entry(MODES[r["mode"]],r["mode"],r["source"],r["w"],r["c"],r["worker"],r["stage"],
                              r["groups"],r["wins"],r["fraction"],r["candidate_ns"],r["fastest"]))
    return rows


def peak(leaf):
    base=leaf/"python/benchmarks"
    rows=[]
    for r in read(base/"native/results/summary.csv"):
        if r["family"] in ("taxi","cluster") and r["method"] == "rank-hit":
            for a in ("discovery","confirmation"):
                rows.append(entry(r["language"],r["language"],r["family"],r["w"],"",r["worker"],a,r[a+"_groups"],
                                  r[a+"_wins"],r[a+"_fraction"],r[a+"_candidate_ns"],r[a+"_fastest"]))
    for language in ("rust", "go"):
        for r in read(base / f"{language}-study/results/summary.csv"):
            if r["candidate"] == "rank-sectors":
                rows.append(entry(language, language, r["source"], r["w"], "", r["worker"], r["stage"],
                                  r["groups"], r["wins"], r["median_candidate_over_fastest"],
                                  r["candidate_ns"], r["leaders"]))
    for r in read(base/"interpreted/summary.csv"):
        rows.append(entry(MODES[r["mode"]],r["mode"],r["source"],r["w"],"",r["worker"],r["stage"],r["groups"],
                          r["wins"],r["fraction"],r["candidate_ns"],r["fastest"]))
    return rows


def raster(leaf):
    base=leaf/"python/benchmarks"
    rows=[]
    for path, campaign in [(base/"native/results/summary.csv","primary"),(base/"native/explicit-streams/results/summary.csv","challenge"),(base/"native/packaged-reattest/results/summary.csv","package")]:
        if not path.exists(): continue
        for r in read(path):
            for a in ("discovery","confirmation"):
                rows.append(entry(r["language"],r["language"],"taxi",r["w"],"",campaign+"-"+r["worker"],a,
                                  r[a+"_groups"],r[a+"_wins"],r[a+"_fraction"],r[a+"_candidate_ns"],r[a+"_fastest"]))
    for path, campaign in [(base/"rust-study/results/summary.csv","primary"),(base/"rust-study/packaged-reattest/summary.csv","package")]:
        if not path.exists():continue
        for r in read(path):
            rows.append(entry("rust","rust","taxi",r["w"],"",campaign+"-"+r["worker"],r["stage"],r["groups"],
                              r["wins"],r["median_candidate_over_fastest"],r["candidate_ns"],r["leaders"],comparison=r["panel"]))
    for r in read(base / "rust-study/literal-stream-challenge/results/summary.csv"):
        rows.append(entry("rust", "rust", "taxi", r["w"], "", "literal-"+r["worker"], r["month"],
                          r["dates"], r["wins"], r["median_paired_ratio"], float(r["median_candidate_us"])*1000,
                          r["leading_methods"], comparison=r["panel"]))
    for r in read(base/"bindings/summary.csv"):
        if r["candidate"]=="native-rank":
            rows.append(entry(MODES[r["mode"]],r["mode"],"taxi",r["w"],"",r["worker"],r["stage"],r["groups"],
                              r["wins"],r["fraction"],r["candidate_ns"],r["fastest"],r["representation"]))
    return rows


def write_measurements(leaf):
    rows={"rank-raster-profile":raster,"peak-pair-profile":peak,"cadence-fold-counter":cadence}[leaf.name](leaf)
    with (leaf/"python/paper/comparisons.csv").open("w",newline="") as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator="\n")
        out.writeheader();out.writerows(rows)
