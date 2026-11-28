# Compiler study of Mean-Width Pair Sort

[Algorithm guide](../../README.md) · [C++ implementation](../README.md) · [Research paper](../../Mean-Width-Pair-Sort.pdf)

## Overview

Replacing a per-key division changed the generated instructions on all four compiler settings. On an Apple M1 Pro, the range-certified version improved the median matched time in nine of fourteen workload/size combinations with Apple Clang at `-O3 -mcpu=native`. The 65,536 real timestamps were 0.864× as fast as the original by the paired measure. The same cell was 1.167× as fast at `-O2 -mcpu=native`. The original algorithm remains the reference implementation.

## Arithmetic

Let B = 2⁶⁴, x be a nonnegative key offset from the smallest observed key, R the maximum offset, and W = floor(R/n)+1. For n ≥ 2 the fit always gives W > 0. Each variant calls the existing pair scatter with the same number of bins and the same fallback. All scratch allocation and placement occur inside the timed call. [Study implementation](reciprocal.hpp) · [Original sorter](../sort.hpp)

- **Original division.** Return floor(x/W) using C++ unsigned division.
- **Lower reciprocal.** Precompute m = floor((B−1)/W). Compute p = floor(xm/B) by taking the high half of the product. Since m ≤ B/W ≤ m+1 and x < B, p is either the desired quotient or one below it. Return p + [x−pW ≥ W]. The product pW never exceeds x. This works for W = 1 as well.
- **Range-certified reciprocal.** Handle W = 1 by returning x. Otherwise compute M = m+1 and e = MW−B. The low word of MW is exactly e. When the high half of Re is zero, every x ≤ R has 0 ≤ xe/B < 1. Consequently floor(xM/B) = floor((x + xe/B)/W) = floor(x/W). If the certificate fails, use the corrected lower reciprocal. The branch on the certificate occurs before the scatter loop.

Reciprocal division and exact conditions for restricted numerators predate this experiment. Here the sort's existing pass over the keys supplies the upper bound R. The certificate is sufficient and inexpensive to test. [Granlund and Montgomery, PLDI 1994](https://doi.org/10.1145/178243.178249) · [Lemire, Bartlett and Kaser, Heliyon 2021](https://doi.org/10.1016/j.heliyon.2021.e07442)

## Machine code and verification

In each optimized ARM64 binary the ordinary placement loop contains one `udiv` per key it visits. The lower-reciprocal loop contains one `umulh`, `msub`, `cmp` and `cinc`. The upper-certified loop uses one `umulh`; the W = 1 loop uses subtraction alone to form the bin. These static counts cover address computation. The full call still pays setup costs, including hardware division when fitting the width and computing the multiplier. The extraction script locates the instantiated production scatter loops in the emitted translation unit. [Instruction counts](assembly-counts.csv) · [Assembly excerpts](assembly-excerpts.s) · [Extraction script](audit_assembly.py)

The sanitizer build checked 6,198,300 quotient cases against native unsigned division. Coverage included every pair of numerator 0–4,095 and denominator 1–1,024, divisors near every power of two, numerators around exact multiples, certificate boundaries and two million random cases. Of these comparisons, 4,213,725 also exercised an accepted upper certificate. Another 2,003 differential sort checks covered empty and singleton inputs, duplicates and word extremes. Every timed candidate output and mean-width route was independently checked. [Arithmetic and sort checks](check.cpp) · [Standalone Lean study](../../MeanWidthPairSort.lean)

## Measurements

Apple M1 Pro, arm64, macOS 15.7.7 build 24G720, Apple Clang 17.0.0 (clang-1700.0.13.5), libc++. Each translation unit used C++20 and `-DNDEBUG`. The four builds crossed `-O2` and `-O3` with `-mcpu=generic` and `-mcpu=native`. All used `-D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS` for the vendored Ska implementation. Every profile linked the same Highway 1.4.0 VQSort control compiled with `-O3 -mcpu=native`. Generic therefore refers to the main translation unit. The hash of the vendored Highway archive is `36f672ab48ddb3c8555e9e89e16fe400cd7d16c6eb455a1a3d0c146a63ababdc`.

The primary panel has 4,928 measured calls across eleven methods. There are eight measured fixtures per family and size, plus a discarded round zero. All four compiler builds see identical inputs; the driver shuffles build order each repetition and launches a fresh process per build/round. Within it, family/size order and method order are seeded and shuffled. The driver verifies input SHA-256 before the runs and holds the shared timing lock. The complete sort is timed from function entry to return, including extrema scans, divider initialization, allocation, writes, emitting and fallback whenever reached. Disk I/O, cloning the unsorted input and independently validating outputs are outside timing. The checked array is an exact element-wise comparison to `std::sort`; the independent route check counts consecutive equal addresses on the sorted reference.

