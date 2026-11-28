# Which algorithm was fastest?

An event dashboard can give a different busiest-minute count when the minute starts a few seconds later. Rank Raster Profile counts how many clock alignments give each peak. The only qualified releases are Rust for 60-second bins and C++ for 300-second bins on the documented Apple M1 Pro taxi samples. Those samples supply recorded event times to test the computation. The comparisons below name the fastest implementation for each measured input, representation and machine. [Released implementations, worked example and transfer results](../../../../README.md#released-implementations)

### Sorting integers

The structured cases ask whether an application can order keys cheaply when their source already spaces them out, such as readings taken on a schedule or offsets from consecutive file blocks. All five research sorters lost to established methods on the measured public benchmarks. The tables give median milliseconds for **one million unsigned keys** drawn uniformly from 0 to 999,999. We timed each ordinary public entry point, including any conversion and result writeback. The common PBBS study used five rounds per method on the same Apple M1 Pro. C# comes from a separate .NET 10 JIT study with three rounds on discovery worker A. Compare implementations within a row. The C++ paragraphs also give the official small benchmark of **ten million** keys. [CMU workload definition](https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html) · [Raw PBBS tables and method order](../benchmarks/public-workloads/pbbs/results) · [All .NET inputs and workers](../../csharp/benchmarks/results)

For the Ruby Array used here, the fastest call was the built-in `sort!`. For a Python list of these same bounded integers, the fastest method counted occurrences with NumPy and wrote the sorted values back to the list. The Java, Rust, Go, JavaScript and Swift counting controls allocate a counter for each possible key and use the generator's known bound. Applying them to sparse 64-bit keys would require a different space budget or a fallback. [Ruby Array#sort!](https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [Counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h)

## Any-Spacing Pair Sort

At CMU PBBS's official small size of 10 million uniform keys, Any-Spacing Pair Sort in C++ took 647.19 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Practical problem and worked example](../../../any-spacing-pair-sort/README.md#what-problem-does-this-solve)

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../any-spacing-pair-sort/cpp/README.md) | 54.83 ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04 ms |
| [Go](../../../any-spacing-pair-sort/go/README.md) | 67.68 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22 ms |
| [Java](../../../any-spacing-pair-sort/java/README.md) | 59.19 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12 ms |
| [Python](../../../any-spacing-pair-sort/python/README.md) | 174.12 ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12 ms |
| [Ruby](../../../any-spacing-pair-sort/ruby/README.md) | 121.27 ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71 ms |
| [Rust](../../../any-spacing-pair-sort/rust/README.md) | 13.97 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48 ms |

## Exact Slot Sort

At CMU PBBS's official small size of 10 million uniform keys, Exact Slot Sort in C++ took 633.64 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Practical problem and worked example](../../README.md#what-problem-does-this-solve)

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../cpp/README.md) | 54.82 ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04 ms |
| [C#](../../csharp/README.md) | 61.51 ms | [11-bit LSD radix sort](../../csharp/benchmarks/Controls.cs) | 4.39 ms |
| [Go](../../go/README.md) | 68.06 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22 ms |
| [Java](../../java/README.md) | 59.58 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12 ms |
| [Python](../README.md) | 164.73 ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12 ms |
| [Ruby](../../ruby/README.md) | 117.11 ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71 ms |
| [Rust](../../rust/README.md) | 13.19 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48 ms |

## Mean-Width Pair Sort

At CMU PBBS's official small size of 10 million uniform keys, Mean-Width Pair Sort in C++ took 634.36 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Practical problem and worked example](../../../mean-width-pair-sort/README.md#what-problem-does-this-solve)

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../mean-width-pair-sort/cpp/README.md) | 55.00 ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04 ms |
| [Go](../../../mean-width-pair-sort/go/README.md) | 68.05 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22 ms |
| [Java](../../../mean-width-pair-sort/java/README.md) | 58.91 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12 ms |
| [JavaScript](../../../mean-width-pair-sort/javascript/README.md) | 58.79 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/js_port.mjs) | 9.86 ms |
| [Python](../../../mean-width-pair-sort/python/README.md) | 170.19 ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12 ms |
| [Ruby](../../../mean-width-pair-sort/ruby/README.md) | 116.28 ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71 ms |
| [Rust](../../../mean-width-pair-sort/rust/README.md) | 13.77 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48 ms |
| [Swift](../../../mean-width-pair-sort/swift/README.md) | 68.54 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/main.swift) | 6.76 ms |

## One-Spill Sort

