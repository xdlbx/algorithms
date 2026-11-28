# Road Frontier Tiles

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Lean proof](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![No qualifying speed advantage](../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](cpp/discovery/)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. Tiling was slower on all eight Pennsylvania source vertices in both workers.** The ordinary level frontier won 13 of 16 paired source comparisons. A FIFO queue won the other three. The tiled code took 35.9–37.5% more time at the paired medians. [Tested C++ traversals](cpp/discovery/traversal.hpp) · [Per-source measurements](cpp/discovery/results/pairs.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A network analyst checking connectivity may want the fewest road segments needed to reach every junction from a chosen origin. Each junction is a vertex, and each connecting segment counts as one hop. The output is a vector indexed by vertex ID. The source gets 0, each reachable vertex gets its minimum hop count, and unreachable vertices get −1. Travel-time routing needs edge weights such as seconds per segment.

For an undirected graph with edges `0–1`, `1–2` and `0–3`, plus isolated vertex 4, starting at vertex 0 returns `[0, 1, 2, 1, -1]`. Vertex 2 is two hops away via vertex 1. The Pennsylvania benchmark uses the same interpretation for an archived network whose vertices are intersections and road endpoints. [Stanford SNAP road network](https://snap.stanford.edu/data/roadNet-PA.html) · [Complete-vector benchmark](cpp/discovery/)

The implementation groups a breadth-first search level into 256-vertex tiles and visits each touched tile. The study compared the complete C++ query with FIFO, ordinary and sorted level frontiers, GAPBS and SuiteSparse/LAGraph on Stanford SNAP's Pennsylvania road network. California was reserved for confirmation and stayed unopened. [Discovery experiment](cpp/discovery/) · [Frozen protocol](cpp/discovery/PLAN.md)

The Lean model proves that visiting a level in tile order preserves shortest-hop distances and the labels of unreachable vertices. On a closed domain of N vertices, N rounds suffice. Omitting a touched tile on a one-edge graph loses its reachable neighbor. [Paper and comparison chart](Road-Frontier-Tiles.pdf) · [Lean proof](RoadFrontierTiles.lean) · [C++ implementation guide](cpp/README.md)

The whole-vector theorem covers every valid vertex slot, including isolated sources and unreachable vertices. The mutable C++ storage, CSR parser and compiled bit scan are checked separately by full-output comparison. [Formal verification receipt](cpp/discovery/lean-audit.txt) · [Rebuild the figure and paper](cpp/discovery/paper.py)
