# Pennsylvania BFS discovery

The output assigns a minimum road-segment count to every vertex from one source, including zero for the source and −1 for each unreachable vertex. Each road segment costs one hop. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

**Road Frontier Tiles missed the speed criterion on every source.** On eight preregistered roots from the Pennsylvania road network, 256-ID tiling took 35.9% and 37.5% longer than the fastest single-threaded alternative by median paired elapsed time in two fresh processes. The ordinary two-vector frontier won 13 of the 16 worker–root comparisons; FIFO won the other three. No California graph data were downloaded or measured. [Frozen plan](PLAN.md) · [Individual source results](results/pairs.csv)

| Single-thread outcome | Worker A | Worker B |
| --- | ---: | ---: |
| Median time for tiles | 29.06 ms | 29.53 ms |
| Median time for fastest comparator at each source | 21.29 ms | 21.58 ms |
| Median paired candidate/control ratio | 1.359 | 1.375 |
| Sources won | 0/8 | 0/8 |
| Median paired candidate/FIFO ratio | 1.343 | 1.310 |

Each source/method observation is the median of three calls in a randomized order. Ratios divide the times within one worker and source before taking the median across sources. The preregistration required a median ratio ≤0.90 and a strict win at every source in both workers. [Raw worker A](results/worker-A.csv) · [Raw worker B](results/worker-B.csv) · [Decision](results/summary.csv)

## What the methods computed

Every invocation returned a fresh dense int32 vector, indexed by original vertex ID. All 384 complete returned vectors matched an independent FIFO oracle element by element: 336 single-thread calls and 48 separately reported calls at the libraries' default thread settings. That covers 418,913,280 compared entries, including −1 in unreachable and unused slots. These comparisons reuse eight distinct source answers.

