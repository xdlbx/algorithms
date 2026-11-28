# Public-entry-point timing check

Two fresh workers paired the packaged C++ and Java entry points with the sealed Cadence and Peak study implementations. Each call returned an exact count or complete profile and was checked under the same batched timing convention. The release decisions continue to use the multi-control public study. This two-method check measures whether packaging changed calling cost.

| Package | Calls paired across sampled inputs per language | Median package/frozen C++ | Median package/frozen Java |
|---|---:|---:|---:|
| Cadence Fold Counter | 832 | 0.964 | 0.972 |
| Peak Pair Profile | 480 | 0.966 | 1.008 |

The C++ public profile returns size_t peak heights. The benchmark checks full native outputs in their original types, without a conversion pass. Java timing uses the actual public packed-array result. Each process uses independently shuffled method ordering. The 2,624 paired comparisons produced 5,248 elapsed-time batches. [Every source group and timing](results/) · [Breakdown by language, width, source and arm](results/summary.csv)

To reproduce, regenerate the primary Peak schedules, Cadence primary fixtures and the two Cadence held-out fixture workers as described in their native study guides. From the repository root:

```sh
PEAK=intervals/peak-pair-profile/python/benchmarks/native
CADENCE=intervals/cadence-fold-counter/python/benchmarks/native
python3 "$PEAK/package-check/run.py" . "$PEAK" "$CADENCE" /tmp/package-check-build /tmp/package-check-results --lock /tmp/algorithm-timings.lock
python3 "$PEAK/package-check/summary.py" /tmp/package-check-results
```
