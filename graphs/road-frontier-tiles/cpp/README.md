# Road-network breadth-first search in C++

[![CC0 original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![No qualifying speed advantage](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](discovery/)

> [!IMPORTANT]
> **Research only. Tiling the frontier was slower on all eight Pennsylvania sources in both workers.** A plain level frontier or FIFO queue was fastest on every single-threaded query. At the paired median the tiled approach took 35.9–37.5% more time. [Tested C++ queue and frontier](discovery/traversal.hpp) · [Timing for each source vertex](discovery/results/pairs.csv) · [GAP Benchmark Suite](https://github.com/sbeamer/gapbs)

A network analyst gets one minimum hop count per vertex from a chosen junction, with −1 for unreachable vertices. [What problem does this solve?](../README.md#what-problem-does-this-solve)

The caller supplies a prepared adjacency structure and a source junction. Each method returns the complete vector of unweighted distances, with −1 for unreachable vertices. The standalone driver checks outputs against an independent oracle. There is no versioned performance package for this pilot.

## Reproduce the comparison

From the discovery directory run the following to verify the stored raw data and summary without rebuilding the external libraries.

```sh
cd discovery
python3 analyze.py results --verify
```

For a new run, the full study records the pinned C++ toolchain, build scripts, input and source vertices. The C++ implementations and all seven measured adapters are available from the frozen source revision. [Public frozen source](https://github.com/xdlbx/algorithms/tree/b4db363503624d187b455da53f7da24b2e183ebf/graphs/road-frontier-tiles/cpp/discovery) · [Workload, methods and reproduction instructions](discovery/) · [CC0 reuse terms](../../../README.md#reuse)
