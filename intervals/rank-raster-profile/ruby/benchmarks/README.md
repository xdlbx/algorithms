# Rank Raster Profile Ruby benchmarks

The measured callers compute a reporting-grid sensitivity profile on timestamped pickups. Each output pair states the busiest-bin count and how many clock origins produced it. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

The [shared benchmark guide](../../python/benchmarks/bindings/README.md) gives the frozen corpus, independent oracle, competitors, native library build and replay commands. The ordinary panel supplies sorted Ruby arrays. The packed panel supplies frozen native-endian strings, charging each competitor for its own conversions.

Run the synthetic differential checks from this directory with a study build of the native library. These check both complete returned output and packed-vs-ordinary agreement for all measured comparators.

```sh
ruby test_controls.rb /tmp/librank-study.so
```

[Raw measured batches](results) · [Stage/worker summaries](../../python/benchmarks/bindings/summary.csv)
