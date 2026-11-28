#!/bin/sh
# Build only the official LAGraph control in a private staging directory.
set -eu
if [ "$#" -ne 1 ]; then echo 'Usage: build-lagraph.sh SCRATCH_DIRECTORY' >&2; exit 2; fi
mkdir -p "$1"
work=$(cd "$1" && pwd)
prefix="$work/prefix"
mkdir -p "$prefix/lib" "$prefix/include" "$work/downloads" "$work/source"
cmake_bin=${CMAKE:-cmake}
fetch() {
  python3 - "$1" "$2" "$3" <<'PY'
from pathlib import Path
import hashlib, shutil, sys, urllib.request
url, name, digest = sys.argv[1:]
path = Path(name)
if not path.exists():
    with urllib.request.urlopen(url) as stream, path.open("wb") as out:
        shutil.copyfileobj(stream, out)
if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
    raise SystemExit(f"unexpected SHA-256: {path}")
PY
}
lag=7543de1f310371c540c23ff5da82705aa4e94ea0
ss=77013904177e18e191dc7b41c23de9c6bc36a2e9
fetch "https://codeload.github.com/GraphBLAS/LAGraph/tar.gz/$lag" "$work/downloads/LAGraph.tar.gz" 7606ca662929205ba03abfc8456f9076f0509faf4768085b3d4a9bef3f210093
tar -xzf "$work/downloads/LAGraph.tar.gz" --strip-components=1 -C "$work/source"
case "$(uname -s)/$(uname -m)" in
  Darwin/arm64)
    fetch 'https://files.pythonhosted.org/packages/34/b6/4a7ace267755bb47a32515d0b2cd2af488057da55e35e05c7f57e326fe9c/suitesparse_graphblas-10.5.2.0-cp312-cp312-macosx_15_0_arm64.whl' "$work/downloads/backend.whl" ce7aed4178002dfcacc90a4f78b017ec4fed7671695e0f4cb9bdf7fba45877b8
    fetch "https://raw.githubusercontent.com/DrTimothyAldenDavis/GraphBLAS/$ss/Include/GraphBLAS.h" "$prefix/include/GraphBLAS.h" 8a446cdf91c74eddaa246c886f17927e157a04f33eafa16008270aba9498a214
    for file in libgraphblas.10.5.2.dylib libomp.dylib; do
      dest="$prefix/lib/$file"
      unzip -p "$work/downloads/backend.whl" "suitesparse_graphblas/.dylibs/$file" > "$dest.tmp"
      mv "$dest.tmp" "$dest"
      install_name_tool -id "@rpath/$file" "$dest"
      codesign --force --sign - "$dest"
    done
    ln -sf libgraphblas.10.5.2.dylib "$prefix/lib/libgraphblas.dylib"
    omp_include=${OMP_INCLUDE:-/opt/homebrew/opt/libomp/include}
    test -f "$omp_include/omp.h" || { echo 'Set OMP_INCLUDE to your libomp headers directory.' >&2; exit 2; }
    GRAPHBLAS_ROOT="$prefix" "$cmake_bin" -S "$work/source" -B "$work/build" -DCMAKE_BUILD_TYPE=Release \
      -DBUILD_STATIC_LIBS=ON -DBUILD_SHARED_LIBS=OFF -DCMAKE_PREFIX_PATH="$prefix" \
      -DOpenMP_C_FLAGS="-Xpreprocessor -fopenmp -I$omp_include" -DOpenMP_C_LIB_NAMES=omp \
      -DOpenMP_omp_LIBRARY="$prefix/lib/libomp.dylib"
    ;;
  *)
    # An independently built host backend must be the same SuiteSparse version.
    : "${GRAPHBLAS_ROOT:?Set GRAPHBLAS_ROOT to an installed SuiteSparse GraphBLAS 10.5.2 prefix.}"
    export GRAPHBLAS_ROOT
    "$cmake_bin" -S "$work/source" -B "$work/build" -DCMAKE_BUILD_TYPE=Release \
      -DBUILD_STATIC_LIBS=ON -DBUILD_SHARED_LIBS=OFF -DCMAKE_PREFIX_PATH="$GRAPHBLAS_ROOT" \
      -DLAGRAPH_USE_OPENMP=ON -DSUITESPARSE_USE_STRICT=ON
    ;;
esac
"$cmake_bin" --build "$work/build" --target LAGraph_static --parallel "${JOBS:-2}"
cp "$work/source/include/LAGraph.h" "$prefix/include/"
cp "$work/build/src/liblagraph.a" "$prefix/lib/"
printf 'LAGraph control is installed in %s\n' "$prefix"
