# Java Anchor on twelve later meter months

Two freshly started, separately warmed JVMs each ran all eleven methods on January–June 2009 and January–June 2010. Months and controls were fixed before these timings. Across the four worker/year groups, the median paired time saving was 28–41%, using the fastest eligible rival on each monthly recording. It lost to another control on the same January 2009 recording in both JVMs. [Protocol](../PLAN.md) · [Recorded medians and wins](summary.csv) · [Per-month timings and digests](paired.csv)

| Worker | 2009 median candidate/fastest | 2009 wins | 2010 median candidate/fastest | 2010 wins |
|---|---:|---:|---:|---:|
| 1 | 0.667 | 5/6 | 0.606 | 6/6 |
| 2 | 0.719 | 5/6 | 0.595 | 6/6 |

In January 2009 five offsets were valid. The bitset beat Anchor in worker 1 (3,656 vs 5,010 ns), and dense difference beat it in worker 2 (3,641 vs 3,822 ns). On the other eleven later months, Anchor beat every competitor in both processes. Seven of the twelve new queries had zero valid offsets. The other five had two, four or five. All 24 paired timings cleared the study’s resolution checks. Both direct phase enumeration and an independent physical-bin event sweep agreed on every expected count. Each worker returned that count for all eleven methods. [Worker 1 raw batches](worker1.csv) · [Worker 2](worker2.csv)

The original predeclared discovery panel still has five wins among six months. The lost observation was January 2007, on which the bitset took 533 ns and Anchor took 1,176 ns. The 2008 confirmation had six wins. The later-month study was selected because of that result; it is a diagnostic. Two processes on the same twelve recorded inputs test process repeatability.

## Reproduce

From the repository root, provide the UCI household-meter archive identified by the [main study’s source digest](../../source-digests.csv). The harness warms each JVM twice over the separate synthetic workload, then runs both later years with worker-specific method shuffles. The parent runner builds Java drivers and supplies all eleven methods.

```sh
study=intervals/phase-window-counter/python/benchmarks/public-workloads
build=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1
python3 "$study/fixtures.py" "$build/fixtures"
python3 "$study/run.py" "$build/fixtures" "$build/runners" "$build/unused" --languages java --compile-only
python3 "$study/near-wins/replay.py" /path/to/household.zip "$build/fixtures/warm" \
    "$build/runners/classes" "$build/diagnostic" "$build/results"
```
