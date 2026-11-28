# Reproduce Clock Repair discovery

The published comparison used Apple M1 Pro, macOS 15.7.7, Apple Clang 17, Python 3.12, NumPy 2.3.5, pandas 2.2.3, Polars 2.2.0 and one Polars thread. Clock variants and controls used the same sorted-array contract. [Preregistered screen](PROTOCOL.md) · [Worker A](results/A.csv) · [Worker B](results/B.csv) · [Summary](results/summary.csv)

## Commands

Use the repository root as the starting directory. Fetch only the two discovery files. Calendar months and archived row order define the fixtures. [NOAA observations](https://www.ndbc.noaa.gov/historical_data.shtml)

```sh
B="$PWD/searching/clock-repair/python/benchmarks"
mkdir -p /tmp/clock-repair-study
cd /tmp/clock-repair-study
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5 pandas==2.2.3 polars==2.2.0
curl -fLsS https://www.ndbc.noaa.gov/data/historical/cwind/buzm3c2023.txt.gz -o wind.gz
curl -fLsS https://www.ndbc.noaa.gov/data/historical/stdmet/buzm3h2023.txt.gz -o station.gz
shasum -a 256 -c "$B/fixtures.sha256"
cc -O3 -Wall -Wextra -Werror -std=c11 -dynamiclib "$B/../native.c" -o clock.dylib
export POLARS_MAX_THREADS=1 OPENBLAS_NUM_THREADS=1
python -B "$B/discover.py" --lib ./clock.dylib --test
for worker in A B; do
  python -B "$B/discover.py" --lib ./clock.dylib --station station.gz --wind wind.gz \
    --worker "$worker" --output "$worker.csv"
done
python -B "$B/summarize.py" . > summary.csv
```

From the repository root, run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true searching/clock-repair/ClockRepair.lean`. Use `python3 -B "$B/build_paper.py"` with ReportLab to rebuild the chart and paper from the checked-in results. The DESW1 confirmation files remain untouched.
