# Peak Pair Profile in Rust

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```rust
use peak_pair_profile::profile;
assert_eq!(profile(&[0, 0, 1, 3], 3), vec![(2, 1), (3, 2)]);
```

## Local package usage

Add `peak-pair-profile = { path = "/absolute/path/to/peak-pair-profile/rust" }` under `[dependencies]` in your Cargo.toml. Build a local source package with `cargo package --allow-dirty --offline`.

## Tests

```sh
cargo test --offline --release
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
