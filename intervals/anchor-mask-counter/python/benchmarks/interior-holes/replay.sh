#!/bin/sh
# Usage: ./replay.sh /path/to/replay-directory
set -eu
if [ "$#" != 1 ]; then
    echo "Usage: $0 REPLAY-DIRECTORY" >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
py_bin=${PYTHON:-python3}
mkdir -p "$1"
replay=$(CDPATH='' cd -- "$1" && pwd)
"$py_bin" "$here/generate.py" "$replay/fixtures"
"$py_bin" "$here/../schedule.py" "$replay/fixtures"
cmp "$here/fixture-manifest.csv" "$replay/fixtures/manifest.csv"
cmp "$here/schedule.csv" "$replay/fixtures/schedule.csv"
"$here/../run_panel.sh" "$replay/fixtures" "$replay"
