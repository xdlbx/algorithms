# Which algorithm was fastest?

Rank Raster Profile qualified in Rust and C++ on the documented Apple M1 Pro taxi workloads. Use the tables below to choose a method for a particular input and runtime. [Release results](../../../../README.md#released-implementations) · [Time windows](#counting-and-profiling-time-intervals) · [Set intersections](#bracket-count) · [Road graphs](#road-frontier-tiles) · [Compressed logs](#line-seek)

## Sorting integers

All five research sorts were slower on the public workloads. These winners sorted **one million unsigned keys drawn uniformly from 0 to 999,999**. Times include required conversions and writeback. Compare each candidate with its own language's baseline.

| Language | Fastest measured method | Median |
|---|---|---:|
| C++ | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| C# | [11-bit LSD radix sort](../../csharp/benchmarks/Controls.cs) | 4.39&nbsp;ms |
| Go | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| Java | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| JavaScript | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/js_port.mjs) | 9.86&nbsp;ms |
| Python | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| Ruby | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| Rust | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |
| Swift | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/main.swift) | 6.76&nbsp;ms |

The counting methods use the known key bound. The PBBS study used five rounds per method on Apple M1 Pro. C# used three rounds on .NET 10 JIT, discovery worker A. The individual studies also report C++ times on the official ten-million-key input. [CMU workload](https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html) · [PBBS timings](../benchmarks/public-workloads/pbbs/results) · [.NET timings](../../csharp/benchmarks/results) · [Ruby sort!](https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h)

### Any-Spacing Pair Sort

On 10 million uniform PBBS keys, C++ Any-Spacing Pair Sort took **647.19&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [Worked example](../../../any-spacing-pair-sort/README.md#what-problem-does-this-solve)

<details>
<summary>Compare timings by language on one million keys</summary>

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../any-spacing-pair-sort/cpp/README.md) | 54.83&nbsp;ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| [Go](../../../any-spacing-pair-sort/go/README.md) | 67.68&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| [Java](../../../any-spacing-pair-sort/java/README.md) | 59.19&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| [Python](../../../any-spacing-pair-sort/python/README.md) | 174.12&nbsp;ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| [Ruby](../../../any-spacing-pair-sort/ruby/README.md) | 121.27&nbsp;ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| [Rust](../../../any-spacing-pair-sort/rust/README.md) | 13.97&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |

</details>

### Exact Slot Sort

On 10 million uniform PBBS keys, C++ Exact Slot Sort took **633.64&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [Worked example](../../README.md#what-problem-does-this-solve)

<details>
<summary>Compare timings by language on one million keys</summary>

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../cpp/README.md) | 54.82&nbsp;ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| [C#](../../csharp/README.md) | 61.51&nbsp;ms | [11-bit LSD radix sort](../../csharp/benchmarks/Controls.cs) | 4.39&nbsp;ms |
| [Go](../../go/README.md) | 68.06&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| [Java](../../java/README.md) | 59.58&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| [Python](../README.md) | 164.73&nbsp;ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| [Ruby](../../ruby/README.md) | 117.11&nbsp;ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| [Rust](../../rust/README.md) | 13.19&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |

</details>

### Mean-Width Pair Sort

On 10 million uniform PBBS keys, C++ Mean-Width Pair Sort took **634.36&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [Worked example](../../../mean-width-pair-sort/README.md#what-problem-does-this-solve)

<details>
<summary>Compare timings by language on one million keys</summary>

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../mean-width-pair-sort/cpp/README.md) | 55.00&nbsp;ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| [Go](../../../mean-width-pair-sort/go/README.md) | 68.05&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| [Java](../../../mean-width-pair-sort/java/README.md) | 58.91&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| [JavaScript](../../../mean-width-pair-sort/javascript/README.md) | 58.79&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/js_port.mjs) | 9.86&nbsp;ms |
| [Python](../../../mean-width-pair-sort/python/README.md) | 170.19&nbsp;ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| [Ruby](../../../mean-width-pair-sort/ruby/README.md) | 116.28&nbsp;ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| [Rust](../../../mean-width-pair-sort/rust/README.md) | 13.77&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |
| [Swift](../../../mean-width-pair-sort/swift/README.md) | 68.54&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/main.swift) | 6.76&nbsp;ms |

