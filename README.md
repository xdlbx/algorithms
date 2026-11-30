# Algorithm benchmarks for sorting, time windows, set intersection and graph traversal

[![CC0 1.0 Universal for original work](sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Catalog Rust and Python CI](https://github.com/xdlbx/algorithms/actions/workflows/catalog-portability.yml/badge.svg?branch=main)](https://github.com/xdlbx/algorithms/actions/workflows/catalog-portability.yml?query=branch%3Amain) [![Catalog seven-language CI](https://github.com/xdlbx/algorithms/actions/workflows/catalog-language-platforms.yml/badge.svg?branch=main)](https://github.com/xdlbx/algorithms/actions/workflows/catalog-language-platforms.yml?query=branch%3Amain)

Runnable code, Lean proofs and performance comparisons for 17 studies. [Fastest methods by workload](sorting/exact-slot-sort/python/release/alternatives.md) · [Ranked research queue](RESEARCH_QUEUE.md)

## Released implementations

### Cap and Select · Python v0.1.0

[![Cap and Select Python package CI](https://github.com/xdlbx/algorithms/actions/workflows/cap-and-select-python.yml/badge.svg?branch=main)](https://github.com/xdlbx/algorithms/actions/workflows/cap-and-select-python.yml?query=branch%3Amain)

Cap and Select returned four exact percentiles from hourly Wikipedia pageview counts in **16.4% less median time** than the fastest measured control on Apple M1 Pro. The package passed installation and correctness on Linux, Windows and macOS, on x64 and Arm64. [Python v0.1.0 release](https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0) · [Study and installation](selection/cap-and-select/)

### Rank Raster Profile · Rust and C++

[![Rank Raster released package CI](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml/badge.svg?branch=main)](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Amain)

**Rank Raster Profile** checks whether a burst alert depends on where the reporting minute starts. For pickups at seconds 59, 60 and 61, the busiest clock minute contains two pickups. Shift the boundary and 58 of the 60 possible alignments put all three together. [Worked example and algorithm](intervals/rank-raster-profile/#what-problem-does-this-solve)

**Why yellow and green taxis?** Their recorded pickup times let us test a dense sample (32,768 pickups per date) and a sparser one (4,096). Each result compares the release with the fastest independent method we measured on Apple M1 Pro. [NYC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

| Release and bin width | Change in median time |
|:---|:---|
| [Rust&nbsp;v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0)<br>60&nbsp;seconds | **25.9–29.0% less** on yellow&nbsp;taxis<br>**16.4–19.5% less** on green&nbsp;taxis |
| [C++&nbsp;v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0)<br>300&nbsp;seconds | **12.5–16.8% less** on yellow&nbsp;taxis<br>48.9–54.9% more on green&nbsp;taxis |

[Rust crate and usage](intervals/rank-raster-profile/rust/) · [C++ header and usage](intervals/rank-raster-profile/cpp/) · [Paper](intervals/rank-raster-profile/Rank-Raster-Profile.pdf) · [Lean proof](intervals/rank-raster-profile/RankRasterProfile.lean)

Both releases missed the speed threshold on the tested AMD and Intel Linux machines. The comparison covers 16 dates per taxi service. Each range spans two months and two runs. [Yellow-taxi measurements](intervals/rank-raster-profile/python/benchmarks/) · [Green-taxi measurements](intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/) · [Linux replication](intervals/rank-raster-profile/python/benchmarks/linux-x86/)

![Elapsed-time changes for C++ and Rust across Apple, AMD, and Intel processors on two taxi workloads](intervals/rank-raster-profile/python/paper/transfer-comparison.png)

> [!IMPORTANT]
> **Three language releases qualified for their measured workloads.** The rest of the catalog contains research implementations with workload-specific results and release decisions. [Compare the fastest measured alternatives](sorting/exact-slot-sort/python/release/alternatives.md)

## Research by problem

### How do I find peak event counts when time-window boundaries shift?

| What does the report need? | Studies |
|---|---|
| The peak load and how many clock alignments produce it | [Rank Raster Profile](intervals/rank-raster-profile/) · [Peak Pair Profile](intervals/peak-pair-profile/) |
| The number of alignments that keep every bin within a fixed capacity | [Phase Window Counter](intervals/phase-window-counter/) · [Anchor Mask Counter](intervals/anchor-mask-counter/) · [Cadence Fold Counter](intervals/cadence-fold-counter/) |

### Which sort is fastest for an array of unsigned integers?

Established sorts beat all five candidates on the public benchmarks. On ten million bounded keys, CMU's one-worker C++ radix sort took **50.68 ms**. The five candidates took **633.64–647.19 ms**. [CMU radix sort](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest choices by language](sorting/exact-slot-sort/python/release/alternatives.md#sorting-integers)

| Example of keys arriving out of order | Study |
|---|---|
| One differing byte offset per file block | [Exact Slot Sort](sorting/exact-slot-sort/) |
| Scheduled captures with one late reading | [One-Spill Sort](sorting/one-spill-sort/) |
| Peak positions from separate audio frames | [Twin-Bucket Sort](sorting/twin-bucket-sort/) |
| Sample positions along a survey line | [Any-Spacing Pair Sort](sorting/any-spacing-pair-sort/) |
| Meter timestamps with an unknown reporting interval | [Mean-Width Pair Sort](sorting/mean-width-pair-sort/) |

### How do I count IDs shared by two sorted lists?

A catalog can intersect two lists of product IDs to show how many items are both blue and in stock. On one-shot census queries, Bracket Count took **54–60% more time** than the fastest measured competitor. Four-lane SIMD won most often. [Bracket Count and alternatives](sets/bracket-count/) · [Tested intersection methods](sets/bracket-count/python/benchmarks/discovery/counts.cpp)

### Which breadth-first search is fastest for road-network hop distances?

A map editor can use hop counts to find the junctions within two road segments. On the Pennsylvania road graph, an ordinary frontier or FIFO queue led at every tested source. Tiling took **35.9–37.5% more time**. [Road Frontier Tiles and alternatives](graphs/road-frontier-tiles/) · [Tested C++ traversals](graphs/road-frontier-tiles/cpp/discovery/traversal.hpp)

### How do I read a few lines from a compressed log?

An on-call engineer can use a sparse row index to read the lines around an error. On the HDFS workloads we measured, fixed-byte seekable Zstandard was faster and stayed within the storage budget. [Line Seek study](compression/line-seek/) · [Fastest measured frame sizes](compression/line-seek/ruby/benchmarks/results/summary.csv)

### How do I match timestamped readings to the latest available record?

A weather analyst can pair each wind sample with an earlier station report while enforcing a freshness limit. On the NOAA workload, a compiled linear merge was usually fastest. [Clock Repair study and alternatives](searching/clock-repair/)

### How do I find exact percentiles of hourly page traffic?

Cap and Select uses a small histogram to answer four exact rank queries on viewed pages. The study explains the percentile convention and when the exact tail-selection path is needed. [Cap and Select study](selection/cap-and-select/)

### How do I count a particular event type in JSON lines?

Guarded JSON Field checks a common record opening before scanning to the next line. On Apple M1 Pro, the Ruby prototype saved **9.7–10.7%** on the March GH Archive hour and used **4.5–5.7% more time** on the October confirmation hour. A change in event ID width forced every October record through fallback. The prototype remains research only. [Guarded JSON Field study](parsing/guarded-json-field/)

### How do I count matches in an Arrow dictionary column?

A payments analyst can count trips with selected payment codes without decoding a value for every row. On January 2024 yellow-taxi data, Dictionary Count was slower overall than the fixed native table loop on prepared dictionaries and direct native membership on raw Arrow integers. The prepared prototype won one of nine group checks and remains research only. [Dictionary Count and faster alternatives](aggregation/dictionary-count/)

## Using and verifying a result

The language guides for the ten full studies have source examples and pinned installations. A release requires **reproducibly lower elapsed time** against the fastest applicable independent competitor, with every preregistered group favoring the candidate in discovery and independent confirmation. The rule has no percentage floor. [Installation checks](sorting/exact-slot-sort/python/release/consumers/) · [Release rule](sorting/exact-slot-sort/python/release/)

The catalog audit rechecked the Lean models and earlier benchmarks under the current rule. It found a Ruby-only result worth distinguishing from the broader native comparison, and all three existing releases retained their original workload scopes. [Catalog audit and replay](prioritization/research-queue/audits/2026-11-29-catalog-review.md)

The published catalog runs covered 60 implementations across Linux, Windows and macOS, on x64 and Arm64. All three released packages passed consumer tests on all six platforms. Each test record describes its source revision and scope. [Native test matrix](sorting/exact-slot-sort/python/release/platforms/matrix.md) · [Rank Raster consumer checks](intervals/rank-raster-profile/python/benchmarks/platforms/) · [Cap and Select consumer checks](selection/cap-and-select/python/benchmarks/results/final-wheel/native-platforms.json)

## Reuse

**Every original file is dedicated to the public domain under CC0 1.0**, including code, tests, proofs, papers, figures and measurements. You can copy, change, sell or redistribute it without payment, permission or attribution. This covers earlier public revisions and all release archives. Bundled third-party data and code keep their own terms. [Full license](LICENSE) · [Download original CC0 source](sorting/exact-slot-sort/python/release/cc0/algorithms-cc0-source.zip?raw=true) · [File inventory and notices](sorting/exact-slot-sort/python/release/cc0/)
