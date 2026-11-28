"""Aggregate fresh-seed companion measurements, preserving container contracts."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
CANDIDATES = {"dyadic-strict", "dyadic-one-spill", "dyadic-pair-buckets", "spacing-pair-sort", "mean-width-pair-sort"}
MEAN = "mean-width-pair-sort"
LANGS = ("cpp","java","rust","python","ruby")
FAMILIES = ("uci_seconds_1000_holes","jitter_1000_holes","single_distant_outlier")
PANELS = {"cpp":14,"java":12,"rust":10,"python":14,"ruby":10}
PRETTY = dict(cpp="C++",java="Java",rust="Rust",python="Python",ruby="Ruby")
SHORT_FAMILY = dict(uci_seconds_1000_holes="UCI seconds",jitter_1000_holes="Tight jitter",single_distant_outlier="Outlier")


def write(path, records):
    with path.open("w",newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=records[0].keys())
        out.writeheader()
        out.writerows(records)


def main(raw, dest):
    dest.mkdir(parents=True, exist_ok=True)
    summaries, comparisons, routes = [], [], []
    for language in LANGS:
        with (raw/f"{language}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 3*5*PANELS[language]
        samples = defaultdict(dict)
        decisions = defaultdict(Counter)
        for row in rows:
            assert int(row["n"])==60000 and row["language"] == language and row.get("verified","yes")=="yes"
            family,method,rep = row["family"],row["method"],int(row["rep"])
            assert family in FAMILIES and 1<=rep<=5 and rep not in samples[family,method]
            samples[family,method][rep]=int(row["elapsed_ns"])/60000
            decisions[family,method][row["route"]]+=1
        for family in FAMILIES:
            times={m:by_rep for (f,m),by_rep in samples.items() if f==family}
            assert len(times)==PANELS[language] and all(set(t)==set(range(1,6)) for t in times.values())
            med={m:median(t.values()) for m,t in times.items()}
            matched=[m for m in times if m not in CANDIDATES and not m.endswith("-native")]
            typed=[m for m in times if m not in CANDIDATES and m.endswith("-native")]
            best=min(matched,key=med.get)
            by_rep=[times[best][r]/times[MEAN][r] for r in range(1,6)]
            counts=decisions[family,MEAN]
            accepted=counts["pairs"]+counts["placed"]
            assert accepted==(0 if family=="single_distant_outlier" else 5)
            comparisons.append(dict(language=language,family=family,n=60000,method=MEAN,reps=5,
                median_ns_per_key=med[MEAN],matching_baseline=best,baseline_median_ns_per_key=med[best],
                baseline_over_candidate_ratio_of_medians=med[best]/med[MEAN],paired_min=min(by_rep),
                paired_median=median(by_rep),paired_max=max(by_rep),fast_path_count=accepted,
                measured_count=5,fast_path_fraction=accepted/5,
                fastest_typed=min(typed,key=med.get) if typed else "",
                typed_median_ns_per_key=min(med[m] for m in typed) if typed else ""))
            for method in sorted(times):
                vals=times[method].values()
                contract="typed_array" if method in typed else "ordinary_mutable_input"
                summaries.append(dict(language=language,family=family,n=60000,method=method,contract=contract,
                    reps=5,median_ns_per_key=med[method],min_ns_per_key=min(vals),max_ns_per_key=max(vals)))
                for route,count in sorted(decisions[family,method].items()):
                    routes.append(dict(language=language,family=family,method=method,route=route,
                                       count=count,total=5,fraction=count/5))
    write(dest/"method-summary.csv",summaries)
    write(dest/"comparison.csv",comparisons)
    write(dest/"route-counts.csv",routes)
    lines=["# Mean-width companion timings","",
           "Median ns/key across five measured shuffled inputs per case. Each cell compares Mean-Width Pair Sort with the quickest noncandidate baseline accepting and returning the same container type. The baseline/candidate ratio exceeds one when the candidate finished sooner. Typed-only NumPy and Numo times are in comparison.csv.","",
           "| Language | Workload | Mean-width | Baseline | Baseline ns/key | Ratio | Fast paths |",
           "| --- | --- | ---: | --- | ---: | ---: | ---: |"]
    for r in comparisons:
        lines.append(f"| {PRETTY[r['language']]} | {SHORT_FAMILY[r['family']]} | {r['median_ns_per_key']:.2f} | `{r['matching_baseline']}` | {r['baseline_median_ns_per_key']:.2f} | {r['baseline_over_candidate_ratio_of_medians']:.2f}× | {r['fast_path_count']}/5 |")
    (dest/"results.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"raw",
         Path(sys.argv[2]) if len(sys.argv)>2 else HERE)
