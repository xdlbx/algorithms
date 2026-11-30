# Dictionary Count

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean proof](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Research only](../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](python/benchmarks/discovery/)

Original work is dedicated to the public domain under [CC0 1.0](../../LICENSE).

## What problem does this solve?

A payments analyst wants the number of trips paid with cash or another selected set of methods. A dictionary-encoded column stores each payment value once and gives each trip an integer index into that dictionary. Dictionary Count marks the accepted entries once, then counts matching indices while respecting missing values. In `[2, null, 1, 2]`, accepting cash code `2` counts two trips.

**Python remains research-only.** On January 2024 NYC yellow-taxi data, the fixed native vector table was faster in every worker’s pooled prepared-column comparison. Starting with raw payment codes, the direct native integer scan was faster in every worker and query group. These single-thread results cover CPython 3.12.13 with native C on macOS ARM64. [Fastest native controls](python/kernels.c) · [Paired measurements](python/benchmarks/discovery/summary.csv)

| Input already held by the caller | Candidate time ÷ strongest control time, pooled by worker | Query groups passing |
|---|---:|---:|
| Arrow dictionary column | 1.01–1.59× | 1 of 9 |
| Raw Arrow int64 column, including encoding | 7.05–7.10× | 0 of 9 |

![Three workers' paired candidate-to-control ratios for the cash, mixed and all-except-cash queries, shown separately for raw and prepared columns.](python/benchmarks/comparison.svg)

Each of the three processes ran three query groups over the same three disjoint slices of 65,536 trips. The first and middle slices had four dictionary entries. Every code in the final slice was zero. The queries describe three different requests, but two requests select the same methods on each nonconstant slice. The source supplies an application workload. The tests exercise nulls, offsets and larger dictionaries that these slices do not cover. July green-taxi data remains reserved. [Workload and decision rule](python/benchmarks/PREREGISTRATION.md) · [TLC data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

## Correctness and scope

Lean proves the decoded count agrees with physical dictionary membership, including null slots, complementary predicates, splitting a scan and the result bound. The proof models valid indices and natural-number counts. Differential tests cover actual Arrow and C representations, SIMD tails, slices with invalid payloads hidden by the null bitmap, repeated entries, signed 64-bit extremes and a million-row input. Runtime, compiler and timings are separate evidence. [Lean proof](DictionaryCount.lean) · [Executable tests](python/test_dictionary_count.py)

[Research paper](Dictionary-Count.pdf) · [Python source and example](python/) · [Reproduce the measurements](python/benchmarks/README.md) · [Refinements and remaining questions](python/benchmarks/REFINEMENTS.md)

## What changed after the first result?

A follow-up checked whether a one-entry dictionary lets the caller skip all 65,536 row lookups. On the already-observed constant slice it used 68.6–69.0% less time than the fixed vector scan. On the two nonconstant slices it used 1.16–1.24% more. A general constant-mask check recovered most of the same benefit. On raw columns, constructing the dictionary alone took 91.0–96.8% of the complete candidate time across the diagnostic worker and slice medians. [Diagnostic and limits](python/benchmarks/REFINEMENTS.md)
