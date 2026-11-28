# Rust 60-second yellow-taxi histogram challenge

The shipping Rust function won all 32 worker/date comparisons against the fastest of 28 independent rivals. April median candidate-to-fastest ratios were 0.741 and 0.726; November ratios were 0.714 and 0.710. The new literal eight-stream u16 histogram with NEON inclusive sum led the independent rivals on every date. The candidate took 12.24–12.51 µs across the four group medians; fastest-control medians were 16.44–17.78 µs. The comparisons repeat the same 16 public dates used in the earlier approval studies. They challenge the implementation on those dates and provide no additional independent population sample.

The experiment added six conventional counter variants using literally unrolled 4-, 8- and 16-stream contiguous cursors, each with scalar or NEON cumulative sum; all six share the same u16 table, width-60 row fold, and sparse-output materialization. All 35 earlier methods were measured at the same time, including freq16-special8 and freq16-vector8. The complete registry has 28 independent controls, twelve other rank-overwrite implementations, and the primary. At least one near-identical rank variant came within 10% in each worker/month, precluding a claim of a 10% improvement over every implementation. The Rust worker compares every complete output to the independently verified reference after its timer has stopped. There were 1,312 aggregate observations and 244,029 timed correct answers. Each of four fresh processes has one warmup per method/query and at least five measured calls totaling at least five milliseconds. Process IDs and wall-clock start/end timestamps were not recorded.

[Plan](PLAN.md) · [four worker summaries](results/summary.csv) · [per-date times and fastest methods](results/paired.csv) · [raw files and schedules](results/) · [method roles](results/roles.json) · [source digests](FROZEN.sha256) · [observation manifest](artifact-sha256.csv) · [worker roster](processes.csv)

From the repository root on AArch64, use the [original yellow-taxi corpus](../../corpus/) and the following commands. The portable scalar method and the Apple-NEON implementation are evaluated separately.

```sh
bench=intervals/rank-raster-profile/python/benchmarks
study="$bench/rust-study/literal-stream-challenge"
out=/tmp/yellow-rank-challenge
mkdir -p "$out"
python3 "$study/run.py" --yellow . "$bench/corpus/fixtures" "$out/results" "$out/build" "$out/timing.lock"
python3 "$study/summarize.py" --yellow "$bench/corpus/fixtures" "$out/results"
```
