# Discovery pilot

The exploratory CPython implementation searched the entire input for a short witness before testing longer constraints. In this cell two ordinary allowed arcs near the beginning are disjoint. Every remaining gap is at least the grid width. Both methods return zero, but the exploratory search reaches the end of the 1,048,576-key array before discovering the contradiction.

| CPython method | Median time per call | Observed min–max |
|---|---:|---:|
| Initial unfused scout | 75.235 ms | 74.610–76.920 ms |
| Phase Window Counter 0.1.0 | 0.909 µs | 0.884–0.953 µs |

The benchmark used CPython 3.12.13 on the Apple M1 Pro. Each of five measured fixture seeds followed one warm-up fixture. Order alternated according to the joint exploratory panel. One warm-up call per method estimated a fixed batch targeting 500 µs, capped at 4,096 calls. The original elapsed field measures the complete batch, including an equality check for every return. The previous counter’s submicrosecond calls are timing-sensitive. The final primary experiment implements early contradiction checks during discovery and uses adaptive measured batching. [Original observations](timings.csv) · [Input digests](fixtures.csv) · [Initial source](unfused.py)

Generate the primary fixtures as described in the parent benchmark guide. From this directory, the command below replays the two retained methods in their original relative order. It excludes the other methods interleaved in the full exploratory panel, so host timing and cache history can differ.

```sh
python3 ../../../../../sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py \
  python3 replay.py /path/to/primary/fixtures /tmp/discovery-pilot.csv
```

The six fixture hashes (including warm-up) are fixed. The two methods verify their return values on every invocation. [Primary benchmark guide](../README.md)
