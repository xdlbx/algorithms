# Stronger Rust frequency counters on green-taxi timestamps

All six handwritten fixed-stream histogram functions were added after inspection of the original green transfer. This supplemental test could falsify the apparent advantage. The exact same 16 dates, inputs and public Rust profile function were reused. The six new controls combine literally unrolled 4/8/16-way updates to a single u16 histogram with a scalar or explicit AArch64 NEON prefix sum. The original 35 methods remain in the same timing schedule, including its two leading packed frequency controls.

The candidate beat the fastest independent method on all 32 worker/date measurements. Candidate-to-control median ratios by worker were 0.805 and 0.822 in March, 0.822 and 0.836 in September. Candidate median times were 4.22–5.00 µs; the strongest-control medians were 5.30–5.94 µs. Against the fastest implementation including rank siblings, the candidate won 12/32 and did not clear the 10% criterion. There were 1,312 observations and 651,989 verified calls.

[Protocol](PLAN.md) · [all worker summaries](results/summary.csv) · [per-date times and controlling methods](results/paired.csv) · [fully enumerated phase answers](../fixtures/phase-peaks.csv) · [raw input and observation hashes](artifact-sha256.csv)

From the repository root, with the compact green fixture archive expanded as in the [parent guide](../README.md), run:

```sh
bench=intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer
out=/tmp/green-transfer
python3 "$bench/explicit-rust/run.py" . "$out/fixtures" "$out/strong-rust" "$out/strong-build" "$out/timing.lock"
python3 "$bench/explicit-rust/summarize.py" "$out/fixtures" "$out/strong-rust"
```
