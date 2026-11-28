# Ruby sorting benchmarks

[Algorithm guide](../../README.md) · [Ruby implementation](../README.md) · [Research paper](../../Exact-Slot-Sort.pdf)

## Overview

Five standalone Ruby implementations sort an existing Array of unsigned 64-bit Integer keys. Each implementation's `sort!(keys)` mutates the supplied Array and returns the route. The unsigned domain is a precondition. Ruby Integer arithmetic preserves all key bits. Fallback uses `Array#sort!`.

## Reproduce

The recorded run used arm64 CRuby 4.0.6, YJIT disabled, Numo NArray Alternative 0.12.0, and CSV 3.3.5, on an Apple M1 Pro. From the repository root, with Ruby 4.0 and Bundler available.

```sh
BUNDLE_GEMFILE=sorting/exact-slot-sort/ruby/benchmarks/Gemfile bundle install
ruby sorting/exact-slot-sort/ruby/benchmarks/check.rb
python3 sorting/exact-slot-sort/python/benchmarks/fixtures/generate.py
BUNDLE_GEMFILE=sorting/exact-slot-sort/ruby/benchmarks/Gemfile python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py bundle exec ruby sorting/exact-slot-sort/ruby/benchmarks/benchmark.rb sorting/exact-slot-sort/python/benchmarks/fixtures/generated/manifest.csv /tmp/ruby-sorting-replay.csv
```

The checks compare results and execution routes with independent reference calculations on 20,168 inputs per implementation. Cases cover exhaustive short arrays, zero and maximal uint64 values, duplicate keys, both hole positions for one-spill repair, multiple collisions, and translated strata with non-power-of-two widths. Each algorithm directory has a standalone test entry.

## Methods and verification

- `ruby-array-sort` invokes `Array#sort!`. `ruby-prescan-array-sort` checks adjacent elements first, then delegates to `Array#sort!` when necessary.
- `ruby-tally-sort` constructs a native Ruby frequency hash with `Enumerable#tally`, sorts its distinct keys, and fills the destination array with their multiplicities.
- `numo-uint64-array-roundtrip` includes conversion from Array to Numo::UInt64, the in-place compiled native sorter, conversion of the complete result back to Array, and replacement of the existing Array's contents. These methods and the five candidates share the ordinary Ruby Array input/output contract.
- `numo-uint64-narray-native` starts and ends with a Numo::UInt64 array. Only the sort call is timed. The Numo C extension uses its type-specialized quicksort kernel. [Numo 0.12.0 source](https://github.com/yoshoku/numo-narray-alt/blob/v0.12.0/ext/numo/narray/src/mh/sort.h) · [Ruby Array documentation](https://docs.ruby-lang.org/en/4.0/Array.html)

The benchmark checks each fixture's SHA-256, permutes blocks within each repetition, and randomizes algorithm order within each block. Ruby constructs a fresh, unshared ordinary Array for every Array-input method to avoid first-write copy-on-write differences. Each method receives identical integer values in the same order. Input preparation and the full output check against Ruby's sorted reference are outside the timing window. Scratch and fallback inside the method are included. Ruby uses the monotonic nanosecond clock. Repetition zero is discarded. The CSV records five measured repetitions per family and size. The desktop experiment lock serialized the timed processes. No affinity pinning or deliberate cache flushing was applied.

## Recorded results

At least one candidate had a lower median than Ruby Array#sort! in 26 of 44 family-size cells and beat the best ordinary-Array baseline in one. That cell was the 65,536-key minute-index trace. Exact Slot Sort took 74.54 ns/key, Array#sort! 90.77 ns/key, and the separately timed typed Numo comparator 58.01 ns/key. No candidate beat the fastest baseline including typed-array results in any cell. On shuffled aligned jitter at 262,144 keys, strict took 166.4 ns/key, Array#sort! 573.9 ns/key, Numo's Array-to-Array round trip 136.1 ns/key, and its typed-array sort 64.9 ns/key. Times are medians of five trials per cell on one machine.

The CSV retains the original experiment method IDs. The source directories are mapped as follows.

| Timing ID | Source directory |
| --- | --- |
| `dyadic-strict` | `sorting/exact-slot-sort/ruby` |
| `dyadic-one-spill` | `sorting/one-spill-sort/ruby` |
| `dyadic-pair-buckets` | `sorting/twin-bucket-sort/ruby` |
| `spacing-pair-sort` | `sorting/any-spacing-pair-sort/ruby` |
| `mean-width-pair-sort` | `sorting/mean-width-pair-sort/ruby` |
