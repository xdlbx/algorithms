# Rank Raster independent taxi fixtures

These records supply observed pickup seconds for a report whose clock origin can shift. A profile counts the origins giving each busiest-bin count on that date’s selected trips. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The April and November 2019 yellow taxi trip archives provide disjoint examples of recorded pickup times. The study defines its own grid-alignment reporting question. The corpus contains 16 complete 32,768-event days and 64 checked queries. The same daily input is used for four widths, preserving simultaneous pickups. [Frozen plan and split](PLAN.md) · [Input digests](fixtures/manifest.csv) · [All exact profiles](fixtures/answers.csv) · [Source digests](sources.csv)

## Provenance and reuse

The New York City Taxi and Limousine Commission publishes yellow taxi trip records supplied by technology providers. The TLC describes limitations of the supplied records. NYC Open Data describes published datasets as public resources available without licensing requirements. These derived arrays retain only selected civil-second pickup timestamps with ties. [NYC TLC trip data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [NYC Open Data Technical Standards Manual](https://opendata.cityofnewyork.us/wp-content/uploads/NYC_OpenData_TechnicalStandardsManual.pdf)

## Replay

For a replay using only the repository, unpack the 16 pinned event arrays into a temporary directory. The checker verifies their length and SHA-256 before recomputing every answer. Run from this directory with Python 3, gzip and a C++17 compiler.

```sh
out=/tmp/rank-raster-fixtures
mkdir -p "$out/keys"
cp fixtures/manifest.csv fixtures/availability.csv "$out/"
for file in fixtures/keys/*.u64le.gz; do
  gzip -dc "$file" > "$out/keys/$(basename "$file" .gz)"
done
python3 check.py "$out" /tmp/rank-raster-oracle
cmp fixtures/answers.csv "$out/answers.csv"
```

## Rebuild from the original archives

Run from this directory. The original archives total about 211 MB. `prepare.py` verifies their digests, and it supports `--offline` when reusing a populated cache. Outputs are sorted little-endian uint64 arrays with one row per query and a canonical sparse profile string `peak:count|peak:count` in order of increasing peak.

```sh
python3 -m venv /tmp/rank-raster-input-tools
/tmp/rank-raster-input-tools/bin/pip install numpy pyarrow==19.0.1
/tmp/rank-raster-input-tools/bin/python prepare.py /tmp/rank-raster-cache /tmp/rank-raster-fixtures
python3 check.py /tmp/rank-raster-fixtures /tmp/rank-raster-oracle
cmp sources.csv /tmp/rank-raster-fixtures/sources.csv
cmp fixtures/availability.csv /tmp/rank-raster-fixtures/availability.csv
cmp fixtures/manifest.csv /tmp/rank-raster-fixtures/manifest.csv
cmp fixtures/answers.csv /tmp/rank-raster-fixtures/answers.csv
```

The oracle reconstructs the full histogram in three ways. A residue-event sweep updates the occupancies of physical bins. A capacity CDF solver sorts and unions clipped forbidden phase intervals, then recovers the histogram by differencing the feasible counts. A direct checker translates the range to zero, builds an array of cumulative occupancies by coordinate, and explicitly evaluates every physical bin at every phase. Translation permutes the phases and preserves their full histogram. The checker also verifies exact phase-mass conservation and the global extrema implied by the sliding-window maximum. The oracle is never a candidate timing.
