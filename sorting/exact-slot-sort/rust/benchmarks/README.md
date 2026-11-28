# Rust sorting benchmarks

[Algorithm guide](../../README.md) · [Rust implementation](../README.md) · [Research paper](../../Exact-Slot-Sort.pdf)

## Overview

The suite compares the five candidate implementations and the Rust controls on the same unsigned 64-bit fixtures.

## Reproduce

Each candidate is a standalone, dependency-free library crate under `sorting/<name>/rust`. Its `sort(&mut [u64])` returns a route and writes a sorted permutation back into the slice. The shared harness uses crate versions locked in Cargo.lock. The measured build used rustc 1.95.0 (59807616e), aarch64-apple-darwin, Cargo's release profile and native CPU tuning.

From the repository root:

```sh
python3 sorting/exact-slot-sort/python/benchmarks/fixtures/generate.py
export RUSTFLAGS='-C target-cpu=native'
for d in sorting/*/rust; do cargo test --manifest-path "$d/Cargo.toml" --locked; done
cargo test --manifest-path sorting/exact-slot-sort/rust/benchmarks/Cargo.toml --release --locked
cargo build --manifest-path sorting/exact-slot-sort/rust/benchmarks/Cargo.toml --release --locked
sorting/exact-slot-sort/rust/benchmarks/target/release/sort-study --check
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py sorting/exact-slot-sort/rust/benchmarks/target/release/sort-study sorting/exact-slot-sort/python/benchmarks/fixtures/generated/manifest.csv > "${TMPDIR:-/tmp}/replicate-rust.csv"
```

## Methods and verification

Each fixture is length- and SHA-256-checked. The standard stable sorter produces a full expected vector outside timing. Five seed repetitions follow one discarded warmup per size and family. Fixture order is shuffled within a repetition, and method order is shuffled within a shared-input block. Input generation, decoding, copying and validation are excluded; the sort itself includes scratch allocation, fallback and output writes. All 2,200 recorded outputs matched. Independent u128 arithmetic and a frequency-map oracle cross-check the routes of all candidates on 5,861 exhaustive and seeded input vectors.

The baselines are the Rust standard library's optimized stable and unstable slice sorts, radsort 0.1.1, compressed counting and a histogram/scatter bucket algorithm using the same dyadic fit. Compressed counting drops constant low bits and comparison-sorts when its histogram would exceed four times input length. The multi-element buckets in the matched baseline use the standard unstable sorter. All measured Rust entry points are single-threaded. [Rust slice sorting](https://doc.rust-lang.org/std/primitive.slice.html#method.sort_unstable) · [radsort 0.1.1](https://docs.rs/radsort/0.1.1/radsort/)

## Recorded results

[Raw timing rows](timings.csv) identify the fixture, repetition, method, elapsed nanoseconds and route.

The saved CSV and the harness use the original method IDs.

| CSV method | Algorithm folder |
| --- | --- |
| `dyadic-strict` | `exact-slot-sort` |
| `dyadic-one-spill` | `one-spill-sort` |
| `dyadic-pair-buckets` | `twin-bucket-sort` |
| `spacing-pair-sort` | `any-spacing-pair-sort` |
| `mean-width-pair-sort` | `mean-width-pair-sort` |