The official archive contains 3,083,796 input edge rows. Symmetrization and deduplication yielded 3,083,796 directed CSR entries representing 1,541,898 undirected edges. Original numbering has 1,090,920 slots, with 1,088,092 nonisolated IDs. Each selected source reached 1,087,562 IDs, at maximum distances ranging from 493 to 763 hops. The eight roots are numerical midpoints of equal-count strata of nonisolated IDs; no vertices were renumbered. [Graph normalization and roots](results/graph.json) · [Upstream dataset and citation](https://snap.stanford.edu/data/roadNet-PA.html)

The tiled frontier uses a touched-tile list and four 64-bit masks per 256-ID tile. It enumerates set bits within each touched tile and records each vertex's distance when enqueuing it. The control named **frontier** preserves enqueue order without tiling or sorting. **Sorted frontier** sorts each current level numerically. Even against FIFO alone, the tiled traversal lost on every source. The timings measure the cost and benefit together; no cache-miss or instruction counters were collected. [Native traversal code](traversal.hpp)

## Libraries and thread settings

| Method | One thread A / B (ms) | Default thread limit A / B (ms) |
| --- | ---: | ---: |
| Plain FIFO | 21.63 / 22.32 | Serial implementation |
| Ordinary frontier | 21.29 / 21.58 | Serial implementation |
| Sorted frontier | 38.08 / 38.71 | Serial implementation |
| Tiled frontier | 29.06 / 29.53 | Serial implementation |
| GAPBS public parent BFS plus full conversion | 38.03 / 38.46 | 94.41 / 102.41 |
| GAPBS adapted direct-level BFS | 29.88 / 30.23 | 86.34 / 93.97 |
| SuiteSparse/LAGraph level-only BFS plus dense extraction | 60.26 / 61.00 | 60.40 / 62.33 |

Both parallel-capable libraries reported a natural default limit of 10 threads on this Apple M1 Pro. Each default-thread cell is the median across eight roots, one call per root per worker. The primary used a one-thread setting for all methods. A runtime may use fewer than its configured limit. The worker links one OpenMP runtime shared by GAPBS and GraphBLAS. Graph construction and result checks were outside each timer. Necessary per-query clearing, traversal, allocation, and conversion into the required output representation were inside. The two workers ran serially on battery, with ordinary host caching and scheduling. The data establish results on this host and graph only. [Every method and configuration](results/methods.csv) · [Build and runtime receipt](results/environment.json)

GAPBS `DOBFS` returns parents. We retained the pinned public implementation, then converted the complete parent tree to distances by memoizing parent-chain depths. A second entry adapted only the discovery writes and current BFS level, preserving the upstream direction-switching logic. No extra output copy was required for the direct-level result. LAGraph used its actual level-only API, a prepared symmetric adjacency matrix and cached degrees; it expanded the returned bitmap and levels to a dense array. This is a SNAP workload, outside the official GAP benchmark score. [Upstream GAPBS code](https://github.com/sbeamer/gapbs/blob/941462c7c42e786e4e006a9211b0576ef78d23f7/src/bfs.cc) · [Exact adaptation generator](gap_source.py) · [LAGraph adapter and independent preflight](lagraph.md)

## Construction and storage

Normalizing the compressed public archive once took 510 ms to decode and parse, followed by 1.69 s to symmetrize, deduplicate and construct CSR using NumPy. Each fresh worker read and validated the serialized CSR in 9.88 / 7.37 ms. Building GAPBS from it added 2.48 / 2.31 ms; building the LAGraph representation added 21.93 / 17.08 ms. Those steps support repeated source queries. A caller running one BFS from a compressed text file would also pay preparation costs. [Construction A](results/construction-A.csv) · [Construction B](results/construction-B.csv)

| Prepared representation | Retained counted payload |
| --- | ---: |
| Native CSR offsets and neighbors | 16,698,868 bytes |
| GAPBS pointer index and neighbor array | 21,062,552 bytes |
| GraphBLAS matrix and cached outdegrees, library-reported | 26,517,724 bytes |

Query allocation figures include the returned vector. The two-vector frontier's final retained capacities ranged from 4,396,448 to 4,429,216 bytes across sources, compared with 4,649,068 to 4,653,164 bytes for tiles and 8,727,360 bytes for FIFO. GAPBS's single-thread counted storage bound was 9,065,632 bytes for the traversals, including its queue buffer and bitmap payloads; the parent conversion is also accounted for. LAGraph reported 9,818,280 bytes during dense result extraction, excluding private BFS temporaries. These component counts omit transient reallocation overlap, allocator metadata, thread stacks and background library memory. They are not measured process peaks. [Per-query component counts](results/methods.csv) · [Library accounting boundaries](lagraph.md)

## Reproduce

From this directory, replay the 384 recorded rows, per-root comparisons, sources, thread limits and published tables using the Python standard library.

```sh
python3 analyze.py results --verify
```

The measured native build used Apple clang 17, Apple Silicon macOS 15, a CPython 3.12 environment with NumPy 2.5.5, libomp headers, and CMake. The commands below fetch only the pinned library code and Pennsylvania graph. The build products, raw graph and normalized CSR stay under the scratch directory. Use a common advisory lock when sharing the host with other timing jobs.

```sh
scratch=$(mktemp -d)
python3.12 -m venv "$scratch/venv"
py="$scratch/venv/bin/python"
"$py" -m pip install 'numpy==2.5.5' cmake
export PATH="$scratch/venv/bin:$PATH"
export OMP_INCLUDE=/opt/homebrew/opt/libomp/include
./build-lagraph.sh "$scratch/lagraph"
curl -fLsS https://codeload.github.com/sbeamer/gapbs/tar.gz/941462c7c42e786e4e006a9211b0576ef78d23f7 -o "$scratch/gapbs.tar.gz"
(cd "$scratch" && echo '2a5fc6417768ae488b5b0e36ea5bc00b9c6400fcce8349e7e14acfaeb33dc778  gapbs.tar.gz' | shasum -a 256 -c -)
mkdir "$scratch/gapbs"
tar -xzf "$scratch/gapbs.tar.gz" --strip-components=1 -C "$scratch/gapbs"
"$py" run.py --archive "$scratch/roadNet-PA.txt.gz" --build "$scratch/build" \
  --gapbs "$scratch/gapbs" --lagraph-prefix "$scratch/lagraph/prefix" --omp-include "$OMP_INCLUDE" \
  --lock "$scratch/host-timing.lock" --out "$scratch/results"
"$py" analyze.py "$scratch/results"
"$py" verify_graph.py "$scratch/build/graph.bin" results
```

The last command independently recomputes all eight source ranks and eight distance-vector fingerprints using a standard-library Python traversal. All eight checks reproduced the [recorded independent answers](results/independent-oracle.csv). The native benchmark compared full arrays after each timed call. The combined synthetic preflight covered 70 full vectors including disconnected, isolated, multi-path and multi-tile cases. [Independent graph verifier](verify_graph.py) · [Frozen research plan](https://github.com/xdlbx/algorithms/commit/9fb8faccb9f647139a474d31fc712a1df094dd74) · [Premeasurement source](https://github.com/xdlbx/algorithms/commit/b4db363503624d187b455da53f7da24b2e183ebf)
