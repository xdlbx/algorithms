#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
build="$here/build"
source="$build/source"

py="${PYTHON:-python3}"
export CARGO_TARGET_DIR="$build/target" RUSTFLAGS='-C target-cpu=native'
jar="${FASTUTIL_JAR:?Supply the fastutil 8.5.16 JAR}"
"$py" -c 'import hashlib,sys;assert hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest()=="317a1c26252da2c6f5cb32454e2995f6b93940f09c6642969a330c6b9ff67342"' "$jar"
exact="$source/sorting/exact-slot-sort"
mw="$source/sorting/mean-width-pair-sort"
"$py" "$here/patch.py" "$source"
mkdir -p "$build/classes" "$build/lib" "$here/raw"
case "$(uname -m)" in arm64|aarch64) tune=-mcpu=native;; *) tune=-march=native;; esac
flags=(-std=c++20 -O3 -DNDEBUG "$tune")
vq="${VQSORT_LIB:-}"
if [[ ! -f "$vq" ]]; then
 mkdir -p "$build/highway"
 tar xzf "$exact/cpp/benchmarks/vq/highway-1.4.0.tar.gz" -C "$build/highway"
 sh "$exact/cpp/benchmarks/vq/build.sh" "$build/highway/highway-1.4.0" "$build/vq"
 vq="$build/vq/libexternal_vq.a"
fi
clang++ "${flags[@]}" -D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS "$exact/cpp/benchmarks/benchmark.cpp" "$vq" -o "$build/cpp"
javac -cp "$jar" -d "$build/classes" "$source"/sorting/*/java/*.java "$exact"/java/benchmarks/*.java
java -cp "$build/classes:$jar" StrongTest
cargo build --release --locked --manifest-path "$exact/rust/benchmarks/Cargo.toml"
clang++ "${flags[@]}" -fPIC -shared "$mw/cpp/native/mean_width_pair_sort.cpp" -o "$build/lib/public-native.so"
clang++ "${flags[@]}" -fPIC -shared "$mw/python/benchmarks/native-binding/bridge.cpp" "$exact/python/benchmarks/release-qualification/std-abi.cpp" -o "$build/lib/same-loader-std-sort.so"
for item in bitmap-64n:strengthened::bitmap histogram-16n:strengthened::counting verified-progression:strengthened::progression gcd-bitmap:strengthened::gcd_bitmap exact-slot:grid_sort one-spill:grid_one_spill twin-bucket:twin_bucket_sort any-spacing:any_spacing_pair_sort; do
  name=${item%%:*}; fn=${item#*:}
  clang++ "${flags[@]}" -fPIC -shared "-DSTRONG_METHOD=$fn" "$mw/cpp/native/control.cpp" -o "$build/lib/same-loader-$name.so"
done
