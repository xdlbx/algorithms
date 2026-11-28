#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
leaf=$(CDPATH= cd -- "$here/../../.." && pwd)
shared="$leaf/../exact-slot-sort/python/benchmarks"
work=${WORK_DIR:-$(mktemp -d)}
mkdir -p "$work"
mode=${1:-small}
swiftc -O -whole-module-optimization "$leaf/swift/Sources/MeanWidthPairSort/MeanWidthPairSort.swift" \
  "$here/swift/Controls.swift" "$here/swift/SiblingControls.swift" "$here/swift/main.swift" -o "$work/swift-bench"
"$work/swift-bench"
node "$here/javascript/bench.mjs"
case "$mode" in
  small) ;;
  screen)
    python3 "$shared/fixtures/generate.py"
    python3 "$here/plan.py" "$shared/fixtures/generated/manifest.csv" >"$work/schedule.csv"
    cmp "$work/schedule.csv" "$here/schedule.csv"
    python3 "$here/lane-plan.py" >"$work/lane-schedule.csv"
    cmp "$work/lane-schedule.csv" "$here/lane-schedule.csv"
    python3 "$shared/with_timing_lock.py" "$work/swift-bench" "$work/schedule.csv" "$shared/fixtures/generated" >"$work/swift-timings.csv"
    python3 "$shared/with_timing_lock.py" node "$here/javascript/bench.mjs" "$work/schedule.csv" "$shared/fixtures/generated" >"$work/javascript-timings.csv"
    python3 "$shared/with_timing_lock.py" node "$here/javascript/bench.mjs" "$work/lane-schedule.csv" "$shared/fixtures/generated" >"$work/javascript-lane-timings.csv"
    ;;
  heldout)
    : "${UCI_ARCHIVE:?pass the original UCI household ZIP in UCI_ARCHIVE}"
    python3 "$here/heldout.py" "$UCI_ARCHIVE" "$work/heldout"
    for language in swift javascript; do
      cmp "$work/heldout/$language-schedule.csv" "$here/schedules/$language-schedule.csv"
    done
    python3 "$shared/with_timing_lock.py" "$work/swift-bench" "$work/heldout/swift-schedule.csv" "$work/heldout" >"$work/heldout-swift.csv"
    python3 "$shared/with_timing_lock.py" node "$here/javascript/bench.mjs" "$work/heldout/javascript-schedule.csv" "$work/heldout" >"$work/heldout-javascript.csv"
    ;;
  million)
    python3 "$here/million.py" "$work/million"
    cmp "$work/million/manifest.csv" "$here/million-fixture-manifest.csv"
    swiftc -O "$leaf/swift/Sources/MeanWidthPairSort/MeanWidthPairSort.swift" "$here/swift/Functional.swift" -o "$work/swift-functional"
    "$work/swift-functional" "$work/million" >"$work/swift-million-checks.csv"
    node "$here/javascript/functional.mjs" "$work/million" >"$work/javascript-million-checks.csv"
    cmp "$work/swift-million-checks.csv" "$here/swift-million-checks.csv"
    cmp "$work/javascript-million-checks.csv" "$here/javascript-million-checks.csv"
    ;;
  *) echo 'Usage: replay.sh small|screen|heldout|million' >&2; exit 2 ;;
esac
echo "Outputs: $work"
