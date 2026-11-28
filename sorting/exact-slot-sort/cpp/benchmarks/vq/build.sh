#!/bin/sh
set -eu
# Usage: sh build.sh source_tree output_directory
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
src=${1:?Highway 1.4.0 source tree required}
out=${2:?Output directory required}
case "$(uname -m)" in arm64|aarch64) tune=-mcpu=native;; *) tune=-march=native;; esac
mkdir -p "$out"
for part in hwy/abort hwy/aligned_allocator hwy/per_target hwy/targets hwy/timer hwy/contrib/sort/vqsort hwy/contrib/sort/vqsort_u64a; do
  "${CXX:-clang++}" -O3 -DNDEBUG -std=c++20 "$tune" -I"$src" -c "$src/$part.cc" -o "$out/${part##*/}.o"
done
"${CXX:-clang++}" -O3 -DNDEBUG -std=c++20 "$tune" -I"$src" -c "$here/external_vq.cpp" -o "$out/external_vq.o"
ar rcs "$out/libexternal_vq.a" "$out/external_vq.o" "$out/vqsort_u64a.o" "$out/vqsort.o" "$out/targets.o" "$out/per_target.o" "$out/aligned_allocator.o" "$out/abort.o" "$out/timer.o"