</details>

### One-Spill Sort

On 10 million uniform PBBS keys, C++ One-Spill Sort took **638.67&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [Worked example](../../../one-spill-sort/README.md#what-problem-does-this-solve)

<details>
<summary>Compare timings by language on one million keys</summary>

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../one-spill-sort/cpp/README.md) | 54.46&nbsp;ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| [Go](../../../one-spill-sort/go/README.md) | 67.54&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| [Java](../../../one-spill-sort/java/README.md) | 59.02&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| [Python](../../../one-spill-sort/python/README.md) | 157.65&nbsp;ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| [Ruby](../../../one-spill-sort/ruby/README.md) | 112.86&nbsp;ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| [Rust](../../../one-spill-sort/rust/README.md) | 13.35&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |

</details>

### Twin-Bucket Sort

On 10 million uniform PBBS keys, C++ Twin-Bucket Sort took **636.22&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [Worked example](../../../twin-bucket-sort/README.md#what-problem-does-this-solve)

<details>
<summary>Compare timings by language on one million keys</summary>

| Language and guide | Research sort | Fastest tested method | Fastest median |
|---|---:|---|---:|
| [C++](../../../twin-bucket-sort/cpp/README.md) | 55.00&nbsp;ms | [CMU PBBS radix sort (one worker)](../benchmarks/public-workloads/pbbs/src/cpp.cpp) | 5.04&nbsp;ms |
| [Go](../../../twin-bucket-sort/go/README.md) | 67.34&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/go_ports.go) | 6.22&nbsp;ms |
| [Java](../../../twin-bucket-sort/java/README.md) | 59.41&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/JavaPorts.java) | 8.12&nbsp;ms |
| [Python](../../../twin-bucket-sort/python/README.md) | 167.23&nbsp;ms | [NumPy histogram with list conversion](../benchmarks/benchmark.py) | 49.12&nbsp;ms |
| [Ruby](../../../twin-bucket-sort/ruby/README.md) | 117.41&nbsp;ms | [Ruby Array#sort!](../benchmarks/public-workloads/pbbs/src/ruby_port.rb) | 110.71&nbsp;ms |
| [Rust](../../../twin-bucket-sort/rust/README.md) | 13.94&nbsp;ms | [counting sort with the known key bound](../benchmarks/public-workloads/pbbs/src/rust_ports.rs) | 6.48&nbsp;ms |

</details>

## Counting and profiling time intervals

A counter reports how many clock alignments stay within one capacity limit. A profile reports the full distribution of peaks.

### Rank Raster Profile

**Two scoped releases on Apple M1 Pro.** For 32,768 yellow-taxi pickups per date, C++ at 300 seconds saved 12.5–16.8% and Rust at 60 seconds saved 25.9–29.0% across four paired medians. Rust won all 32 green-taxi comparisons and C++ lost all 32. Neither qualified on Linux x86-64. Java, Python and Ruby remain research-only.

[C++ histogram](../../../../intervals/rank-raster-profile/python/benchmarks/native/refined.hpp#L31) · [C++ timings](../../../../intervals/rank-raster-profile/python/benchmarks/native/packaged-reattest/results/summary.csv) · [Rust histogram](../../../../intervals/rank-raster-profile/python/benchmarks/rust-study/literal-stream-challenge/control.rs#L31) · [Rust timings](../../../../intervals/rank-raster-profile/python/benchmarks/rust-study/literal-stream-challenge/results/summary.csv) · [C++ green taxi](../../../../intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/results/summary.csv) · [Rust green taxi](../../../../intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/explicit-rust/results/summary.csv) · [Linux x86-64](../../../../intervals/rank-raster-profile/python/benchmarks/linux-x86/summary.csv)

[Practical problem and worked example](../../../../intervals/rank-raster-profile/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/rank-raster-profile/cpp/README.md) · [Java](../../../../intervals/rank-raster-profile/java/README.md) · [Python](../../../../intervals/rank-raster-profile/python/README.md) · [Ruby](../../../../intervals/rank-raster-profile/ruby/README.md) · [Rust](../../../../intervals/rank-raster-profile/rust/README.md)

### Anchor Mask Counter

**Research only in all five languages.** On 61-second UCI meter bins, Java saved 41.1% and 30.6% at the two paired medians but lost one discovery month. Two fresh JVMs also lost January 2009. The first confirmation month took 0.397 µs versus 0.628 µs for the dense difference array.

[Java dense difference array](../../../../intervals/phase-window-counter/java/PhaseBench.java#L65) · [Timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/summary.csv) · [Monthly timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [Fresh JVMs and months](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/near-wins/README.md)

[Practical problem and worked example](../../../../intervals/anchor-mask-counter/README.md#what-problem-does-this-solve) · [Go](../../../../intervals/anchor-mask-counter/go/README.md) · [Java](../../../../intervals/anchor-mask-counter/java/README.md) · [Python](../../../../intervals/anchor-mask-counter/python/README.md) · [Ruby](../../../../intervals/anchor-mask-counter/ruby/README.md) · [Rust](../../../../intervals/anchor-mask-counter/rust/README.md)

### Cadence Fold Counter

**Research only in all six languages.** On eight held-out PhysioNet ECG records (2,048 beats, 640-tick bins, capacity six), CPython took 9.30× the fastest control’s time at the paired median in worker A. The span check led on seven records.

[Python span check](../../../../intervals/cadence-fold-counter/python/benchmarks/recorded-holdout/cadence_controls.py#L64) · [Timings](../../../../intervals/cadence-fold-counter/python/benchmarks/recorded-holdout/summary.csv)

[Practical problem and worked example](../../../../intervals/cadence-fold-counter/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/cadence-fold-counter/cpp/README.md) · [Go](../../../../intervals/cadence-fold-counter/go/README.md) · [Java](../../../../intervals/cadence-fold-counter/java/README.md) · [Python](../../../../intervals/cadence-fold-counter/python/README.md) · [Ruby](../../../../intervals/cadence-fold-counter/ruby/README.md) · [Rust](../../../../intervals/cadence-fold-counter/rust/README.md)

### Peak Pair Profile

**Research only in all six languages.** Ruby ZJIT passed the pure-Ruby comparison on 20,000 Google job submissions at five-second width. Compiled aligned-bin and threshold-window controls called from Ruby then won all 32 block/worker comparisons. Peak Pair took 6.44–8.69× their time across the four paired medians, including conversion.

[Compiled controls and Ruby boundary](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/bridge.cpp) · [Timings](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/worker-1.csv) · [All four medians](../../../../intervals/peak-pair-profile/ruby/benchmarks/native-challenge/README.md)

[Practical problem and worked example](../../../../intervals/peak-pair-profile/README.md#what-problem-does-this-solve) · [C++](../../../../intervals/peak-pair-profile/cpp/README.md) · [Go](../../../../intervals/peak-pair-profile/go/README.md) · [Java](../../../../intervals/peak-pair-profile/java/README.md) · [Python](../../../../intervals/peak-pair-profile/python/README.md) · [Ruby](../../../../intervals/peak-pair-profile/ruby/README.md) · [Rust](../../../../intervals/peak-pair-profile/rust/README.md)

### Phase Window Counter

**Research only in all five languages.** No public setting qualified. On the first held-out UCI meter month (256 readings, 61-second bins, capacity one), Python Phase Window took 120.530 µs per query versus 43.693 µs for the bitset counter.

[Python bitset counter](../../../../intervals/phase-window-counter/python/baselines.py#L50) · [Timings](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [Five-language results](../../../../intervals/phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)

[Practical problem and worked example](../../../../intervals/phase-window-counter/README.md#what-problem-does-this-solve) · [Go](../../../../intervals/phase-window-counter/go/README.md) · [Java](../../../../intervals/phase-window-counter/java/README.md) · [Python](../../../../intervals/phase-window-counter/python/README.md) · [Ruby](../../../../intervals/phase-window-counter/ruby/README.md) · [Rust](../../../../intervals/phase-window-counter/rust/README.md)

## Bracket Count

A search interface displaying the number of items that pass two filters needs the exact count of shared IDs. [Filter example](../../../../sets/bracket-count/README.md#what-problem-does-this-solve)

**Research only.** On 199 pairs of sorted, distinct census posting lists, Bracket Count took 1.54× and 1.60× the time of the fastest one-shot comparator at the paired medians in two CPython workers on M1 Pro. Four-lane SIMD was fastest on 119 and 120 pairs. With already-built Roaring bitmaps, use the separately measured intersection_cardinality API. The weather confirmation stayed sealed. [Tested SIMD intersection](../../../../sets/bracket-count/python/benchmarks/discovery/counts.cpp#L100) · [One-shot and prepared timings](../../../../sets/bracket-count/python/benchmarks/discovery/results/methods.csv) · [PyRoaring API](https://pyroaringbitmap.readthedocs.io/en/latest/)

## Road Frontier Tiles

A map editor can find the two-segment neighborhood of a junction by asking for the minimum hop count to every vertex. [Junction example](../../../../graphs/road-frontier-tiles/README.md#what-problem-does-this-solve)

**Research only.** For complete single-source hop distances on the Pennsylvania SNAP road network, tiling the level frontier took 35.9% and 37.5% more time at the paired medians. The ordinary level frontier or FIFO queue led every source in both workers. The experiment included the dense distance-vector output from GAPBS and SuiteSparse/LAGraph. [Fastest tested C++ queue and frontier](../../../../graphs/road-frontier-tiles/cpp/discovery/traversal.hpp) · [Source-by-source timing](../../../../graphs/road-frontier-tiles/cpp/discovery/results/pairs.csv) · [Stanford SNAP road network](https://snap.stanford.edu/data/roadNet-PA.html)

## Line Seek

For short excerpts from HDFS logs, fixed-byte seekable Zstandard with a sparse row index led both Ruby workers on Apple M1 Pro. The quickest layouts used 128 KiB or 512 KiB frames, depending on the fixture. Line Seek was slower and exceeded the 110% storage budget on every fixture. [Worked example and comparison](../../../../compression/line-seek/README.md) · [Per-fixture controls](../../../../compression/line-seek/ruby/benchmarks/results/summary.csv) · [Seekable Zstandard](https://github.com/facebook/zstd/tree/v1.5.7/contrib/seekable_format)

## Clock Repair

For sorted wind and station timestamps, the compiled pointwise linear merge was most often fastest on every measured NOAA month. The grouped clock predictor lost in both workers even though it improved on the pointwise predictor. [Native linear merge](../../../../searching/clock-repair/python/native.c) · [Public comparison](../../../../searching/clock-repair/python/benchmarks/results/summary.csv) · [Worked example](../../../../searching/clock-repair/README.md)

## Cap and Select

For four exact ranks of Wikipedia page counts, the striped C++ kernel called from Python led all eight held-out July hours in both workers on Apple M1 Pro. Zstandard's blocked histogram adapter was the fastest control most often. Python v0.1.0 retained a 16.4% median saving on Apple M1 Pro and passed six native consumer checks. [Study and example](../../../../selection/cap-and-select/README.md) · [Per-hour comparisons](../../../../selection/cap-and-select/python/benchmarks/results/july-confirmation/summary.csv) · [Native wheel receipts](../../../../selection/cap-and-select/python/benchmarks/results/final-wheel/native-platforms.json) · [Python v0.1.0 release](https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0) · [Upstream four-table histogram](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c)

## Dictionary Count

On three 65,536-row January 2024 yellow-taxi slices, the Python candidate took **1.01×–1.59×** the elapsed time of the fixed native table loop on prepared Arrow dictionaries and **7.05×–7.10×** the time of direct native membership on raw Arrow integers at the three pooled worker medians. The native controls won the pooled comparisons on Apple Arm64. For a library-only approach, PyArrow can build the mask and sum it. [Matched native controls](../../../../aggregation/dictionary-count/python/kernels.c) · [Paired measurements](../../../../aggregation/dictionary-count/python/benchmarks/discovery/summary.csv) · [PyArrow membership](https://arrow.apache.org/docs/python/generated/pyarrow.compute.is_in.html) · [Study and proof](../../../../aggregation/dictionary-count/README.md)
