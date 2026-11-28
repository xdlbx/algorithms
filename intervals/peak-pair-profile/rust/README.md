# Peak Pair Profile in Rust

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** For 32,768 NYC yellow-taxi pickups per date on a 300-second grid, the static bin table finished first on all eight held-out dates in one worker. Rust Peak Pair took 3.00× its time at the paired median. Use the static bin table as the starting comparison for this workload.
>
> [Static bin table code](src/lib.rs#L275) · [Timings](../python/benchmarks/rust-study/results/summary.csv)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```rust
use peak_pair_profile::profile;

fn main() {
    assert_eq!(profile(&[0, 0, 1, 3], 3), vec![(2, 1), (3, 2)]);
}
```

### Install from GitHub

In a Cargo application, use the dependency section below. If the section already exists, copy the package line into it. The full Git revision pins the experiment-only source. Save the example above as `src/main.rs`, then run `cargo run`. Cargo fetches the repository and resolves the `peak-pair-profile` package from `intervals/peak-pair-profile/rust`.

```toml
[dependencies]
peak-pair-profile = { git = "https://github.com/xdlbx/algorithms.git", rev = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb" }
```

## Local package usage

Add `peak-pair-profile = { path = "/absolute/path/to/peak-pair-profile/rust" }` under `[dependencies]` in your Cargo.toml. Build a local source package with `cargo package --allow-dirty --offline`.

## Tests

```sh
cargo test --offline --release
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
