# Rust and Go cadence-fold comparison

Both public ports use record-peak folding and accept sorted uint64 timestamps. Go 1.27.4 and Rust 1.95.0 completed the same frozen schedules as C++ and Java on one Apple M1 Pro. Rust was built in release mode with `-C target-cpu=native`. Each new port passed 14,908 independent valid-input checks, including duplicate keys and the maximum uint64 grid width. Native reference timings use normal public method calls and full-result comparison on every call. Fixtures are decoded and SHA-256 checked before method timing. All benchmark processes acquire the collection timing lock.

Each of the two process replicates included every available held-out ECG subject, cluster shard and meter month for its discovery and confirmation arms. Both folds lost the public qualification test in both languages. At the best complete setting for each language, ECG width 640, capacity 6, the worst of the four arm/process median candidate-to-fastest-other ratios was 1.005 for Go record-peak and 1.006 for Rust record-peak. Values above one favor the control. A held-out meter confirmation month had just 236 eligible observations.

In the original 16-method screen, record-peak met the threshold on synthetic cadence breaks at 256 and 2,048 events in both languages. Adding direct uniform-progression and arbitrary-drawdown controls left the 256-event synthetic case in both languages. Go's discovery/confirmation candidate fractions were 0.660/0.806 and Rust's were 0.588/0.791. These cases have no independent public-workload qualification.

The original screen has sixteen same-language methods, including both folds, Phase Window, Anchor Mask, full occupancy and endpoint/difference methods, projected and short-witness controls, whole-word, unfolded union and fixed-horizon probes. The supplemental screening panel has eighteen. The previously frozen [native protocol](../native/PLAN.md) and [source-custodian plan](../prior/HOLDOUT-PLAN.md) define the workloads. [Sixteen-method screen](results/screen/summary.csv) · [Eighteen-method challenge](results/screen-challenge/summary.csv) · [Held-out results and all method times](results/heldout/)

From this directory, set `ALGORITHMS_ROOT` to the source checkout and use a writable relative or absolute build path. Install Rust, Cargo and Go in PATH. Cargo's downloadable SHA-256 benchmark dependency is pinned by the existing Anchor Mask benchmark lockfile; fetch it before an offline run. Generate the fixture directories using the adjacent native study and custodian instructions.

```sh
python3 study/prepare.py "$ALGORITHMS_ROOT" /tmp/cadence-rust-go
python3 study/run.py "$ALGORITHMS_ROOT" /tmp/cadence-rust-go ../native/fixtures /tmp/cadence-screen
python3 study/summarize.py /tmp/cadence-screen
python3 study/run.py "$ALGORITHMS_ROOT" /tmp/cadence-rust-go ../native/challenge/results/schedules /tmp/cadence-challenge
python3 study/summarize.py /tmp/cadence-challenge
for worker in A B; do
    python3 study/run.py "$ALGORITHMS_ROOT" /tmp/cadence-rust-go "../native/heldout/$worker/fixtures" "/tmp/cadence-heldout/$worker/results"
done
python3 study/heldout_summary.py /tmp/cadence-heldout
```
