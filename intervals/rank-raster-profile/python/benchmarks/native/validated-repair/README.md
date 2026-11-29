# Checked rank repair in C++

The released C++ Rank Raster Profile tells a reporting system how often shifting a clock boundary changes its peak event count. An experimental 16-bit sibling looked faster on the original yellow-taxi study. On eight fresh January dates, its advantage disappeared when it had to reject unsorted inputs before using a timestamp as a memory address. **The released v0.1.0 remains the measured choice.** [Release](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0) · [Preregistered protocol](PLAN.md)

### Elapsed time on Apple M1 Pro

Each cell is the median of 72 average call times, in microseconds. Each call took 32,768 sorted pickup times, evaluated all 300 reporting-window alignments, returned the complete sparse histogram, and verified the answer. Source extraction and the independent oracle ran before timing.

| C++ implementation | Worker A | Worker B |
|---|---:|---:|
| Released v0.1.0 | 15.320 | 15.391 |
| Checked sibling adapted to the public span API | 15.235 | 15.344 |
| Original vector sibling with the order check | 15.320 | 15.388 |
| Original vector sibling assuming sorted input | 10.084 | 10.130 |
| Eight-stream 16-bit frequency control | 18.539 | 18.543 |
| Eight-stream 32-bit frequency control | 19.400 | 19.569 |
| Explicit eight-stream 32-bit frequency control | 19.535 | 19.593 |

The release was the fastest eligible control in all 144 paired rounds. The candidate took **0.99657** and **1.00057** times its elapsed time at the paired medians. It won **7/8** and **3/8** date medians, respectively. Ratios are computed within rounds before taking the median. Both workers missed the 0.90 threshold, so the reserved May dates stayed untimed. [Worker A](results/discovery-A.csv) · [Worker B](results/discovery-B.csv) · [Input digests and complete answers](results/discovery-fixtures.csv)

### What the order check costs

Both dense kernels retain the last rank written to each timestamp and repair empty coordinates using a prefix maximum. The adaptation uses a 16-bit rank for up to 65,535 keys, preserves span access without copying and delegates other input shapes to the release. For n keys, span s, width w and peak load h, the dense route takes O(n + s + w) time and O(s + w + h) auxiliary space, including histogram counts. The original vector routine cost about a third less time when it could assume sorted input. Adding the same complete validation accounted for the apparent opportunity on these fixtures. Reopen this line if a different mechanism can check the full order while safely avoiding a separate pass and passes the same contract tests. [Checked candidate](checked_repair.hpp) · [Original experiment](../refined.hpp)

Lean 4.36.0 rechecked the existing `native_scatter_index` and `allocated_raster_pipeline` theorems with warnings treated as errors. The adaptation retains their rank recurrence and allocated bounds. Those theorems describe the mathematical raster. AddressSanitizer and UndefinedBehaviorSanitizer ran 49,149 exhaustive input/width cases and 512 random cases. The suite additionally checked subspans, interior inversions, unsigned extrema, 65,535/65,536-key dispatch and a million-element input. All 64,512 timed calls matched the corresponding oracle output. [Canonical proof](../../../../RankRasterProfile.lean) · [Regression tests](test.cpp) · [Independent oracle](../../corpus/oracle.cpp)

### Reproduction

Run from the repository root with Python 3.12, NumPy and PyArrow, C++20 Apple Clang, and Lean 4.36.0. The recorded host used Apple Clang 17.0.0 (clang-1700.0.13.5), macOS 15.7.7 on Apple M1 Pro, NumPy 2.5.5 and PyArrow 19.0.1. The runner verifies the full Parquet source digest before reusing the original extraction code. The two workers time the same dates with independently randomized schedules.

```sh
study=intervals/rank-raster-profile/python/benchmarks/native/validated-repair
work=$(mktemp -d)
shasum -a 256 -c "$study/FROZEN.sha256"
shasum -a 256 -c "$study/results/SHA256SUMS"
python3 -B "$study/run.py" verify "$study/results"
lean +leanprover/lean4:v4.36.0 -DwarningAsError=true intervals/rank-raster-profile/RankRasterProfile.lean
python3 -B "$study/run.py" build "$work"
python3 -B "$study/run.py" discovery "$work"
```
