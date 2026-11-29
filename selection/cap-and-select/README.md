# Cap and Select

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean verification](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json)

## What problem does this solve?

An analyst can summarize traffic by returning four exact view counts from an hour of Wikipedia page data. For `[1, 1, 2, 4, 20]`, the median is **2** and the 90th percentile is **4** under the rank rule `floor(p × (n − 1))`. The workload contains observed pages.

## Performance comparisons

**Confirmed on Apple M1 Pro.** The striped C++ kernel called from Python used **16.2–16.3% less median time** than the fastest eligible control across paired rounds on eight held-out July hours. It won all eight in both workers. The Zstandard blocked histogram adapter was most often fastest among the controls. [July timings](python/benchmarks/results/july-confirmation/summary.csv) · [Upstream histogram](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c) · [Wikimedia workload](https://dumps.wikimedia.org/other/pageviews/readme.html)

The installed Python **0.1.0** package retained **16.4% lower median time** in both workers on the same July inputs. It passed clean-install correctness tests on Linux, Windows and macOS, each on x64 and Arm64. [Download Python v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0) · [Native job receipts](python/benchmarks/results/final-wheel/native-platforms.json) · [Installed-call timings](python/benchmarks/results/final-wheel/summary.csv)

![Paired elapsed time of the striped method relative to the fastest measured control](python/benchmarks/comparison.svg)

Adding Zstandard’s actual histogram reduced the original January lead from about 74% to **16.8–16.9%**. The comparison charges byte packing, exact spill correction and tail selection. Every requested rank in both arms fell within the cap of 255, so the tail path was exercised in correctness tests. July’s per-hour median savings ranged from **13.6% to 17.6%** across workers. The workers share the same hours and this range describes the measured workloads. [Original discovery](python/benchmarks/results/summary.csv) · [January challenge](python/benchmarks/results/january-challenge/summary.csv)

## Verification and tests

Lean verifies the lane reduction, exact histogram and tail ranks, and Zstandard’s saturated-bin correction. Executable tests covered 952 fixtures across nine implementations and another 40 adapter comparisons at vector and block boundaries. Both timing arms checked every answer against full sort. [Lean proof](CapAndSelect.lean) · [Tests and evidence](python/benchmarks/)

## Source and package usage

Install from the published ZIP or build directly from the same Git revision with CPython 3.12 and a C++17 compiler.

```sh
python -m pip install 'cap-and-select @ git+https://github.com/xdlbx/algorithms.git@e630e3813ffdcd47a3f98bbe3497c6df45dd8e0a#subdirectory=selection/cap-and-select/python'
```

[Python source guide](python/) · [Paper](Cap-and-Select.pdf) · [Preregistered comparison](python/benchmarks/CHALLENGE.md) · [Run closeout](../../prioritization/research-queue/audits/2026-11-29-cap-and-select-release.md) · [CC0 reuse](../../README.md#reuse)
