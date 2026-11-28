# Phase Window Counter

**Class:** interval algorithms. **Return value:** an exact integer count.

Given sorted unsigned 64-bit keys, a width w ≥ 1 and a cap c ≥ 1, count the offsets p in 0 through w−1 for which every width-w bucket holds at most c keys. This can be used to test whether an existing time grid or spatial partition can be shifted to meet a capacity limit.

<!-- readme-comparison:start -->

[![Phase Window Counter against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Phase Window Counter. The candidate was faster in 13 cells, slower in 26. One timer-limited cell is shaded gray. Each fixture used the panel of baselines recorded for its size and grid width. The Rust supplement separately measures short calls in warm batches.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../../sorting/exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](python/timings.csv) · [Java timings](java/timings.csv) · [Rust timings](rust/timings.csv) · [Ruby timings](ruby/timings.csv) · [Rust short-call batches](rust/short-call-batches.csv)

<!-- readme-comparison:end -->

For example, with keys [2, 9, 21, 28], width 8 and cap 1, six offsets work. They are 0, 1, 3, 4, 6 and 7. If the input contains at most c keys, every offset works. The public functions take presorted keys; sorting an unsorted input is a separate cost.

Each pair of keys c positions apart must have a grid boundary strictly after the first and at or before the second. Short gaps constrain the grid origin to a circular interval of residues. The algorithm intersects ordinary intervals, clips exclusions from the wrapping intervals to that window, and counts uncovered offsets. For m = max(0, n−c) windows and h clipped exclusions the native algorithm uses O(1 + m + h log(h+1)) word work and O(1+h) auxiliary words in the Python and Ruby implementations. Java and Rust reserve space for H raw wrapping constraints before clipping, giving O(1+H) allocated space in those ports. This is particularly useful for huge widths and few surviving exclusions. Dense arrays or bitsets can win at modest widths.

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/): code, tests, benchmark instructions and raw measurements.
- Six [million-coordinate correctness cases](python/benchmarks/large-inputs/) give 24 agreements across Python, Java, Rust and Ruby. With width 18,446,744,073,709,551,615 and capacity equal to the input size, every offset works. The [returned counts and fixture hashes](python/benchmarks/large-inputs/checks.csv) are separate from the timing study.
- [Standalone Lean proof](PhaseWindowCounter.lean). Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true PhaseWindowCounter.lean` from this directory. See the [checked declarations](python/paper/lean-audit.txt).
- [Paper and charts](Phase-Window-Counter.pdf) and [common fixture generator](python/benchmarks/fixtures/generate.py).

The method combines standard interval intersection and union with a grid-occupancy reduction. The study measures this particular algorithm against independent methods on one machine.

## Source and local package usage

The links below cover direct source use, package builds from this checkout and consumer examples. The package version is 0.1.0. Registry releases have not been made.

| Language | Use the source | Use a local package |
| --- | --- | --- |
| Python | [Source usage](python/README.md#source-usage) | [Local package usage](python/README.md#local-package-usage) |
| Ruby | [Source usage](ruby/README.md#source-usage) | [Local package usage](ruby/README.md#local-package-usage) |
| Java | [Source usage](java/README.md#source-usage) | [Local package usage](java/README.md#local-package-usage) |
| Rust | [Source usage](rust/README.md#source-usage) | [Local package usage](rust/README.md#local-package-usage) |