At CMU PBBS's official small size of 10 million uniform keys, One-Spill Sort in C++ took 638.67 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Practical problem and worked example](../../../one-spill-sort/README.md#what-problem-does-this-solve)

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../one-spill-sort/cpp/README.md) | 54.46 ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04 ms |
| [Go](../../../one-spill-sort/go/README.md) | 67.54 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22 ms |
| [Java](../../../one-spill-sort/java/README.md) | 59.02 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12 ms |
| [Python](../../../one-spill-sort/python/README.md) | 157.65 ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12 ms |
| [Ruby](../../../one-spill-sort/ruby/README.md) | 112.86 ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71 ms |
| [Rust](../../../one-spill-sort/rust/README.md) | 13.35 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48 ms |

## Twin-Bucket Sort

At CMU PBBS's official small size of 10 million uniform keys, Twin-Bucket Sort in C++ took 636.22 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Practical problem and worked example](../../../twin-bucket-sort/README.md#what-problem-does-this-solve)

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../twin-bucket-sort/cpp/README.md) | 55.00 ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04 ms |
| [Go](../../../twin-bucket-sort/go/README.md) | 67.34 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22 ms |
| [Java](../../../twin-bucket-sort/java/README.md) | 59.41 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12 ms |
| [Python](../../../twin-bucket-sort/python/README.md) | 167.23 ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12 ms |
| [Ruby](../../../twin-bucket-sort/ruby/README.md) | 117.41 ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71 ms |
| [Rust](../../../twin-bucket-sort/rust/README.md) | 13.94 ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48 ms |

### Counting and profiling time intervals

A capacity audit can ask how many clock alignments kept every batch within a fixed limit. A dashboard comparing several possible limits can use the full distribution of peaks. Each alternative below computes the same answer as the study it accompanies.

## Rank Raster Profile

**Choose the published port by grid width and CPU.** On Apple M1 Pro with 32,768 NYC yellow-taxi pickups per date, C++ at 300 seconds saved 12.5–16.8% and Rust at 60 seconds saved 25.9–29.0% across the four paired medians against the fastest independent controls. With 4,096 green-taxi pickups, Rust won all 32 date/worker comparisons and C++ lost all 32. Neither met the rule on Linux x86-64. Java, Python and Ruby remain research implementations.

