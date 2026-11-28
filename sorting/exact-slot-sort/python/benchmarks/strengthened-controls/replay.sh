#!/bin/bash
# Use: PYTHON=... RUBY=... FASTUTIL_JAR=... bash replay.sh REPOSITORY NEW-OUTPUT-DIRECTORY
set -euo pipefail
if [[ $# != 2 ]]; then echo 'usage: replay.sh REPOSITORY NEW-OUTPUT-DIRECTORY' >&2; exit 2; fi
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$1" && pwd)
if [[ -e "$2" ]]; then echo 'Choose a new output directory for the replay.' >&2; exit 2; fi
mkdir -p "$2/build/source"; out=$(cd "$2" && pwd)
export PORTABLE=1
py=${PYTHON:-python3}
commit=63bc7a93e7c3dac07ce7f686d8ca03a3a8b33bc2
git -C "$repo" archive "$commit" sorting | tar xf - -C "$out/build/source"
cp "$here"/{patch.py,fixtures.py,audit.py,geometry.py,native.rb,native.py,build.sh,run.sh,strong.hpp,Strong.java,StrongTest.java,strengthened.rs,strong-test.cpp,historical-qualifying-cells.csv} "$out/"
src="$out/build/source"; qm="$src/sorting/exact-slot-sort/python/benchmarks"; dest="$out/build/fixtures"
"$py" "$qm/fixtures/generate.py"
"$py" "$qm/release-qualification/generate.py" "$src" "$out/build/old9"
cmp "$qm/release-qualification/fixture-manifest.csv" "$out/build/old9/manifest.csv"
"$py" "$out/fixtures.py" "$src" "$qm/fixtures/generated" "$out/build/old9" "$dest"
cmp "$here/fixture-records.csv" "$dest/records.csv"
cp "$dest/records.csv" "$out/fixture-records.csv"
bash "$out/build.sh"
clang++ -std=c++20 -O1 -fsanitize=undefined -fno-sanitize-recover=all "$out/strong-test.cpp" -o "$out/build/strong-test"
"$out/build/strong-test"
rustc --edition 2021 --test "$out/strengthened.rs" -o "$out/build/rust-tests"
"$out/build/rust-tests"
bash "$out/run.sh" java cpp rust python ruby
"$py" "$out/geometry.py"
"$py" "$out/audit.py"
