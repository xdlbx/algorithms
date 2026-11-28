# March and September 2019 yellow-taxi pickups at 60 seconds

For each month, the eight prespecified dates are 03, 06, 09, 12, 15, 18, 21 and 24. March supplies the discovery inputs and September supplies the confirmation inputs. These dates are disjoint from the earlier PyPy 900-second study, which used the same two monthly archives. All 16 dates supplied the requested 32,768 pickups. [Manifest and key hashes](manifest.csv) · [Availability and cutoff ties](availability.csv) · [Exact occupancy profiles](answers.csv) · [Earlier PyPy fixture manifest](../../../../python/benchmarks/pypy-900/fixtures/manifest.csv)

## Data provenance

The New York City Taxi and Limousine Commission (TLC) publishes monthly Parquet files of trip records submitted by technology providers. The agency cautions that it cannot guarantee their accuracy. The March and September 2019 downloads are listed on its official yellow-taxi trip-record page. NYC Open Data’s Technical Standards Manual §2.3.2 describes published open datasets as available without licensing requirements. This extract retains one civil-second pickup timestamp per selected record. The source inventory records each official URL, size in bytes and SHA-256. [TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Pinned source files](sources.csv) · [NYC Open Data Technical Standards Manual](https://www.nyc.gov/content/dam/nycgov/opendata/downloads/open-data-coordinators/NYC_OpenData_TechnicalStandardsManual.pdf)

The extractor reads the timezone-free `tpep_pickup_datetime` field and skips nulls. On each date it sorts all pickups at or after 07:00 and before the next midnight, treating civil-time labels as seconds since 1970-01-01 without a timezone conversion. It takes the first 32,768 records, including repeated timestamp values. Each date supplied between 161,973 and 265,449 eligible records. The fixed-size cutoff fell within a group of identical seconds on 12 dates. The availability table gives both the selected and available multiplicities at the cutoff. A second extraction using the original partition-based selector reproduced every input byte for byte. [Replication recipe](../prepare.py) · [Original extraction method](../../../../python/benchmarks/corpus/prepare.py)

## Exact answers and replay

Each archived gzip expands to a sequence of 32,768 unsigned 64-bit integers in little-endian order. For each date, the answer lists pairs of `peak:phase_count` in increasing order of peak occupancy. The event-residue sweep, the forbidden-interval capacity solver and direct counting in physical bins independently agreed on the full profile on all 16 dates. Each histogram accounts for precisely 60 integer phases. [Independent C++17 reference](../../../../python/benchmarks/corpus/oracle.cpp) · [Checksums for the compressed keys and CSV tables](SHA256SUMS)

Run from the parent `packed-60` directory. Unpacking and key verification need only Python 3. The full answer check also needs a C++17 compiler, selected by `CXX` or available as `c++`.

```sh
python3 prepare.py unpack /tmp/ruby-packed-60-keys
python3 prepare.py verify /tmp/ruby-packed-60-keys
```

Recreating the corpus uses NumPy and PyArrow. The tested versions were NumPy 2.5.5 and PyArrow 19.0.1. The online form fills a cache with the two official Parquet files and verifies their SHA-256 digests and sizes. The offline form uses already verified downloads in that cache. Both compare the reconstructed keys, availability and all oracle outputs with the archived evidence.

```sh
python3 prepare.py recreate /tmp/ruby-packed-60-rebuilt /tmp/nyc-taxi-cache
python3 prepare.py recreate /tmp/ruby-packed-60-offline /tmp/nyc-taxi-cache --offline
```
