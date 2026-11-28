#!/bin/sh
set -eu
# Arguments: scratch build dir, pinned GAPBS checkout or tarball tree, prepared LAGraph prefix, OpenMP headers.
if [ "$#" != 4 ]; then echo 'usage: build-worker.sh BUILD GAPBS LAGRAPH_PREFIX OMP_INCLUDE' >&2; exit 2; fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$1"
python3 "$here/gap_source.py" "$2" "$1/gap_distance.inc"
exec "${CXX:-clang++}" -std=c++20 -O3 -DNDEBUG -mcpu=native -Xpreprocessor -fopenmp -I"$4" \
  -I"$here" -I"$1" -I"$2/src" -I"$3/include" "$here/worker.cpp" "$here/lagraph_adapter.cpp" \
  "$3/lib/liblagraph.a" -L"$3/lib" -lgraphblas -lomp "-Wl,-rpath,$3/lib" -o "$1/road-worker"
