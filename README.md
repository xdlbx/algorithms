# Algorithm benchmarks for sorting, time windows, set intersection and graph traversal

[![CC0 1.0 Universal for original work](sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Latest native tests of the released C++ and Rust packages](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml/badge.svg?branch=research%2Fplatform-checks)](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Aresearch%2Fplatform-checks) [![Native source tests on six platforms](sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](sorting/exact-slot-sort/python/release/platforms/matrix.md)

Use these benchmarks to choose how to sort bounded integers, find peak event counts across time windows, count shared IDs in sorted sets, or compute unweighted shortest-path distances on a road network. The studies include the input data, the competing code and results you can reproduce. [Compare algorithms by workload](sorting/exact-slot-sort/python/release/alternatives.md)

## Released implementations

**Would a burst alert fire if the reporting minute started a few seconds later?** Suppose three pickups occur at 12:00:59, 12:01:00 and 12:01:01. A dashboard using ordinary clock minutes reports a busiest minute of two pickups. Start each minute at 30 seconds past the minute and all three land together. An alert set to fire above two would give a different answer for the same events.

**Rank Raster Profile** tells you how sensitive that peak is to the clock boundary. In this example, 2 of the 60 possible whole-second alignments give a peak of two and the other 58 give a peak of three. A monitoring engineer could run the same check on recorded server requests before choosing an alert threshold. [Worked example and algorithm](intervals/rank-raster-profile/#what-problem-does-this-solve)

**Why yellow and green taxis?** The New York City Taxi and Limousine Commission publishes pickup times for both services. We used just the timestamps, taking 32,768 pickups per date from the yellow records and 4,096 from the green records to see how the implementations handled a sparser sample. The table reports time to compute the profile against the fastest independent implementation we measured for each date on Apple M1 Pro. [NYC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Yellow-taxi sampling](intervals/rank-raster-profile/python/benchmarks/corpus/) · [Green-taxi sampling](intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer/)

| Release and bin width | Change in median time |
|:---|:---|
| [Rust&nbsp;v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0)<br>60&nbsp;seconds | **25.9–29.0% less** on yellow&nbsp;taxis<br>**16.4–19.5% less** on green&nbsp;taxis |
| [C++&nbsp;v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0)<br>300&nbsp;seconds | **12.5–16.8% less** on yellow&nbsp;taxis<br>48.9–54.9% more on green&nbsp;taxis |

[Rust crate and usage](intervals/rank-raster-profile/rust/) · [C++ header and usage](intervals/rank-raster-profile/cpp/)

> [!IMPORTANT]
> **Of the 60 implementations in the ten full studies, the other 58 are research only. All five research sorts were slower than the fastest established methods on the public sorting benchmarks.** On one million bounded integers, Ruby's `Array#sort!` took **110.71 ms** against **117.11 ms** for Ruby Exact Slot Sort. A NumPy histogram including the round trip through a Python list took **49.12 ms** against **164.73 ms** for Python Exact Slot Sort. The comparison guide names the fastest tested method for each workload and links to the code you can use. [Which algorithm was fastest?](sorting/exact-slot-sort/python/release/alternatives.md) · [Ruby’s built-in sort](https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21) · [Tested NumPy implementation](sorting/exact-slot-sort/python/benchmarks/benchmark.py) · [Measurements](sorting/exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)

All **60 implementations** from the ten completed studies passed their declared source test suites on Linux, Windows and macOS, on both x64 and Arm64. Each of the 360 entries names the suite and its limitations. [Native test matrix](sorting/exact-slot-sort/python/release/platforms/matrix.md)

The released C++ and Rust packages also passed their shipped tests and 127 independent consumer cases per language on each of those six platforms. [Platform checks and particular machines](intervals/rank-raster-profile/python/benchmarks/platforms/) · [Public job results](https://github.com/xdlbx/algorithms/actions/runs/46174619989)

These timing figures are Apple M1 Pro results. Each taxi service supplied 16 dates. We paired each date with its fastest independent competitor and report the range of median time changes across two months and two runs. Rust won every date in both taxi workloads. C++ won every yellow-taxi date and lost every green-taxi date. On Linux, both versions missed the release threshold on AMD EPYC and Intel Xeon. Python, Ruby, and Java also missed the threshold. [Benchmark data and reproduction](intervals/rank-raster-profile/python/benchmarks/) · [Linux replication](intervals/rank-raster-profile/python/benchmarks/linux-x86/)

For sorted timestamps, the position of the last event at a given second gives the cumulative count through that second. Rank Raster uses these positions to evaluate every clock alignment. [Algorithm and worked example](intervals/rank-raster-profile/) · [Research paper](intervals/rank-raster-profile/Rank-Raster-Profile.pdf) · [Lean proof](intervals/rank-raster-profile/RankRasterProfile.lean)

![Elapsed-time changes for C++ and Rust across Apple, AMD, and Intel processors on two taxi workloads](intervals/rank-raster-profile/python/paper/transfer-comparison.png)

## Research by problem

The research queue starts with the job someone needs to do. An on-call engineer might need 32 lines around an error in a compressed log. A weather analyst might need the last station reading available when a wind sample was taken. Each proposal describes who needs the answer, what they receive, and which existing method an improvement would have to beat. [Explore the proposed applications in priority order](RESEARCH_QUEUE.md)

As of November 28, 2026, **ten full studies cover 60 algorithm–language implementations, with two independently versioned releases from one algorithm**. Two additional discovery studies tested sorted sets and graph traversal. Each study includes a paper, a Lean correctness proof, runnable implementations, tests, and performance results.

### How do I find peak event counts when time-window boundaries shift?

An engineer sizing a batch processor may need the full range of peak loads or may already know the processor can accept two events per batch. A peak profile gives the distribution of busiest-batch sizes. A capacity counter answers the narrower question “How many choices of the clock boundary would have kept every batch at or below two?” In the three-pickup example above, that count is two.

A direct Ruby C extension reduced the cost of calling Rank Raster on packed timestamps. With YJIT, the extension used **16.9–21.2% less median time** than Fiddle calling the same kernel. An eight-stream frequency histogram brought the algorithm’s advantage down to **1.9–6.2%**. Rank Raster won 25 of 32 comparisons and missed the Ruby release rule. [Ruby study, chart and local research gem](intervals/rank-raster-profile/ruby/benchmarks/packed-60/)

In the latest Python study, PyPy's JIT let pure-Python Rank Raster beat the original histogram in 30 of 32 comparisons on ordinary taxi timestamp lists. A rolling or fused frequency counter finished first in all 32. Rank Raster took 11.7–18.2% more median time than the fastest independent method, so the Python port remains research-only. [PyPy study and comparison chart](intervals/rank-raster-profile/python/benchmarks/pypy-900/)

| Interval study | What it computes |
|---|---|
| [Rank Raster Profile](intervals/rank-raster-profile/) | The distribution of peak bin loads across clock alignments, using cumulative ranks. |
| [Peak Pair Profile](intervals/peak-pair-profile/) | The same distribution, using sampled events to identify bins that could exceed a known load. |
| [Phase Window Counter](intervals/phase-window-counter/) | The number of clock alignments that keep every bin within a capacity limit. |
| [Anchor Mask Counter](intervals/anchor-mask-counter/) | The feasible alignments when a short gap restricts the candidates to a small set. |
| [Cadence Fold Counter](intervals/cadence-fold-counter/) | The number of feasible alignments after compressing overlapping capacity constraints. |

### Which sort is fastest for an array of unsigned integers?

A meter can take readings on a schedule even when its files arrive out of order. Sorting the timestamp keys recovers their chronology. A file comparison tool faces a similar ordering problem when workers report byte offsets in different blocks. The five studies explore regular spacing, two keys landing in one slot and missing observations. Public integer benchmarks also test what happens when keys have no such pattern. [Meter example](sorting/mean-width-pair-sort/#what-problem-does-this-solve) · [File-offset example](sorting/exact-slot-sort/#what-problem-does-this-solve)

For ten million uniform 64-bit keys restricted to the known PBBS range, the one-worker CMU radix sort took **50.68 ms** including result writeback. The five C++ research sorts took **633.64–647.19 ms**. The same benchmark identifies when a counting sort, a NumPy histogram, or Ruby’s in-place sort was faster in its own language. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Integer sorting benchmark and measurements](sorting/exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

The C# Exact Slot Sort port beat the fastest independent competitor in 11 of 12 comparisons on constructed jittered slots and 0 of 72 comparisons on public data across .NET 10 JIT, .NET 11 JIT and .NET 10 Native AOT. It remains a research implementation. C# adds 428 respondents beyond the previous eight source languages in the 2026 Stack Overflow survey, bringing the catalog to 13,401 of 14,099 language-grid respondents (95.049%). [C# study and chart](sorting/exact-slot-sort/csharp/benchmarks/) · [Language coverage](sorting/exact-slot-sort/python/release/language-roster/)

The five sorting studies prove guarantees for structured unsigned integer inputs. Established algorithms led on the public sorting benchmarks, so all five remain research implementations. A later attempt to use Rank Raster for stable merging also lost on the million-key PBBS-derived inputs. [Public sorting benchmarks](sorting/exact-slot-sort/python/benchmarks/public-workloads/) · [Stable-merge experiment](intervals/rank-raster-profile/python/benchmarks/stable-merge-transfer/)

| Sorting study | Input structure explored |
|---|---|
| [Exact Slot Sort](sorting/exact-slot-sort/) | One key per power-of-two bucket. |
| [One-Spill Sort](sorting/one-spill-sort/) | A single excess key in a bucket. |
| [Twin-Bucket Sort](sorting/twin-bucket-sort/) | Up to two records in a power-of-two bucket. |
| [Any-Spacing Pair Sort](sorting/any-spacing-pair-sort/) | Regular spacing with an unknown interval. |
| [Mean-Width Pair Sort](sorting/mean-width-pair-sort/) | Fitted integer bucket widths and missing observations. |

### How do I count IDs shared by two sorted lists?

A catalog can show how many products satisfy both “in stock” and “blue.” Each filter supplies a sorted list of product IDs. The overlap is the number the shopper sees. A related queue proposal asks only whether at least eight products remain, which could let the search stop sooner. [Threshold-query proposal](RESEARCH_QUEUE.md#threshold-postings)

For a one-time intersection of two packed arrays of distinct 32-bit IDs on Apple M1 Pro, native four-lane SIMD was the fastest tested method on 119 of 199 census posting-list pairs in one Python worker and 120 in another. Bracket Count took **54–60% more time** at the median paired comparison. When the inputs were already Roaring bitmaps, PyRoaring's `intersection_cardinality` beat Bracket Count on 198 of 199 pairs in both workers. The study stopped after discovery. [Bracket Count results](sets/bracket-count/python/benchmarks/discovery/) · [Tested native intersection algorithms](sets/bracket-count/python/benchmarks/discovery/counts.cpp) · [PyRoaring cardinality API](https://pyroaringbitmap.readthedocs.io/en/latest/)

### Which breadth-first search is fastest for road-network hop distances?

A map editor checking a road extract can start at one junction, inspect all junctions within two road segments and flag any disconnected ones. Breadth-first search gives the minimum number of segments to each junction. Estimating a driver's arrival time would also require travel-time information. [Road graph and worked example](graphs/road-frontier-tiles/#what-problem-does-this-solve)

On the complete Pennsylvania road graph from Stanford SNAP, a simple level frontier or FIFO queue produced the fastest single-threaded C++ distance vector at every tested source. Grouping vertices into tiles took **35.9–37.5% more time** at the paired median in two workers. GAPBS and SuiteSparse/LAGraph were also measured. All 384 results matched an independently checked distance vector. [C++ BFS methods and timings](graphs/road-frontier-tiles/cpp/discovery/) · [Tested queue and frontier implementations](graphs/road-frontier-tiles/cpp/discovery/traversal.hpp) · [Stanford road-network dataset](https://snap.stanford.edu/data/roadNet-PA.html)

## Using and verifying a result

Start in `<class>/<algorithm>/` for the paper, proof, and release decisions. Open the language folder for direct-source examples, installation instructions, and tests. Each release has its own language tag and downloadable ZIP with the package, tests, paper, proof, and checksums. Each language guide gives a tested GitHub dependency or pinned-source build for the relevant package manager. [Package-manager checks](sorting/exact-slot-sort/python/release/consumers/)

Lean verifies the mathematical result. Independent oracles check implementation outputs. A performance release normally requires at least **10% lower paired median elapsed time** against the strongest applicable independent competitor, with every tested date or group favoring the candidate in both discovery and confirmation. Closely related variants are also timed and reported separately. Public versions retain their original tags and assets as the evidence evolves. [Release policy and verifier](sorting/exact-slot-sort/python/release/) · [Reproduce the interval test coverage](sorting/exact-slot-sort/python/paper/INTERVAL-TESTS.md)

## Reuse

**Every line of every original project file is dedicated to the public domain under CC0 1.0 Universal.** You may copy, modify, use, sell, sublicense your own products, or redistribute our work in any form, including in commercial and closed-source projects. You owe no attribution, fee, or request for permission. Where a public-domain dedication cannot fully take effect, CC0 supplies a fallback license. This applies to the original implementations, tests, Lean proofs, documentation, papers, figures, and original measurements. It also applies to the project’s own material in earlier public revisions and both Rank Raster Profile v0.1.0 release archives. [Full legal terms](LICENSE) · [Plain-language CC0 summary](https://creativecommons.org/publicdomain/zero/1.0/)

**For a copy you can reuse from the first project file to the last, download the CC0 source ZIP.** It contains the original implementations and proofs from the ten full performance studies. The repository license also covers our original research-queue tools and newer discovery experiments. Its reviewed inventory and checksums identify exactly what you receive. [Download the CC0 source](sorting/exact-slot-sort/python/release/cc0/algorithms-cc0-source.zip?raw=true) · [File inventory and verification](sorting/exact-slot-sort/python/release/cc0/)

The complete research repository also keeps other authors’ code and datasets so readers can reproduce the comparisons. Their rights holders set the terms for those materials. Examples include bundled sorting libraries and benchmark tools, UCI meter readings, PhysioNet annotations, Google cluster data, and survey records. The source guides identify the applicable terms. Where a research artifact incorporates an external source, retain that source’s applicable terms. CC0 addresses copyright and related rights. Patents and trademarks are outside its scope. [Bundled library notices](sorting/exact-slot-sort/cpp/benchmarks/third_party/) · [Sorting benchmark sources](sorting/exact-slot-sort/python/benchmarks/public-workloads/) · [Input data for the interval studies](intervals/cadence-fold-counter/python/benchmarks/prior/) · [Survey data attribution](sorting/exact-slot-sort/python/release/language-roster/)
