# Phase Window Counter in Rust

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#phase-window-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Phase Window took 2.409 µs per query. The fastest tested alternative on that month, the Anchor Mask Counter, took 0.406 µs. None of the eight public query settings qualified in Rust.
>
> [Anchor mask counter code](../../anchor-mask-counter/rust/src/lib.rs#L13) · [Timings](../python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a meter report with a per-bin cap, this function counts how many clock offsets work across all recorded readings. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Phase-Window-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64. Use a shared &[u64] slice, u64 width, and usize capacity.

## Source usage

From this language directory, save the example as `example.rs` in a temporary directory. Compile the standalone source and link that example against it.

```rust
use phase_window_counter::count;

fn main() {
    assert_eq!(count(&[0, 1], 4, 1), 1);
}
```

```sh
out=$(mktemp -d)
rustc --edition=2021 --crate-name phase_window_counter --crate-type rlib src/lib.rs --out-dir "$out"
rustc --edition=2021 /path/to/example.rs --extern phase_window_counter="$out/libphase_window_counter.rlib" -o "$out/example"
"$out/example"
```

### Install from GitHub

In a Cargo application, use the dependency section below. If the section already exists, copy the package line into it. The full Git revision pins the experiment-only source. Save the example above as `src/main.rs`, then run `cargo run`. Cargo fetches the repository and resolves the `phase-window-counter` package from `intervals/phase-window-counter/rust`.

```toml
[dependencies]
phase-window-counter = { git = "https://github.com/xdlbx/algorithms.git", rev = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb" }
```

## Local package usage

In a consumer project, add this crate by local path and put the same example in `src/main.rs`.

```sh
cargo add phase-window-counter --path /absolute/path/to/algorithms/intervals/phase-window-counter/rust
cargo run
```

The local package version is 0.1.0. Its [Cargo manifest](Cargo.toml) excludes research tables and fixture files from the package.

## Tests

Run the checks from this directory.

```sh
cargo test --locked --release --features bench
```

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

`phase_window_counter::count(&[u64], width: u64, capacity: usize)` operates on sorted words and returns an exact u64 count. The library has no runtime dependencies. A zero width or zero capacity violates the public precondition and panics. The optional benchmark feature enables SHA-256 fixture checks.

The candidate intersects nonwrapping allowed phase intervals, then clips and merges the complementary gaps of wrapping intervals. All reported counts include phases 0 through width−1. Inputs must be sorted. A width of 2⁶⁴−1 is valid.

The sparse baseline integrates coverage events for every forbidden arc, including arcs that wrap. The dense baseline stores endpoint increments and decrements in an array of length width and computes their prefix sum. The bitset baseline intersects allowable phases by clearing forbidden bit ranges. Dense and bitset methods run for width ≤ 2²⁰. Direct enumeration tests actual bins for every phase for width ≤ 4096 and n·width ≤ 2,000,000. The independent key-occupancy sweep begins with the true occupied bins at phase zero. It sorts per-key crossing events, moves each key into the preceding bin at its event, and integrates valid phase intervals, without using the candidate’s pair constraint. All feasible baselines are timed within each shared-input block. [Klee’s interval-union problem](https://doi.org/10.1080/00029890.1977.11994336) · [Blelloch on prefix sums](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/scandal/public/papers/CMU-CS-90-190.html)

All measurements used the same checksum-verified, sorted uint64 fixtures. One full set of rep-0 warmups precedes four measured rounds; case order within each round and method order within each case are deterministically shuffled. Each timed count is checked against the per-key occupancy oracle and the independent forbidden-arc sweep. Checks and file I/O occur outside timing. There are also 15,330 differential test calls over exhaustive zero-or-one adjacent gaps at lengths 0–8, capacities 1–3 and widths 1–10, plus 600 random cases and 28 boundary cases, covering widths up to the unsigned 64-bit maximum. The CSV's result column is an unsigned decimal count.

From the repository root, use the following commands. The recorded native release build used rustc 1.95.0 on AArch64. The bitset comparison stores 64 phases per word and subtracts population counts when clearing a range. [Rust u64 population count](https://doc.rust-lang.org/std/primitive.u64.html#method.count_ones)

```sh
study=intervals/phase-window-counter
export RUSTFLAGS='-C target-cpu=native'
python3 "$study/python/benchmarks/fixtures/generate.py"
cargo test --release --locked --features bench --manifest-path "$study/rust/Cargo.toml"
cargo build --release --locked --features bench --manifest-path "$study/rust/Cargo.toml"
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py "$study/rust/target/release/phase-bench" "$study/python/benchmarks/fixtures/generated/manifest.csv" > "${TMPDIR:-/tmp}/replicate-phase-rust.csv"
```

### Short-call timing supplement

Three individual calls in the original `timings.csv` registered zero elapsed nanoseconds. The separate `short-call-batches.csv` reports the two affected family and size combinations. It includes every eligible method, the same four measured fixtures per combination and a discarded warmup fixture for each combination.

```sh
study=intervals/phase-window-counter
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py "$study/rust/target/release/phase-bench" --batch-short "$study/python/benchmarks/fixtures/generated/manifest.csv" > "${TMPDIR:-/tmp}/replicate-short-call-batches.csv"
```

Within each fixture the harness permutes method order, then doubles calls per batch until the first batch spanning at least one millisecond. Only that batch is recorded. Each invocation receives opaque inputs through `std::hint::black_box`. Its result passes through the same barrier and feeds a mismatch check against the occupancy oracle. The integer total and call count can be used to recompute time per call. This measurement includes loop overhead and reuses the same keys, which favors warm caches and branch predictors.

| Family and length | Candidate median ns/call | Bitset median ns/call | Median paired bitset/candidate ratio |
| --- | ---: | ---: | ---: |
| Disjoint windows, 8,192 | 4.668 | 39.284 | 8.36× |
| Duplicate cluster, 1,024 | 2.410 | 27.091 | 11.20× |

Bitset had the lowest elapsed time among eligible baselines on all eight measured fixtures.
