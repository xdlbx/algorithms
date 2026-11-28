# Phase Window Counter

**Class:** interval algorithms. **Return value:** an exact integer count.

Given sorted unsigned 64-bit keys, a width w ≥ 1 and a cap c ≥ 1, count the offsets p in 0 through w−1 for which every width-w bucket holds at most c keys. This can be used to test whether an existing time grid or spatial partition can be shifted to meet a capacity limit.

For example, with keys [2, 9, 21, 28], width 8 and cap 1, six offsets work. They are 0, 1, 3, 4, 6 and 7. If the input contains at most c keys, every offset works. The public functions take presorted keys; sorting an unsorted input is a separate cost.

Each pair of keys c positions apart must have a grid boundary strictly after the first and at or before the second. Short gaps constrain the grid origin to a circular interval of residues. The algorithm intersects ordinary intervals, clips exclusions from the wrapping intervals to that window, and counts uncovered offsets. For m = max(0, n−c) windows and h clipped exclusions the native algorithm uses O(1 + m + h log(h+1)) word work and O(1+h) auxiliary words in the Python and Ruby implementations. Java and Rust reserve space for H raw wrapping constraints before clipping, giving O(1+H) allocated space in those ports. This is particularly useful for huge widths and few surviving exclusions. Dense arrays or bitsets can win at modest widths.

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/): code, tests, benchmark instructions and raw measurements.
- [Standalone Lean proof](PhaseWindowCounter.lean). Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true PhaseWindowCounter.lean` from this directory. See the [checked declarations](python/paper/lean-audit.txt).
- [Paper and charts](Phase-Window-Counter.pdf) and [common fixture generator](python/benchmarks/fixtures/generate.py).

The method combines standard interval intersection and union with a grid-occupancy reduction. The study measures this particular algorithm against independent methods on one machine.
