# Linux x86-64 portability challenge

The same recorded yellow-taxi timestamps support a sensitivity check for reporting-bin boundaries. Changing CPUs in this study tests the time required to compute the identical profile. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

This independent hardware replay measured the original C++ 300-second and Rust 60-second Rank Raster package entry points, on the same 16 NYC taxi days as the Apple M1 Pro study. Each language ran against conventional counting methods with the same input and output contract, including explicitly unrolled and x86 SSE2 histogram controls. The two Ubuntu 24.04 GitHub-hosted VMs ran three randomized timing rounds, checking every complete result on unsigned 64-bit keys.

| Language and bin width | VM | April median time fraction | April wins | November median time fraction | November wins |
|---|---|---:|---:|---:|---:|
| CPP 300 s | A | 0.984 | 6/8 | 0.984 | 5/8 |
| CPP 300 s | B | 1.204 | 0/8 | 1.215 | 0/8 |
| RUST 60 s | A | 0.858 | 6/8 | 0.891 | 6/8 |
| RUST 60 s | B | 0.892 | 6/8 | 0.924 | 6/8 |

A time fraction below one favors Rank Raster. It is the exact within-date median candidate time divided by the fastest independent control’s within-date median time, then summarized across the eight dates in each arm. The prespecified criterion requires 8/8 wins and median fraction ≤0.90 in each of four worker/arm results.

- CPP passed 0/4 arms and won 11/32 worker-date comparisons. Fastest independent controls were explicit8-u16-sse2 (16/32), explicit4-u32 (14/32), explicit8-u32 (1/32), stream8-u32 (1/32).
- RUST passed 0/4 arms and won 24/32 worker-date comparisons. Fastest independent controls were explicit8-u16-sse2 (27/32), freq16-special8 (3/32), freq-lanes4 (1/32), freq16x8 (1/32).

The date-level file gives all individual ratios and within-date round ranges. The summary includes each group’s extrema and second/seventh order statistics across eight dates. These are descriptive order statistics. The 16 fixed days were reused from the original study and VM timings can share host-level variation. The two VMs are distinct worker allocations with observed CPU models recorded below. This challenge does not confer a new release or a cross-platform guarantee.

- VM A reported AMD EPYC 7763 64-Core Processor, Ubuntu clang version 18.1.3 (1ubuntu1), rustc 1.100.0 (0ef1bc386 2026-11-09), image 20261122.23.1.
- VM B reported Intel(R) Xeon(R) 6975P-C, Ubuntu clang version 18.1.3 (1ubuntu1), rustc 1.100.0 (0ef1bc386 2026-11-09), image 20261122.23.1.

The original package and public data were taken from commit `925ccb8f199d22ecb0335e0fa539a480a8a5ef75`. The plan, executable comparison and source hashes were frozen in commit `246feb13e0372dd2591389dd4c50206cd2d0982c`. The two worker returns and independent collector analysis were archived at commit `3e007036caf27d8876a9ad0baa8ec762314cfb72`. [GitHub Actions run](https://github.com/xdlbx/algorithms/actions/runs/46102963551) · [Sealed source and comparison plan](https://github.com/xdlbx/algorithms/tree/246feb13e0372dd2591389dd4c50206cd2d0982c/research-x86) · [Raw workflow receipt](https://github.com/xdlbx/algorithms/tree/3e007036caf27d8876a9ad0baa8ec762314cfb72/x86-results/46102963551-1)

The files in `A/` and `B/` contain compressed raw timings and schedules, machine/compiler metadata, and worker logs. `pairs.csv` and `summary.csv` are the collector’s original output. To rerun the analysis, check out the archived evidence commit and run the command below from the root. To repeat measurements, use the workflow or run the two study commands on separate dedicated Linux x86-64 machines with Clang, Rust and Python installed.

```sh
python3 -B research-x86/summarize.py x86-results/46102963551-1
```
