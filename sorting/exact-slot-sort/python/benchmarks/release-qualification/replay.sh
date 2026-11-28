#!/bin/sh
# Usage: replay.sh RESEARCH-CHECKOUT NEW-OUTPUT-DIRECTORY
set -eu
if [ "$#" -ne 2 ]; then echo "Usage: $0 RESEARCH-CHECKOUT NEW-OUTPUT-DIRECTORY" >&2; exit 2; fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$1" && pwd)
mkdir -p "$2"
out=$(CDPATH='' cd -- "$2" && pwd)
if [ "$out" = "$here" ]; then echo "Use a separate directory for the new measurements" >&2; exit 2; fi
py=${PYTHON:-python3}; ruby=${RUBY:-ruby}; javac=${JAVAC:-javac}; java=${JAVA:-java}; cargo=${CARGO:-cargo}; cxx=${CXX:-clang++}
base="$repo/sorting/exact-slot-sort"; mw="$repo/sorting/mean-width-pair-sort"
fixtures="$out/fixtures"; build="$out/build"
lock="$base/python/benchmarks/with_timing_lock.py"
mkdir -p "$out/raw" "$out/native-raw" "$build/classes" "$build/highway"
"$py" "$here/generate.py" "$repo" "$fixtures"
cmp "$here/fixture-manifest.csv" "$fixtures/manifest.csv"
"$py" - "$fixtures" "$out/native-fixtures" "$here/native-manifest.csv" <<'PY'
import csv,sys,os
from pathlib import Path
src,dest,manifest=map(Path,sys.argv[1:])
dest.mkdir(parents=True,exist_ok=True)
(dest/'manifest.csv').write_bytes(manifest.read_bytes())
with manifest.open() as f:
    for row in csv.DictReader(f):
        link=dest/row['path']
        if not link.exists():os.link(src/row['path'],link)
PY
jar=${FASTUTIL_JAR:-"$build/fastutil-8.5.16.jar"}
if [ ! -f "$jar" ]; then
  curl --fail --location 'https://repo.maven.apache.org/maven2/it/unimi/dsi/fastutil/8.5.16/fastutil-8.5.16.jar' -o "$jar"
fi
"$py" - "$jar" <<'PY'
from pathlib import Path
import hashlib,sys
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='317a1c26252da2c6f5cb32454e2995f6b93940f09c6642969a330c6b9ff67342'
PY
tar xzf "$base/cpp/benchmarks/vq/highway-1.4.0.tar.gz" -C "$build/highway"
CXX="$cxx" sh "$base/cpp/benchmarks/vq/build.sh" "$build/highway/highway-1.4.0" "$build/vq"
case "$(uname -m)" in arm64|aarch64) tune=-mcpu=native;; *) tune=-march=native;; esac
"$cxx" -std=c++20 -O3 -DNDEBUG "$tune" -D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS "$base/cpp/benchmarks/benchmark.cpp" "$build/vq/libexternal_vq.a" -o "$build/sorting"
"$javac" -cp "$jar" -d "$build/classes" "$repo"/sorting/*/java/*.java "$base"/java/benchmarks/*.java
RUSTFLAGS='-C target-cpu=native' CARGO_TARGET_DIR="$build/target" "$cargo" build --locked --release --manifest-path "$base/rust/benchmarks/Cargo.toml"
"$py" "$mw/python/benchmarks/missing-cells/run.py" --fixtures "$fixtures" --output "$out/raw" --cpp "$build/sorting" \
    --rust "$build/target/release/sort-study" --java "$java" --classpath "$build/classes:$jar" --python "$py" --ruby "$ruby"
"$cxx" -std=c++20 -O3 -DNDEBUG "$tune" -fPIC -shared "$mw/cpp/native/mean_width_pair_sort.cpp" -o "$build/public-native.so"
"$cxx" -std=c++20 -O3 -DNDEBUG "$tune" -fPIC -shared "$mw/python/benchmarks/native-binding/bridge.cpp" "$here/std-abi.cpp" -o "$build/std-loader.so"
"$py" "$lock" "$py" "$here/native-python.py" "$repo" "$build/public-native.so" "$build/std-loader.so" "$out/native-fixtures/manifest.csv" "$out/native-raw/python.csv"
"$py" "$lock" "$ruby" "$here/native-ruby.rb" "$repo" "$build/public-native.so" "$build/std-loader.so" "$out/native-fixtures/manifest.csv" "$out/native-raw/ruby.csv"
"$py" "$here/audit.py" "$repo" --fresh-root "$out" --out "$out/analysis"
