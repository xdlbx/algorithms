# Clock Repair

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean proof checked](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json)

## What problem does this solve?

A weather analyst pairs each wind sample with the most recent station report available at that time. Given reports at 10:00 and 11:00, the match for a 10:45 sample is 10:00. For a 12:05 sample, the latest report is 65 minutes old, so a one-hour tolerance yields no match. When reports share a timestamp, the last row wins.

## Performance comparisons

**Research only.** Grouped Clock Repair took **1.68–1.73×** the elapsed time of the fastest independent comparator in two Python workers on Apple M1 Pro. It lost in all eight NOAA discovery months. Native linear merge was fastest most often. For a library-only Python path, Polars was the fastest of the three measured library controls by overall median in both workers. [Native linear merge](python/native.c) · [Polars backward as-of join](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join_asof.html) · [Timings by fixture](python/benchmarks/results/summary.csv)

![Grouped Clock Repair paired elapsed time relative to the fastest applicable control in eight NOAA months](python/benchmarks/comparison.svg)

## How it works

Predict the hourly slot, check actual neighboring timestamps, then try one adjacent slot before falling back to binary search. The grouped revision reuses a verified predecessor for consecutive queries and took about **60% less time** than predicting every query. The grouped merge control shared the same reuse and remained faster. Given sorted inputs with about six queries per observation, a linear scan has little search work to save. We would revisit this only with a workload that makes the merge advance across many unused observations and alternatives such as galloping remain costly. [Predeclared protocol](python/benchmarks/PROTOCOL.md) · [Closeout and queue audit](../../prioritization/research-queue/audits/2026-11-28-clock-repair.md)

## Verification and tests

Lean verified the predecessor certificate, duplicate handling, bounded repair with binary fallback, grouped emission and exact int64 ages after signed ordering. Executable tests compared 19,609 cases across seven implementations, including full-width integer inputs and a million-query case. Both measured workers also checked every output on the public workload. [Lean proof](ClockRepair.lean) · [Test entry point](python/benchmarks/discover.py)

## Source and package usage

The Python guide covers direct source use and the optional C bridge. No version qualified for a package release. [Python guide](python/) · [Paper](Clock-Repair.pdf) · [Benchmark reproduction](python/benchmarks/) · [CC0 reuse](../../README.md#reuse)
