# Phase Window Counter

[![CC0 1.0 Universal for original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../sorting/exact-slot-sort/python/release/platforms/matrix.md#phase-window-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only in all five languages.** None of the eight UCI household-meter and USGS earthquake settings qualified in any port. On the first held-out meter month (256 readings, 61-second bins, capacity one), Python Phase Window took 120.530 µs per query and the fastest tested alternative, the bitset counter, took 43.693 µs.
>
> [Python bitset counter](python/baselines.py#L50) · [Timings](python/benchmarks/public-workloads/results/paired.csv) · [Five-language results](python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

Every line of our original implementation, proof, and paper is free to copy, change, and redistribute, including commercially and without attribution. [Reuse terms](../../README.md#reuse)

## What problem does this solve?

A meter-data engineer assembling one-minute reports may need every reporting bin to contain at most one reading. If the report can start at any integer second, how many choices satisfy that cap across the whole sample? Supply sorted timestamps, a bin width and a capacity. The result is one count of eligible clock offsets.

Suppose three readings arrived at seconds `[58, 61, 122]`. For width 60 and capacity one, `count([58, 61, 122], 60, 1) = 3`. Boundaries at seconds 59, 60 or 61 separate the first two readings. Those correspond to offsets 59, 0 and 1 modulo 60. At offset 2, the bin `[2, 62)` contains both readings and exceeds capacity. Every bin includes its left boundary and excludes its right.

The meter benchmark uses actual timestamps from a household electricity dataset sampled once a minute. The reporting cap is a question imposed by this study. [UCI dataset](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption) · [Public benchmark](python/benchmarks/public-workloads/)

[Paper](Phase-Window-Counter.pdf) · [Lean proof](PhaseWindowCounter.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Phase Window Counter against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Phase Window Counter. The candidate was faster in 13 cells, slower in 26. One timer-limited cell is shaded gray. Each fixture used the panel of baselines recorded for its size and grid width. The Rust supplement separately measures short calls in warm batches.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../../sorting/exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](python/timings.csv) · [Java timings](java/timings.csv) · [Rust timings](rust/timings.csv) · [Ruby timings](ruby/timings.csv) · [Rust short-call batches](rust/short-call-batches.csv)

<!-- readme-comparison:end -->

On 32,768 sorted keys with a common feasible window, the counter beat the fastest eligible baseline in every language. On the dense-exclusion inputs at that size, a difference array was faster in every language. [All 96 language and workload comparisons](python/paper/best-baselines.csv).

### Go performance

None of the 28 primary or eight interior-hole cells met the Go release rule against the full interval-control panel.

[![Paired timings for the first full Go comparison panel](../anchor-mask-counter/go/study/go-intervals.png)](../anchor-mask-counter/go/study/go-intervals.png)

[Study and raw trials](../anchor-mask-counter/go/study/)

<!-- public-workloads:start -->

### Published benchmark workloads

[![Elapsed time on public meter and earthquake event windows](python/paper/public-workloads.png)](python/paper/public-workloads.png)

0 of five language implementations qualified on at least one of the eight public event queries. For each source we took six discovery and six independent confirmation months, selected 256 chronological events per month and tested four bin-width and capacity settings. An independent oracle enumerated every offset and counted the actual events per bin. All five implementations ran on the same windows. The chart shows confirmation savings against the fastest competing method on each month.

The event archives were collected independently. We designed the capacity queries because we have not identified a maintained reference suite for this exact counting problem. [Protocol, fixtures, checks and results](../phase-window-counter/python/benchmarks/public-workloads/) · [Source hashes](../phase-window-counter/python/benchmarks/public-workloads/source-digests.csv) · [Per-language results](../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)

<!-- public-workloads:end -->

## Source and package usage

Each guide includes a direct-source example, a local package build and runnable tests. All tested implementations retain their source, including those without a release.

| Language | Source | Local package | GitHub dependency |
|---|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

## Version and installation

Qualification requires a 10% median reduction against the fastest eligible control on a relevant public workload in both discovery and independent confirmation. Six distinct calendar months per panel must all favor the candidate. The measured studies use a fresh worker to check provisional wins.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Java | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Rust | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Ruby | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Go | Research only | Across eight public event queries, 0 met the paired rule in discovery and 1 in confirmation. No query passed both panels. |

Use the language guides for direct source use, local package builds and tests. Pin an exact Git commit to reproduce a research revision.

[Public application benchmarks](../phase-window-counter/python/benchmarks/public-workloads/) · [Earlier synthetic comparisons](../phase-window-counter/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json)

## How it works

For example, with keys [2, 9, 21, 28], width 8 and cap 1, six offsets work. They are 0, 1, 3, 4, 6 and 7. If the input contains at most c keys, every offset works. The public functions take presorted keys; sorting an unsorted input is a separate cost.

Each pair of keys c positions apart must have a grid boundary strictly after the first and at or before the second. Short gaps constrain the grid origin to a circular interval of residues. The algorithm intersects ordinary intervals, clips exclusions from the wrapping intervals to that window, and counts uncovered offsets. For m = max(0, n−c) windows and h clipped exclusions the native algorithm uses O(1 + m + h log(h+1)) word work and O(1+h) auxiliary words in the Python and Ruby implementations. Java and Rust reserve space for H raw wrapping constraints before clipping, giving O(1+H) allocated space in those ports. This is particularly useful for huge widths and few surviving exclusions. Dense arrays or bitsets can win at modest widths.

## Verification and tests

From this directory, run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true PhaseWindowCounter.lean`. The [standalone proof](PhaseWindowCounter.lean) establishes that the result equals exhaustive occupancy counting on sorted natural keys. See the [axiom audit](python/paper/lean-audit.txt) and the language guides for differential tests.

[Full-output correctness corpus, commands and per-port results](python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../../sorting/exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../../sorting/exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../../sorting/exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../../sorting/exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

The primary corpus covers 24 workload-size combinations, 96 measured fixtures and 1,704 timed method calls. It includes huge widths, dense and sparse exclusions, impossible windows, duplicate coordinates and a real meter clock. The [fixture generator](python/benchmarks/fixtures/generate.py), [paper source and measurement audit](python/paper/), and [Rust short-call batches](rust/short-call-batches.csv) support replay.

### Million-key workloads

Six [million-coordinate correctness cases](python/benchmarks/large-inputs/) gave 24 agreements across Python, Java, Rust and Ruby. With width 18,446,744,073,709,551,615 and capacity equal to the input size, every phase was valid. Performance measurements and analytic scale checks have separate tables.

## Related work

The method combines Klee’s interval-union measure with a discrete grid-occupancy constraint. Earlier work on shifting histogram anchors studies stability and shapes. The [paper](Phase-Window-Counter.pdf) explains this distinction and the scope of the Lean result. [Klee](https://doi.org/10.1080/00029890.1977.11994336) · [Simonoff and Udina](https://econ-papers.upf.edu/papers/133.pdf) · [Weber](https://ww2.amstat.org/meetings/proceedings/2016/data/assets/pdf/389648.pdf).

Bose, van Kreveld, Maheshwari, Morin and Morrison study translations of a square grid over planar points, including finding a placement that avoids overoccupied cells. Here the output is the count of feasible integer offsets in one dimension. [Translating a Regular Grid over a Point Set](https://cglab.ca/~morin/publications/facility/placement-cgta.pdf)
