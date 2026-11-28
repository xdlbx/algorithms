# Cadence Fold Counter in Rust

## Overview and API

Return the number of integer clock origins for which every width-sized bin obeys the stated capacity. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```rust
use cadence_fold_counter::count;
assert_eq!(count(&[0, 0, 1, 3], 3, 2), 1);
```

## Local package usage

Add `cadence-fold-counter = { path = "/absolute/path/to/cadence-fold-counter/rust" }` under `[dependencies]` in your Cargo.toml. Build a local source package with `cargo package --allow-dirty --offline`.

## Tests

```sh
cargo test --offline --release
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
