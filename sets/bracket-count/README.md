# Bracket Count

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean proof](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![No qualifying speed advantage](../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](python/benchmarks/discovery/)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. Bracket Count was slower on the public census data.** The quickest one-shot method changed by input. The candidate took 54–60% more time at the paired median across two CPython workers. Four-lane SIMD was fastest on 119 and 120 of 199 pairs. If both inputs are already Roaring bitmaps, their native cardinality query was quicker on 198 of 199 pairs in both workers. [Actual SIMD intersection](python/benchmarks/discovery/counts.cpp#L100) · [PyRoaring API](https://pyroaringbitmap.readthedocs.io/en/latest/) · [Method comparisons](python/benchmarks/discovery/results/methods.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A search interface can display how many documents satisfy two filters. Give it the filters’ sorted lists of distinct document IDs and it returns the exact overlap count.

For `[2, 4, 9, 15]` and `[1, 4, 9, 12]`, the answer is **2** because IDs 4 and 9 occur in both. A caller asking whether at least three documents match can immediately answer no. [Public benchmark sets](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2) · [One-shot and prepared comparisons](python/benchmarks/discovery/)

The measured implementation accepts unsigned 32-bit integers and clips both arrays to their common key range. If one clipped segment fills every integer between its endpoints, two bounds queries give the count. Other cases use a merge or galloping search.

The Lean model and C++ returned the same route and count on 8,201 test pairs. [Deepened proof](BracketCount.lean) · [Reproduce the model and mutation tests](python/benchmarks/discovery/paper/check_model.py)

The study stopped after the discovery screen. Both density hits were singleton slices. [Discovery study and reproduction](python/benchmarks/discovery/) · [Preregistered comparison](python/benchmarks/discovery/PLAN.md) · [Research queue](../../RESEARCH_QUEUE.md)

[Technical note and timing chart](Bracket-Count.pdf) · [Lean proof of the density certificate](BracketCount.lean) · [CC0 reuse terms](../../README.md#reuse)
