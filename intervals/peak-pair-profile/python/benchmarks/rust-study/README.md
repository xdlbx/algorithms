# Rust peak profile on public event timestamps

The study measured the public rank-marked adjacent-pair implementation, an unsectored rank variant, full aligned pairs with and without pruning, chronological folded envelopes, a point-move sweep, threshold-window scanning, a static aligned-bin table and an isolated-cluster certificate. Direct integer-phase enumeration also ran when the input length times the width was at most four million. All methods return the full sparse occupancy histogram. Load, decoding and answer checking are outside measured calls. Output construction, allocations and freeing of method-owned temporary buffers are inside. Each measured group followed one complete correctness warm-up. The per-group average aggregates at least five executions and five milliseconds.

The dataset comprised sixteen independent Google cluster blocks at twenty thousand events each and sixteen NYC taxi days at 32,768 events each. Each source used three widths. The two timing workers reused the same 96 unique dataset/width queries. Every candidate, comparison implementation and timed call matched the independently computed histogram, including 32,780 verified timed calls in 1,760 per-method observations. This was a one-machine, Apple M1 Pro test using Rust 1.95.0 with native target optimization.

None of the six public width settings qualified the rank/sector implementation against all measured Rust alternatives. At its closest complete setting, the Google cluster 60-second width, its largest median candidate/fastest-rival time ratio across the four worker/arm combinations was 1.087. Full aligned pruning achieved a largest median ratio of 0.669 at the five-second cluster width, but individual inputs lost. Qualification required every group to win in both arms and both processes. [Results by workload and worker](results/summary.csv) · [Paired times](results/paired.csv) · [Prespecified study](study/PLAN.md)

To run, use the public fixture builder documented in the parent study and the generated directory containing its `manifest.csv`, `answers.csv` and `keys/` binaries. This folder's `inputs/` retains the precise source and output manifests. From this directory, with Rust in PATH, set `ALGORITHMS_ROOT` to this repository checkout and `PEAK_FIXTURES` to the generated corpus directory.

```sh
python3 study/run.py ../../../rust "$PEAK_FIXTURES" "$ALGORITHMS_ROOT" /tmp/peak-pair-rust
python3 study/summarize.py /tmp/peak-pair-rust
```

Two fixed process schedules permute both the fixture order and the order of methods within each fixture. The execution driver checks each input digest and every complete answer. The usual collection timing lock protects benchmark runs on a shared host. The public crate itself has no dependencies.
