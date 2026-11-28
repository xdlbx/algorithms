#!/bin/sh
# Usage: sh build_native.sh /path/to/highway-1.4.0 /path/to/pbbsbench /output-directory
# PBBS SHA 3932578095bb73a2b5dbf8102ed5ebe3f5041b19, including the pinned parlaylib submodule.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
highway=${1:?Highway 1.4.0 source tree required}
pbbs=${2:?PBBS source tree with parlaylib required}
out=${3:?build output directory required}
cxx=${CXX:-c++}
mkdir -p "$out"
case "$(uname -m)" in arm64|aarch64) tune=-mcpu=native;; *) tune=-march=native;; esac
case "$(uname -s)" in
    Darwin) extension=dylib; identity=-Wl,-install_name,@rpath/libcsharp_sort_controls.dylib;;
    *) extension=so; identity=-Wl,-soname,libcsharp_sort_controls.so;;
esac
# Highway's seven unchanged implementation files are built with PIC for a DSO.
set --
for unit in hwy/abort hwy/aligned_allocator hwy/per_target hwy/targets hwy/timer hwy/contrib/sort/vqsort hwy/contrib/sort/vqsort_u64a; do
    obj="$out/${unit##*/}.o"
    "$cxx" -std=c++20 -O3 -DNDEBUG -fPIC "$tune" -I"$highway" -c "$highway/$unit.cc" -o "$obj"
    set -- "$@" "$obj"
done
"$cxx" -std=c++20 -O3 -DNDEBUG -DPARLAY_SEQUENTIAL -fPIC "$tune" -pthread \
    -I"$highway" -I"$pbbs" -I"$pbbs/parlaylib/include" -shared "$identity" \
    "$here/native.cpp" "$@" -o "$out/libcsharp_sort_controls.$extension"
"$cxx" --version | head -1
printf '%s\n' "$out/libcsharp_sort_controls.$extension"
