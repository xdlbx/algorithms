# March and September 2019 yellow-taxi pickups

The 900-second replication uses eight March dates for discovery and eight September dates for confirmation. Both months use days 02, 05, 08, 11, 14, 17, 20 and 23. All 16 dates supplied the planned 32,768 pickups. [Fixture hashes](manifest.csv) · [Eligible counts and cutoff ties](availability.csv) · [Exact phase histograms](answers.csv)

## Source and extraction

Technology providers submitted the yellow-taxi trip records to the New York City Taxi and Limousine Commission (TLC), which publishes the monthly Parquet files and cautions that it cannot guarantee their accuracy. The two pinned downloads are listed on its official 2019 trip-record page. NYC Open Data’s Technical Standards Manual §2.3.2 describes published open datasets as public resources available without licensing requirements. This extract contains one pickup coordinate per selected record. [TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Source URLs, sizes and SHA-256](sources.csv) · [NYC Open Data Technical Standards Manual](https://www.nyc.gov/content/dam/nycgov/opendata/downloads/open-data-coordinators/NYC_OpenData_TechnicalStandardsManual.pdf)

The extractor reads the timezone-free `tpep_pickup_datetime` field, skips nulls, and selects clock times from 07:00 inclusive until the following midnight exclusive. It encodes the source’s civil-time labels as whole seconds since 1970-01-01, without daylight-saving adjustments. It sorts all eligible timestamps for each date and keeps the first 32,768, including repeated values. Eligible counts ranged from 118,534 to 257,862. The fixed-size cutoff fell inside a group of equal timestamps on eight dates. The availability table gives both the selected and available counts at the last second. All 16 vectors matched the published partition-based extractor byte for byte. [Original selection implementation](../../corpus/prepare.py) · [Replication extractor](../prepare.py)

Each gzip file unpacks to 32,768 little-endian unsigned 64-bit integers. Profiles use `peak:phase_count` pairs in order of increasing peak. An event-residue sweep, a capacity solver based on the union of forbidden intervals, and direct enumeration of the physical bins independently reproduce every histogram. Each one accounts for all 900 integer phases. [Shared C++17 oracle](../../corpus/oracle.cpp) · [Archive checksums](SHA256SUMS)

## Replay

Run from the parent `pypy-900` directory. Unpacking and checking the key hashes use the Python standard library. Checking the complete profiles also requires a C++17 compiler on the path as `c++`, or selected with `CXX`.

```sh
python3 prepare.py unpack /tmp/pypy-900-keys
python3 prepare.py verify /tmp/pypy-900-keys
```

To regenerate the vectors from the official Parquet files, install NumPy and PyArrow (tested with NumPy 2.5.5 and PyArrow 19.0.1). The first command below downloads both originals if needed and checks their size and SHA-256 before use. Both commands compare the resulting keys, per-date availability and independently computed answers with the archived values.

```sh
python3 prepare.py recreate /tmp/pypy-900-rebuilt /tmp/pypy-900-cache
python3 prepare.py recreate /tmp/pypy-900-offline /tmp/pypy-900-cache --offline
```
