# Cadence Fold Counter benchmarks

For a fixed bin width and cap, the measured query counts how many grid alignments keep all observed event batches within capacity. A periodic event log can support many admissible alignments, which makes it a useful case for testing shortcuts based on cadence. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

- [ECG, household-meter and cluster source windows](prior/)
- [C++ and Java results](native/)
- [Go and Rust results](rust-go/)
- [Python and Ruby results](recorded-holdout/)
