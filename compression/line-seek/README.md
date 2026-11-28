# Line Seek

[![CC0 original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![No qualifying speed advantage](../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](ruby/benchmarks/)

## What problem does this solve?

An on-call engineer investigating an alert at line 80,000 needs the lines leading up to it. Call `read_lines(79968, 32)` to get lines 79,969–80,000 with their original endings. The reader can open a compressed archive, locate the first relevant frame and decode only the frames the excerpt touches.

## Performance comparisons

**Research only.** Line Seek took **2.25–2.26×** the time of the fastest storage-eligible control at the paired medians. Its archives used **110.7–112.8%** of the single-frame reference size, above the 110% cap in all eight fixtures. Fixed-byte seekable Zstandard with a sparse row index led every fixture in both workers. [Seekable Zstandard](https://github.com/facebook/zstd/tree/v1.5.7/contrib/seekable_format) · [Per-fixture winning sizes and timings](ruby/benchmarks/results/summary.csv)

![Line Seek paired query time relative to the fastest control within budget across eight HDFS fixtures in two Ruby workers](ruby/benchmarks/comparison.svg)

Ruby 4.0.6 on Apple M1 Pro read 64 random starts at lengths of 1 and 32 from open archives. Both workers used the same eight 32,768-line fixtures. We counted all stored index bytes and used independent controls from seekable Zstandard and HTSlib BGZF. The uncompressed index was a separate speed and space reference. [Public workload](https://zenodo.org/records/8196385) · [BGZF](https://www.htslib.org/doc/bgzip.html)

## How it works

Line Seek packs whole lines into independently compressed frames near 256 KiB. It stores one byte offset every 32 lines in frames with at least 256 lines. Checkpoints cut about 36% of the elapsed time versus scanning the same frames from the beginning. The archive without checkpoints still exceeded the cap on seven fixtures, and the reader decodes the full frame before slicing the result. Reopening the study would require an independently justified layout that addresses both costs.

## Verification and tests

Lean proves that reading from the frame directory and sparse checkpoints returns the specified byte slice for valid, line-aligned decoded frames. It also checks that the dense-frame checkpoint leaves at most 31 preceding lines to skip. Executable tests check the actual codec and Ruby path on 318,850 boundary-case reads across the 25 methods, plus 51,200 discovery output comparisons across both workers. [Lean proof](LineSeek.lean) · [Executable tests](ruby/benchmarks/test_discovery.rb)

## Source and package usage

The discovery prototype has a reproducible source setup. The results support using the established controls for this workload. [Ruby guide](ruby/) · [Performance paper](Line-Seek.pdf) · [Frozen protocol and reproduction](ruby/benchmarks/) · [CC0 reuse terms](../../README.md#reuse)
