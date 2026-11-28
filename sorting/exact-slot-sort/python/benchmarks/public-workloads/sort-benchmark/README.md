# Uniform and skewed 100-byte records

This study uses gensort and valsort 1.5, the public input generator and output validator for Sort Benchmark. Each record contains an 80-bit key followed by a 90-byte payload. We compare single-thread in-memory sorts at 65,536 and 1,000,000 records, using three disjoint starting offsets within each size and distribution. Within each distribution, the smaller sequence is a prefix of the corresponding larger sequence. These local timings do not measure disk-to-disk throughput or qualify as a GraySort or MinuteSort score. [Upstream tools](https://www.ordinal.com/gensort.html) · [Sort Benchmark rules](https://sortbenchmark.org/)

## Run

From the repository root, use Python 3.11+, a C++20 compiler, make, gcc, curl, tar and zlib. Allocate a writable scratch directory for downloaded tools, binary records and build products. Only the CSV belongs in the results directory.

```sh
bench=sorting/exact-slot-sort/python/benchmarks
python3 "$bench/with_timing_lock.py" python3 "$bench/public-workloads/sort-benchmark/run.py" \
    /tmp/gensort-build /tmp/gensort-results
```

The runner verifies SHA-256 digests before using gensort 1.5, pdqsort and Highway 1.4.0. It compiles gensort's upstream single-thread configuration, invokes each sort in a fresh process in reproducibly shuffled order and uses the platform's steady clock. Each timing includes allocations, prefix construction, the chosen sorter, comparison of residual ties and record gathering where applicable. File I/O, oracle construction and validation are outside the timer.

## Inputs, controls and validation

The integer-sort APIs accept 64-bit keys. The adapter stores the high key bits together with each source record's index, sorts the surrogates, resolves every prefix tie using all ten key bytes and copies back all 100 original bytes. Controls include libc++ std::sort and pdqsort on full records, a ten-pass indexed byte radix, and std::sort and Highway VQSort through the identical adapter. The latter two isolate the effect of changing only the integer sorting kernel. [pdqsort](https://github.com/orlp/pdqsort/tree/b1ef26a55cdb60d236a5cb199c4234c704f46726) · [Highway VQSort](https://github.com/google/highway/tree/1.4.0/hwy/contrib/sort)

Every measured sort must pass upstream valsort, preserve the additive CRC from generation, and match a separately sorted byte-exact full-record oracle. Equal-key groups are canonicalized only for the multiset comparison. The sorted file passed to valsort contains the algorithm's actual output order. A preliminary corpus exercises empty and singleton arrays, equal eight-byte prefixes, colliding full keys and distinguishable payloads. Per-offset timings, routes, SHA-256 input identities, generator and validator checksums are in [observations.csv](observations.csv).

## Record adapter tests

Run the independent Python oracle against the compiled binary with `python3 check_records.py /tmp/gensort-build/records`. It checks 850 method/input pairs across powers-of-two boundaries, equal prefixes, equal full keys, unsigned extremes, reversed order and distinct payloads, and rejects a truncated record. This audit also passed with AddressSanitizer and UndefinedBehaviorSanitizer enabled on the adapter and included research headers. To reproduce that configuration, reuse the generator build directory and compile from the repository root.

```sh
work=/tmp/gensort-build
study=sorting/exact-slot-sort/python/benchmarks/public-workloads/sort-benchmark
clang++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -I. -I"$work" \
    "$study/records.cpp" "$work/vq/libexternal_vq.a" -o "$work/records-sanitized"
python3 "$study/check_records.py" "$work/records-sanitized"
```
