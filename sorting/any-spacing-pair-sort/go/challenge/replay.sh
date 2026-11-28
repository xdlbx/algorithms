#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:-$(mktemp -d)}
mkdir -p "$out"
out=$(CDPATH= cd -- "$out" && pwd)
cd "$here"
go mod download
go mod verify
go test ./...
go build -o "$out/challenge" .
python3 fixtures.py "$out/fixtures"
cmp fixtures.csv "$out/fixtures/fixtures.csv"
python3 ../../../exact-slot-sort/python/benchmarks/with_timing_lock.py "$out/challenge" "$out/fixtures/fixtures.csv" "$out/fixtures" >"$out/timings.csv"
python3 summary.py --raw "$out/timings.csv" --output "$out"
echo "Wrote replay results in $out"
