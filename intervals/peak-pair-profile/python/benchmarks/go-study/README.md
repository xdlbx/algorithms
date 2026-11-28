# Go retrospective on Peak Pair Profile

The public Go candidate won **4 of 192 paired worker/query races**, all on the 60-second Google cluster setting. No workload and width met the research threshold. The complete responses matched the public answers on every call. These are the same February and October 2019 taxi dates and 2011 Google cluster event blocks previously used to develop and evaluate other ports.

| Dataset | Width in its native unit | Worker/query wins | Range of worker/arm median time ratios |
|---|---:|---:|---:|
| Google cluster, microseconds | 1,000,000 | 0/32 | 4.27–4.88 |
| Google cluster, microseconds | 5,000,000 | 0/32 | 4.72–5.54 |
| Google cluster, microseconds | 60,000,000 | 4/32 | 1.95–2.37 |
| NYC taxi, seconds | 60 | 0/32 | 9.20–10.82 |
| NYC taxi, seconds | 300 | 0/32 | 10.14–11.37 |
| NYC taxi, seconds | 900 | 0/32 | 11.01–12.75 |

Each ratio is candidate time divided by the fastest eligible Go method on the same query. Group medians use eight physical observations. Each source has 16 separately defined physical inputs. Two fresh workers repeat both eight-group arms. The panel checked 96 complete responses, collecting 2,144 method observations and 43,698 measured calls on one Apple M1 Pro. The benchmark runs one goroutine, with GOMAXPROCS set to 1 and the standard garbage collector enabled. The summary also reports unsectored rank selection and aligned-pair pruning as secondary comparisons. The decision applies to the public marked-rank/sector implementation.

The comparators include unsectored marked ranks, two aligned-pair strategies, threshold windows, a chronological folded envelope, isolated-cluster pruning, a point sweep, a static aligned table, direct physical enumeration where eligible, and two compact-coordinate methods. The dense last-rank method led on every taxi query. The two compact methods were added prospectively to this **retrospective port study** after the later Rank Raster work had exposed those alternatives. [Matched historical control set](results/matched-historical-controls.csv) shows a sensitivity analysis excluding those two methods. The full panel determines the table above. The build copies the production package unchanged into a temporary study module, adding the study-only control and worker sources.

[Worker and grouped results](results/summary.csv) · [per-date winners](results/paired.csv) · [exact protocol](study/PLAN.md) · [public data and oracle](../corpus/)

To repeat the study from the repository root, regenerate the public fixture binaries with the corpus guide and run the following commands. The recorded run used Go 1.27.4. Go 1.22 or later, Python 3 and a Unix-like advisory file lock are sufficient.

```sh
leaf=intervals/peak-pair-profile
study="$leaf/python/benchmarks/go-study"
out=/tmp/peak-go-study
mkdir -p "$out"
python3 "$study/study/run.py" "$leaf/go" "$leaf/python/benchmarks/corpus/fixtures" . "$out" "$out/timing.lock"
python3 "$study/study/summarize.py" "$out"
python3 "$study/study/audit.py" "$leaf/python/benchmarks/corpus/fixtures" "$out"
```
