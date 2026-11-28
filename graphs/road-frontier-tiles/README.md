# Road Frontier Tiles

Road Frontier Tiles groups the active vertices of each breadth-first search level by 256 consecutive vertex IDs and visits only the touched tiles. Its public research contract returns a complete vector of hop distances from one source in an already prepared graph.

**The discovery screen closed after a loss at all eight Pennsylvania roots in both workers.** The candidate took 35.9% and 37.5% longer than the fastest one-thread control by paired median. Ordinary FIFO and unsorted two-vector frontiers won every worker–root comparison. Actual GAPBS and SuiteSparse/LAGraph implementations were included, with their complete outputs checked. The California confirmation graph remained unopened. This research pilot has no qualified release. [Results, data and reproduction](cpp/discovery/) · [Preregistration](cpp/discovery/PLAN.md) · [Research queue](https://github.com/xdlbx/algorithms/blob/main/RESEARCH_QUEUE.md)

## Correctness and research note

The two-page paper reports the complete discovery comparison and its stopping decision. Lean checks that gathering each level by touched tile preserves every reachable vertex’s minimum hop distance and gives every unreachable vertex the label −1. The proof covers four 64-bit masks per tile, marking a newly seen vertex once, and exhaustion within the number of vertex slots. It includes a one-edge example where dropping a touched tile loses a reachable vertex. [Paper](Road-Frontier-Tiles.pdf) · [Lean source](RoadFrontierTiles.lean) · [Verification receipt](cpp/discovery/lean-audit.txt) · [Figure and paper generator](cpp/discovery/paper.py)

The theorem models graph adjacency and bit-mask enumeration mathematically. The mutable C++ storage, CSR parsing, machine loop for scanning set bits and compiled executable were checked separately by comparing complete output vectors.
