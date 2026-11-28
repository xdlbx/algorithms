# LAGraph breadth-first search control

The adapter calls upstream `LAGr_BreadthFirstSearch(&levels, nullptr, graph, root, msg)`. It requests levels only. For the undirected graph, the cached outdegree and symmetric adjacency make direction optimization available to LAGraph. Each query exports the GraphBLAS result as a bitmap, returns a dense signed 32-bit vector and writes −1 for absent distances. Construction runs once per prepared graph. [Pinned LAGraph BFS](https://github.com/GraphBLAS/LAGraph/blob/7543de1f310371c540c23ff5da82705aa4e94ea0/src/algorithm/LAGr_BreadthFirstSearch.c) · [SuiteSparse GraphBLAS 10.5.2](https://github.com/DrTimothyAldenDavis/GraphBLAS/tree/77013904177e18e191dc7b41c23de9c6bc36a2e9)

## Build and link

From this study directory, supply a new scratch directory. The helper verifies the SHA-256 of each download. On Apple Silicon with macOS 15 or newer it extracts the two native dylibs from the official PyPI wheel. Python is a download helper. The C++ control links the native GraphBLAS and OpenMP libraries directly. The helper restores relocatable install names and ad-hoc signs the two private dylibs. Keep both together. [SuiteSparse-GraphBLAS wheel](https://pypi.org/project/suitesparse-graphblas/10.5.2.0/#files)

```sh
scratch=$(mktemp -d)
OMP_INCLUDE=/opt/homebrew/opt/libomp/include ./build-lagraph.sh "$scratch"
P="$scratch/prefix"
clang++ -std=c++20 -O3 -DNDEBUG -Xpreprocessor -fopenmp \
  -I/opt/homebrew/opt/libomp/include -I"$P/include" -c lagraph_adapter.cpp -o "$scratch/lagraph_adapter.o"
# Link your C++ driver with the control object and the same OpenMP runtime as GraphBLAS.
clang++ -std=c++20 driver.cpp "$scratch/lagraph_adapter.o" "$P/lib/liblagraph.a" \
  -L"$P/lib" -lgraphblas -lomp -Wl,-rpath,"$P/lib" -o "$scratch/driver"
```

Requirements include CMake 3.23+, a C11 and C++20 compiler, Python 3, tar, unzip and OpenMP headers. Set `CMAKE` or `OMP_INCLUDE` to use alternate locations. Other POSIX platforms can supply `GRAPHBLAS_ROOT` pointing to the same SuiteSparse version built for their own host and use their matching OpenMP flags. Only the Apple Silicon recipe was exercised in this study.

## Threads, memory and correctness

`default_threads()` captures the native OpenMP maximum before the first override. `set_threads(n)` sets LAGraph's outer team to one and its inner GraphBLAS setting to n, then checks its readback. The measured host reported ten default threads. The driver also requests one for the single-thread comparison. These settings are process-wide.

`graph_bytes()` adds the LAGraph graph structure to the GraphBLAS-reported allocated sizes of the adjacency and cached outdegree. `last_workspace_bytes()` adds the reported exported bitmap and value-buffer sizes to the returned dense vector's capacity. It measures live extraction/output storage. It excludes upstream BFS temporaries, allocator bookkeeping, OpenMP teams, JIT caches and the original driver CSR. Read these as component measurements, not process peak memory.

Independent preflight compared 570 full vectors against a FIFO search, covering every simple undirected graph on one through four vertices, all source vertices, and both thread settings. A second six-vertex check included a triangle, a separate pair and an isolated vertex. The measured build used Apple Silicon macOS. Additional platforms were untested in this pilot.
