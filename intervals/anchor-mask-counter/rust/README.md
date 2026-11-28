# Anchor Mask Counter in Rust

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Anchor Mask took 0.406 µs per query. The fastest tested alternative on that month, the dense difference array, took 0.435 µs. None of the eight public query settings qualified in Rust. At this width it won six of six discovery months and five of six confirmation months.
>
> [Dense difference array code](../../phase-window-counter/rust/src/bin/bench.rs#L56) · [Timings](../../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a batch processor with bursty arrivals, this function counts clock offsets that keep every fixed-width batch within capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64. Use a shared &[u64] slice, u64 width, and usize capacity.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

From this language directory, save the example as `example.rs` in a temporary directory. Compile the standalone source and link that example against it.

```rust
use anchor_mask_counter::count;

fn main() {
    assert_eq!(count(&[0, 1], 4, 1), 1);
}
```

```sh
out=$(mktemp -d)
rustc --edition=2021 --crate-name anchor_mask_counter --crate-type rlib src/lib.rs --out-dir "$out"
rustc --edition=2021 /path/to/example.rs --extern anchor_mask_counter="$out/libanchor_mask_counter.rlib" -o "$out/example"
"$out/example"
```

### Install from GitHub

In a Cargo application, use the dependency section below. If the section already exists, copy the package line into it. The full Git revision pins the experiment-only source. Save the example above as `src/main.rs`, then run `cargo run`. Cargo fetches the repository and resolves the `anchor-mask-counter` package from `intervals/anchor-mask-counter/rust`.

```toml
[dependencies]
anchor-mask-counter = { git = "https://github.com/xdlbx/algorithms.git", rev = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb" }
```

## Local package usage

In a consumer project, add this crate by local path and put the same example in `src/main.rs`.

```sh
cargo add anchor-mask-counter --path /absolute/path/to/algorithms/intervals/anchor-mask-counter/rust
cargo run
```

The local package version is 0.1.0. Its [Cargo manifest](Cargo.toml) excludes research tables and fixture files from the package.

## Tests

Run the checks from this directory.

```sh
cargo test --locked --release
```

The differential suite performs 12,760 comparisons with an independent bin-occupancy oracle. It includes duplicate keys, positive witness gaps of 1, 63, 64 and 65, unsigned extremes, and invalid parameters.

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 1 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

See the [shared benchmark and reproduction guide](../python/benchmarks/README.md) for the timed controls, input families and validation protocol.
