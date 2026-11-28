#!/bin/sh
# Usage: ./replay.sh /path/to/uci.zip /path/to/replay-directory
set -eu
if [ "$#" != 2 ]; then
    echo "Usage: $0 UCI-ZIP REPLAY-DIRECTORY" >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
py_bin=${PYTHON:-python3}
mkdir -p "$2"
replay=$(CDPATH='' cd -- "$2" && pwd)
"$py_bin" "$here/generate.py" --uci "$1" --output "$replay/fixtures"
"$py_bin" "$here/schedule.py" "$replay/fixtures"
cmp "$here/fixture-manifest.csv" "$replay/fixtures/manifest.csv"
cmp "$here/schedule.csv" "$replay/fixtures/schedule.csv"
"$here/run_panel.sh" "$replay/fixtures" "$replay"
