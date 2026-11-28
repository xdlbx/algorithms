# Cap and Select

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean verification](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json)

## What problem does this solve?

An analyst can summarize traffic by returning four exact view counts from an hour of Wikipedia page data. For `[1, 1, 2, 4, 20]`, the median is **2** and the 90th percentile is **4** under the rank rule `floor(p × (n − 1))`. The workload contains observed pages.

## Performance comparisons

**Discovery lead.** The striped C++ kernel called from Python used **73.4–73.6% less median time** than the fastest measured control on each paired round, across two workers on Apple M1 Pro. It won all eight January Wikimedia hours in both workers. A same-contract challenger built from Zstandard's four-table histogram is still outstanding. The July confirmation data remain sealed and the release decision is pending. [Per-hour comparison](python/benchmarks/results/summary.csv) · [Wikimedia workload](https://dumps.wikimedia.org/other/pageviews/readme.html) · [Upstream histogram](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c)

![Paired elapsed time of the striped method relative to the fastest measured control](python/benchmarks/comparison.svg)

All 32 requested ranks across the eight hours fell within the cap. The largest selected value was 124. The four private histograms cut about 74% of elapsed time versus the same algorithm with one table. Zstandard already uses four tables for byte-frequency counting. This study tests its application to exact rank selection from uint32 inputs and preserves an exact fallback for counts over 255.

## Verification and tests

Lean verifies the lane reduction, exact histogram counts, the condition for a low rank, and the adjusted rank for exact tail selection. The proof compares against full numeric sort. Executable tests covered 952 valid fixtures across seven implementations, including uint32 extremes and a million-value fixture, and rejected invalid ranks. The benchmark workers checked all outputs against full sort. [Lean proof](CapAndSelect.lean) · [Tests and evidence](python/benchmarks/)

## Source and package usage

[Python source guide](python/) · [Discovery paper](Cap-and-Select.pdf) · [Preregistered study](python/benchmarks/PROTOCOL.md) · [Run closeout](../../prioritization/research-queue/audits/2026-11-28-cap-and-select.md) · [CC0 reuse](../../README.md#reuse)
