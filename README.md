# Algorithms

## Released implementations

**Rank Raster Profile is available in Rust and C++.** It computes how the busiest time bin changes as the start of a reporting window shifts. Both implementations beat the fastest independent competitor we measured on Apple M1 Pro using real New York City taxi pickup times. Rust also kept its lead on the smaller green-taxi workload.

| Implementation | Window | Yellow taxis, 32,768 pickups per date | Green taxis, 4,096 pickups per date | Get the release |
|---|---:|---:|---:|---|
| [Rust](intervals/rank-raster-profile/rust/) | 60 seconds | **25.9–29.0% less time** | **16.4–19.5% less time** | [Rust v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0) |
| [C++](intervals/rank-raster-profile/cpp/) | 300 seconds | **12.5–16.8% less time** | 48.9–54.9% more time | [C++ v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0) |

These are Apple M1 Pro results. Each taxi service supplied 16 dates. We paired each date with its fastest independent competitor and report the range of median time changes across two months and two runs. Rust won every date in both taxi workloads. C++ won every yellow-taxi date and lost every green-taxi date. On Linux, both versions missed the release threshold on AMD EPYC and Intel Xeon. Python, Ruby, and Java also missed the threshold. [Benchmark data and reproduction](intervals/rank-raster-profile/python/benchmarks/) · [Linux replication](intervals/rank-raster-profile/python/benchmarks/linux-x86/)

For sorted timestamps, the position of the last event at a given second gives the cumulative count through that second. Rank Raster uses these positions to evaluate every clock alignment. [Algorithm and worked example](intervals/rank-raster-profile/) · [Research paper](intervals/rank-raster-profile/Rank-Raster-Profile.pdf) · [Lean proof](intervals/rank-raster-profile/RankRasterProfile.lean)

![Elapsed-time changes for C++ and Rust across Apple, AMD, and Intel processors on two taxi workloads](intervals/rank-raster-profile/python/paper/transfer-comparison.png)

## Research by problem

As of November 28, 2026, the collection has **10 studies, 59 algorithm–language implementations, and two independently versioned releases**. Each study includes a paper, a Lean correctness proof, runnable implementations, tests, and performance results.

A direct Ruby C extension reduced the cost of calling Rank Raster on packed timestamps. With YJIT, the extension used **16.9–21.2% less median time** than Fiddle calling the same kernel. An eight-stream frequency histogram brought the algorithm’s advantage down to **1.9–6.2%**. Rank Raster won 25 of 32 comparisons and missed the Ruby release rule. [Ruby study, chart and local research gem](intervals/rank-raster-profile/ruby/benchmarks/packed-60/)

In the latest Python study, PyPy's JIT let pure-Python Rank Raster beat the original histogram in 30 of 32 comparisons on ordinary taxi timestamp lists. A rolling or fused frequency counter finished first in all 32. Rank Raster took 11.7–18.2% more median time than the fastest independent method, so the Python port remains research-only. [PyPy study and comparison chart](intervals/rank-raster-profile/python/benchmarks/pypy-900/)

| Interval study | What it computes |
|---|---|
| [Rank Raster Profile](intervals/rank-raster-profile/) | The distribution of peak bin loads across clock alignments, using cumulative ranks. |
| [Peak Pair Profile](intervals/peak-pair-profile/) | The same distribution, using sampled events to identify bins that could exceed a known load. |
| [Phase Window Counter](intervals/phase-window-counter/) | The number of clock alignments that keep every bin within a capacity limit. |
| [Anchor Mask Counter](intervals/anchor-mask-counter/) | The feasible alignments when a short gap restricts the candidates to a small set. |
| [Cadence Fold Counter](intervals/cadence-fold-counter/) | The number of feasible alignments after compressing overlapping capacity constraints. |

The five sorting studies prove guarantees for structured unsigned integer inputs. Established algorithms led on the public sorting benchmarks, so all five remain research implementations. A later attempt to use Rank Raster for stable merging also lost on the million-key PBBS-derived inputs. [Public sorting benchmarks](sorting/exact-slot-sort/python/benchmarks/public-workloads/) · [Stable-merge experiment](intervals/rank-raster-profile/python/benchmarks/stable-merge-transfer/)

| Sorting study | Input structure explored |
|---|---|
| [Exact Slot Sort](sorting/exact-slot-sort/) | One key per power-of-two bucket. |
| [One-Spill Sort](sorting/one-spill-sort/) | A single excess key in a bucket. |
| [Twin-Bucket Sort](sorting/twin-bucket-sort/) | Up to two records in a power-of-two bucket. |
| [Any-Spacing Pair Sort](sorting/any-spacing-pair-sort/) | Regular spacing with an unknown interval. |
| [Mean-Width Pair Sort](sorting/mean-width-pair-sort/) | Fitted integer bucket widths and missing observations. |

## Using and verifying a result

Start in `<class>/<algorithm>/` for the paper, proof, and release decisions. Open the language folder for direct-source examples, installation instructions, and tests. Each release has its own language tag and downloadable ZIP with the package, tests, paper, proof, and checksums. Pin the tag for a released implementation or the full source commit for a research revision.

Lean verifies the mathematical result. Independent oracles check implementation outputs. A performance release normally requires at least **10% lower paired median elapsed time** against the strongest applicable independent competitor, with every tested date or group favoring the candidate in both discovery and confirmation. Closely related variants are also timed and reported separately. Public versions retain their original tags and assets as the evidence evolves. [Release policy and verifier](sorting/exact-slot-sort/python/release/) · [Reproduce the interval test coverage](sorting/exact-slot-sort/python/paper/INTERVAL-TESTS.md)

The original code and papers retain their default copyright terms. Third-party benchmark code and datasets carry their own licenses and attribution notices. [Sorting benchmark sources](sorting/exact-slot-sort/python/benchmarks/public-workloads/) · [Source data for the interval studies](intervals/cadence-fold-counter/python/benchmarks/prior/)