[C++ histogram](../../../../intervals/rank-raster-profile/python/benchmarks/native/refined.hpp#L31) · [C++ timings](../../../../intervals/rank-raster-profile/python/benchmarks/native/packaged-reattest/results/summary.csv) · [Rust histogram](../../../../intervals/rank-raster-profile/python/benchmarks/rust-study/literal-stream-challenge/control.rs#L31) · [Rust timings](../../../../intervals/rank-raster-profile/python/benchmarks/rust-study/literal-stream-challenge/results/summary.csv) · [C++ green taxi](../../../../intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/results/summary.csv) · [Rust green taxi](../../../../intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/explicit-rust/results/summary.csv) · [Linux x86-64](../../../../intervals/rank-raster-profile/python/benchmarks/linux-x86/summary.csv)

[Practical problem and worked example](../../../../intervals/rank-raster-profile/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/rank-raster-profile/cpp/README.md) · [Java](../../../../intervals/rank-raster-profile/java/README.md) · [Python](../../../../intervals/rank-raster-profile/python/README.md) · [Ruby](../../../../intervals/rank-raster-profile/ruby/README.md) · [Rust](../../../../intervals/rank-raster-profile/rust/README.md)

## Anchor Mask Counter

**Research only in all five languages.** Java came closest on 256 UCI meter readings with 61-second bins and capacity one. It saved 41.1% and 30.6% at the discovery and confirmation paired medians, winning five of six and six of six months. Two fresh JVMs both lost January 2009. In the first confirmation month, Anchor Mask took 0.397 µs and the fastest alternative, a dense difference array, took 0.628 µs.

[Java dense difference array](../../../../intervals/phase-window-counter/java/PhaseBench.java#L65) · [Timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/summary.csv) · [Monthly timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [Fresh JVMs and months](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/near-wins/README.md)

[Practical problem and worked example](../../../../intervals/anchor-mask-counter/README.md#what-problem-does-this-solve) · [Go](../../../../intervals/anchor-mask-counter/go/README.md) · [Java](../../../../intervals/anchor-mask-counter/java/README.md) · [Python](../../../../intervals/anchor-mask-counter/python/README.md) · [Ruby](../../../../intervals/anchor-mask-counter/ruby/README.md) · [Rust](../../../../intervals/anchor-mask-counter/rust/README.md)

## Cadence Fold Counter

**Research only in all six languages.** On eight held-out PhysioNet ECG records of 2,048 beats each (640-tick bins, capacity six), CPython Cadence Fold took 9.30× the fastest alternative’s time at the paired median in worker A. A span check was fastest on seven records. For a similar workload, compare against that short-circuit before adopting the fold.

[Python span check](../../../../intervals/cadence-fold-counter/python/benchmarks/recorded-holdout/cadence_controls.py#L64) · [Timings](../../../../intervals/cadence-fold-counter/python/benchmarks/recorded-holdout/summary.csv)

[Practical problem and worked example](../../../../intervals/cadence-fold-counter/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/cadence-fold-counter/cpp/README.md) · [Go](../../../../intervals/cadence-fold-counter/go/README.md) · [Java](../../../../intervals/cadence-fold-counter/java/README.md) · [Python](../../../../intervals/cadence-fold-counter/python/README.md) · [Ruby](../../../../intervals/cadence-fold-counter/ruby/README.md) · [Rust](../../../../intervals/cadence-fold-counter/rust/README.md)

## Peak Pair Profile

**Research only in all six languages.** Ruby ZJIT passed the pure-Ruby comparison on 20,000 Google cluster submissions per block at five-second width. In the follow-up, compiled aligned-bin and threshold-window counters called from Ruby beat it on all 32 block/worker comparisons, including conversion. Ruby Peak Pair took 6.44–8.69× the fastest control’s time across the four paired medians.

[Compiled controls and Ruby boundary](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/bridge.cpp) · [Timings](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/worker-1.csv) · [All four medians](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/README.md)

[Practical problem and worked example](../../../../intervals/peak-pair-profile/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/peak-pair-profile/cpp/README.md) · [Go](../../../../intervals/peak-pair-profile/go/README.md) · [Java](../../../../intervals/peak-pair-profile/java/README.md) · [Python](../../../../intervals/peak-pair-profile/python/README.md) · [Ruby](../../../../intervals/peak-pair-profile/ruby/README.md) · [Rust](../../../../intervals/peak-pair-profile/rust/README.md)

## Phase Window Counter

**Research only in all five languages.** None of the eight UCI household-meter and USGS earthquake settings qualified in any port. On the first held-out meter month (256 readings, 61-second bins, capacity one), Python Phase Window took 120.530 µs per query and the fastest tested alternative, the bitset counter, took 43.693 µs.

[Python bitset counter](../../../../intervals/phase-window-counter/python/baselines.py#L50) · [Timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [Five-language results](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)

[Practical problem and worked example](../../../../intervals/phase-window-counter/README.md#what-problem-does-this-solve) · [Go](../../../../intervals/phase-window-counter/go/README.md) · [Java](../../../../intervals/phase-window-counter/java/README.md) · [Python](../../../../intervals/phase-window-counter/python/README.md) · [Ruby](../../../../intervals/phase-window-counter/ruby/README.md) · [Rust](../../../../intervals/phase-window-counter/rust/README.md)

## Bracket Count

A search interface displaying the number of items that pass two filters needs the exact count of shared IDs. [Filter example](../../../../sets/bracket-count/README.md#what-problem-does-this-solve)

**Research only.** On 199 pairs of sorted, distinct census posting lists, Bracket Count took 1.54× and 1.60× the time of the fastest one-shot comparator at the paired medians in two CPython workers on M1 Pro. Four-lane SIMD was fastest on 119 and 120 pairs. With already-built Roaring bitmaps, use the separately measured intersection_cardinality API. The weather confirmation stayed sealed. [Tested SIMD intersection](../../../../sets/bracket-count/python/benchmarks/discovery/counts.cpp#L100) · [One-shot and prepared timings](../../../../sets/bracket-count/python/benchmarks/discovery/results/methods.csv) · [PyRoaring API](https://pyroaringbitmap.readthedocs.io/en/latest/)

## Road Frontier Tiles

A map editor can find the two-segment neighborhood of a junction by asking for the minimum hop count to every vertex. [Junction example](../../../../graphs/road-frontier-tiles/README.md#what-problem-does-this-solve)

**Research only.** For complete single-source hop distances on the Pennsylvania SNAP road network, tiling the level frontier took 35.9% and 37.5% more time at the paired medians. The ordinary level frontier or FIFO queue led every source in both workers. The experiment included the dense distance-vector output from GAPBS and SuiteSparse/LAGraph. [Fastest tested C++ queue and frontier](../../../../graphs/road-frontier-tiles/cpp/discovery/traversal.hpp) · [Source-by-source timing](../../../../graphs/road-frontier-tiles/cpp/discovery/results/pairs.csv) · [Stanford SNAP road network](https://snap.stanford.edu/data/roadNet-PA.html)
