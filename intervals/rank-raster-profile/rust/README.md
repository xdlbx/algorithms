# Rank Raster Profile in Rust

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```rust
use rank_raster_profile::profile;
assert_eq!(profile(&[0, 0, 1, 3], 3), vec![(2, 1), (3, 2)]);
```

## Local package usage

Download `rank-raster-profile-rust-v0.1.0.zip` from the tagged release. In your Cargo project's root, run these commands and add the dependency below to your manifest. The crate builds offline and has no external dependencies. [Rust v0.1.0 release](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0)

```sh
mkdir -p vendor
unzip -q rank-raster-profile-rust-v0.1.0.zip -d rank-raster-release
tar -xzf rank-raster-release/packages/rank-raster-profile-0.1.0.crate -C vendor
```

```toml
[dependencies]
rank-raster-profile = { path = "vendor/rank-raster-profile-0.1.0", version = "=0.1.0" }
```

For a source checkout, use the `intervals/rank-raster-profile/rust` directory as the dependency path.

## Tests

Run the following command in either the extracted crate or the source checkout. The packaged tests cover exhaustive small inputs, duplicate timestamps, large widths and storage boundaries.

```sh
cargo test --offline --release
```

## Version and registry

Pin `rank-raster-profile-rust-v0.1.0` or the versioned ZIP. The measured release applies to 60-second bins on the NYC taxi workload. On Apple M1 Pro the packaged crate used 30.3% to 31.3% less median time in its first standalone comparison. Six additional hand-unrolled frequency histograms narrowed the advantage to 25.9% to 29.0%. The same code cleared the 60-second green-taxi transfer check and missed the Linux x86-64 rule. [Language release decisions](../README.md#version-and-installation) · [Installable-crate comparison](../python/benchmarks/rust-study/packaged-reattest/) · [Final Rust challengers](../python/benchmarks/rust-study/literal-stream-challenge/)