The UCI input families use the first n recorded civil-time timestamps, in seconds, and the first n observed voltage readings, converted exactly to integer centivolts. Each repetition independently shuffles the observed multiset. Synthetic families comprise a shuffled dense range starting at zero, strata of width 7,501, uniform uint64s, strata of width 63 near UINT64_MAX and very wide strata spanning almost the full machine word. The full-span family deliberately exercises the corrected lower path after testing the range certificate. See the generator for every distribution, seed and extraction rule. The source UCI data are credited to Georges Hebrail and Alice Berard under CC BY 4.0. [UCI dataset](https://doi.org/10.24432/C58K54) · [License](https://creativecommons.org/licenses/by/4.0/) · [Generator](fixtures.py) · [Fixture hashes](fixture-manifest.csv)

The controls are `std::sort`, Highway VQSort, Ska radix, byte LSD radix with constant-digit skipping, raw counting, compressed counting, Exact Slot Sort and Any-Spacing Pair Sort. The table reports native `-O3` medians. The per-key times are marginal medians over eight inputs. The ratio is the median of original/modified times on each matched input; values above one favor the modified sort. The fastest general control uses the lowest marginal median among the six established sorting controls. Other settings, both research sort controls, paired minima/maxima, every individual timing and route appear in the CSVs. Eight repetitions on one CPU leave sizable variation in several cells. [Primary results](summary.csv) · [Raw calls](timings.csv)

| Family | n | Original ns/key | Certified ns/key | Original/certified | Best general control | Control/certified |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| dense | 65,536 | 2.03 | 1.81 | 1.155× | compressed-count | 1.119× |
| dense | 262,144 | 2.53 | 2.49 | 0.991× | counting | 0.848× |
| fullspan strata | 65,536 | 6.07 | 5.37 | 1.093× | ska-radix | 1.645× |
| fullspan strata | 262,144 | 7.06 | 6.73 | 1.052× | ska-radix | 1.821× |
| near max | 65,536 | 4.16 | 4.83 | 1.023× | lsd-radix | 0.875× |
| near max | 262,144 | 5.97 | 5.80 | 1.094× | lsd-radix | 0.936× |
| nondyadic strata | 65,536 | 6.81 | 5.96 | 1.093× | lsd-radix | 0.792× |
| nondyadic strata | 262,144 | 5.48 | 6.13 | 1.067× | lsd-radix | 0.873× |
| trace seconds | 65,536 | 1.80 | 1.96 | 0.864× | lsd-radix | 2.251× |
| trace seconds | 262,144 | 2.56 | 2.63 | 0.981× | lsd-radix | 6.303× |
| trace voltage | 65,536 | 31.56 | 31.89 | 0.988× | counting | 0.030× |
| trace voltage | 262,144 | 30.74 | 30.97 | 0.999× | counting | 0.024× |
| uniform64 | 65,536 | 45.22 | 44.45 | 1.021× | lsd-radix | 0.211× |
| uniform64 | 262,144 | 49.95 | 50.14 | 1.001× | lsd-radix | 0.197× |

At native `-O3` the corrected-only implementation improved the median in 10 of 14 cells, with paired ratios ranging from 0.871× to 1.136×. The corresponding range-certified ratios ranged from 0.864× to 1.155×. When duplicates forced fallback on the voltage trace or uniform words, divider choice had little influence on total time. At 262,144 voltage observations the raw counting control took about 2.4% of the certified sort's time. For real timestamps at that size, byte LSD radix took 6.30× the certified sort's time.

## Established invariant-divider control

A separately locked, native `-O3` experiment compared all three variants to the standard and branchfree unsigned 64-bit scalar dividers from libdivide v5.3.0. Each divider was constructed from the observed width inside the timed call, with the same scatter, copy, acceptance test and fallback as the other variants. The branchfree version uses the identity at W = 1, a divisor its unsigned generator excludes. The 560 measured calls cover the same 112 input fixtures. This batch used its own shuffled method order. [libdivide project](https://libdivide.com/) · [Pinned source and license](https://github.com/ridiculousfish/libdivide/tree/3816ea44bd530253beb76294591dffda258119cd) · [Raw calls](libdivide-timings.csv) · [Paired comparisons](libdivide-summary.csv)

On 65,536 near-maximum stratified keys, the faster libdivide variant by marginal median took 1.151× the certified implementation's paired time. On real seconds at the same length the ratio was 0.838×, favoring libdivide. At 262,144 full-span keys it was 0.938×. The certificate therefore did not consistently beat the established invariant-divider implementations.

## Reproduce

Run these commands from this directory on a 64-bit little-endian host with Python 3 and Clang supporting unsigned 128-bit integer products. The assembly extraction is specific to the recorded Apple ARM64 assembly syntax. The archived full timing panel took place on one machine. No CPU governor or core affinity was configured.

```sh
scratch=$(mktemp -d)
curl -fL 'https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip' -o "$scratch/uci.zip"
python3 fixtures.py "$scratch/uci.zip" "$scratch/fixtures"
cmp fixture-manifest.csv "$scratch/fixtures/manifest.csv"
python3 run.py "$scratch/fixtures" "$scratch/build" "$scratch/timings.csv"
python3 summarize.py "$scratch/timings.csv" "$scratch/summary.csv"
python3 audit_assembly.py "$scratch/build" "$scratch"
python3 libdivide_control.py "$scratch/fixtures" "$scratch/build" "$scratch/libdivide-timings.csv"
python3 summarize.py "$scratch/libdivide-timings.csv" "$scratch/libdivide-summary.csv"
```

The UCI archive is checksum-verified before parsing. The libdivide control retrieves and verifies its header and license by commit and SHA-256 in the temporary build directory. The original C++ algorithm and its package entry point use ordinary unsigned division.
