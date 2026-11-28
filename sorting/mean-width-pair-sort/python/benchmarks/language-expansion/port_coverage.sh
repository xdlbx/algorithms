#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
leaf=$(CDPATH= cd -- "$here/../../.." && pwd)
work=${WORK_DIR:-$(mktemp -d)}
mkdir -p "$work"
work=$(CDPATH= cd -- "$work" && pwd)
swift build --package-path "$leaf/swift" --scratch-path "$work/swiftcov" --enable-code-coverage --product MeanWidthPairSortChecks
LLVM_PROFILE_FILE="$work/coverage.profraw" "$work/swiftcov/debug/MeanWidthPairSortChecks"
# Xcode command-line tools on macOS; Linux LLVM installations supply the same binaries by name.
if command -v xcrun >/dev/null 2>&1; then
  profdata=$(xcrun -f llvm-profdata)
  cov=$(xcrun -f llvm-cov)
else
  profdata=$(command -v llvm-profdata)
  cov=$(command -v llvm-cov)
fi
"$profdata" merge -sparse "$work/coverage.profraw" -o "$work/coverage.profdata"
"$cov" export -summary-only -instr-profile "$work/coverage.profdata" "$work/swiftcov/debug/MeanWidthPairSortChecks" \
    "$leaf/swift/Sources/MeanWidthPairSort/MeanWidthPairSort.swift" >"$work/swift.json"
(cd "$leaf/javascript" && node --test --experimental-test-coverage --test-coverage-include='*.mjs' \
  --test-coverage-exclude='test/**' --test-reporter=lcov test/sort.test.mjs >"$work/javascript.lcov")
python3 "$here/port_coverage.py" "$work/swift.json" "$work/javascript.lcov" "$work/port-coverage.csv"
echo "Wrote $work/port-coverage.csv"
