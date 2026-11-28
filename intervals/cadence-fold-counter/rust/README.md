# Cadence Fold Counter in Rust

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Across eight held-out PhysioNet ECG records (2,048 beats, width 1,280 ticks, capacity 15), the paired median was 0.994× the fastest alternative’s time in worker A. On the second record, the bitset counter was fastest and Rust Cadence Fold took 1.91× its time.
>
> [Bitset counter code](../../phase-window-counter/rust/src/bin/bench.rs#L99) · [Timings](../python/benchmarks/rust-go/results/heldout/pairs.csv)
<!-- /performance-verdict -->

For a periodic event log, this counter measures how many reporting-grid offsets keep every bin within a chosen capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return the number of integer clock origins for which every width-sized bin obeys the stated capacity. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```rust
use cadence_fold_counter::count;

fn main() {
    assert_eq!(count(&[0, 0, 1, 3], 3, 2), 1);
}
```

### Install from GitHub

In a Cargo application, use the dependency section below. If the section already exists, copy the package line into it. The full Git revision pins the experiment-only source. Save the example above as `src/main.rs`, then run `cargo run`. Cargo fetches the repository and resolves the `cadence-fold-counter` package from `intervals/cadence-fold-counter/rust`.

```toml
[dependencies]
cadence-fold-counter = { git = "https://github.com/xdlbx/algorithms.git", rev = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb" }
```

## Local package usage

Add `cadence-fold-counter = { path = "/absolute/path/to/cadence-fold-counter/rust" }` under `[dependencies]` in your Cargo.toml. Build a local source package with `cargo package --allow-dirty --offline`.

## Tests

```sh
cargo test --offline --release
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
