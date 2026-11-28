#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
tar -xzf vq/highway-1.4.0.tar.gz -C build
sh vq/build.sh build/highway-1.4.0 build/vq
case "$(uname -m)" in arm64|aarch64) tune=-mcpu=native;; *) tune=-march=native;; esac
"${CXX:-clang++}" -std=c++20 -O3 -DNDEBUG "$tune" -D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS benchmark.cpp build/vq/libexternal_vq.a -o build/bench
build/bench --test
python3 ../../python/benchmarks/with_timing_lock.py build/bench ../../python/benchmarks/fixtures/generated > build/timings.csv
mv build/timings.csv timings.csv
