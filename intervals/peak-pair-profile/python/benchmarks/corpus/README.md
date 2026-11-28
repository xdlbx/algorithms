# Public translated-peak workloads

Each query uses one completed trace to answer how its busiest fixed-width bin changes as every boundary shifts together. Each output pair records a peak event count and how many different clock offsets produce it. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The independent corpus contains 32 recorded event arrays, each queried at three fixed widths. Sixteen Google cluster job-submission blocks preserve microseconds, and sixteen New York City taxi pickup dates preserve civil seconds. Adjacent widths share the same array. The stages use disjoint blocks or dates and both retain all planned source groups. These are retrospective workload measurements on two archives. The choice of reporting windows belongs to this study.

[Selection fixed before measurement](PLAN.md) · [Source URLs and digests](sources.csv) · [96 independent answers](fixtures/answers.csv) · [Input hashes](fixtures/manifest.csv) · [Group availability](fixtures/availability.csv) · [Related work and independent controls](RELATED-WORK.md)

## Sources and reuse

Google's ClusterData2011 v2.1 release records a 29-day trace from a Borg cell. Derived vectors retain the submission coordinates of eligible events; they exclude gaps marked by the provider's missing-information flag and preserve equal timestamps. The original authors are John Wilkes and Charles Reiss. They supply the data under Creative Commons Attribution 4.0. [Google trace documentation and license](https://github.com/google/cluster-data/blob/48b12446464b0422abcc18e0ec5b0b13e2f3a90c/ClusterData2011_2.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The NYC Taxi and Limousine Commission publishes yellow taxi trip records supplied by technology providers. These vectors select pickup times from its February and October 2019 files and retain simultaneous pickups. The agency documents the limits of provider accuracy. NYC Open Data describes published datasets as public resources available without licensing requirements and links to the city's terms of use. [NYC TLC trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [NYC Open Data Technical Standards Manual](https://opendata.cityofnewyork.us/wp-content/uploads/NYC_OpenData_TechnicalStandardsManual.pdf)

## Reproduce the fixtures and exact answers

Use Python 3, NumPy and PyArrow 19.0.1, plus a C++17 compiler. Run these commands from this directory. The first command verifies every downloaded object's hash and stores the original files in the designated cache; rerun with `--offline` to regenerate from that cache. Fixture paths name raw little-endian unsigned 64-bit values with no header. The repository carries the source and result digests so a clean replay can verify all regenerated arrays without storing the original archives.

```sh
python3 -m venv /tmp/peak-input-tools
/tmp/peak-input-tools/bin/pip install numpy pyarrow==19.0.1
/tmp/peak-input-tools/bin/python prepare.py /tmp/peak-input-cache /tmp/peak-fixtures
python3 check.py /tmp/peak-fixtures /tmp/peak-oracle-build
cmp fixtures/manifest.csv /tmp/peak-fixtures/manifest.csv
cmp fixtures/availability.csv /tmp/peak-fixtures/availability.csv
cmp fixtures/answers.csv /tmp/peak-fixtures/answers.csv
```

The oracle first sweeps all single-event residue transitions, tracking bin multiplicities and their maximum. A separate solver counts the feasible phases at each queried capacity by sorting and merging forbidden intervals, recursively recovering nonzero histogram differences. It also directly enumerates all phases for the taxi files and verifies up to five distinct physical phases per Google width. Every output must sum to the width, satisfy the scan lower bound and place positive mass at the exact sliding-window maximum. The data definitions and these checks are independent of the competing implementations.
