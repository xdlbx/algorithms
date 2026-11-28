# Rank Raster Profile in Rust

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Released for the documented workload](../../../sorting/exact-slot-sort/python/paper/badges/scoped-release.svg)](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0) [![Latest native tests of the released C++ and Rust packages](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml/badge.svg?branch=research%2Fplatform-checks)](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Aresearch%2Fplatform-checks) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Published for 60-second bins on Apple M1 Pro.** Against a hand-unrolled eight-stream histogram, Rust saved 25.9–29.0% across four paired medians on 32,768 NYC yellow-taxi pickups per date. It won all 32 date/worker comparisons. With 4,096 green-taxi pickups it again won all 32, saving 16.4–19.5%. It won 24 of 32 yellow-taxi comparisons on Linux x86-64 and missed the release threshold there.
>
> [Unrolled histogram code](../python/benchmarks/rust-study/literal-stream-challenge/control.rs#L31) · [Timings](../python/benchmarks/rust-study/literal-stream-challenge/results/summary.csv) · [Green-taxi timings](../python/benchmarks/green-taxi-transfer/explicit-rust/results/summary.csv) · [Linux x86-64 timings](../python/benchmarks/linux-x86/summary.csv)
<!-- /performance-verdict -->

For a one-minute burst report, pickups at seconds `[59, 60, 61]` produce `[(2, 2), (3, 58)]` at width 60. Two clock alignments split these observations. The other 58 put all three in one bin. Each pair records the peak and the number of alignments with that peak. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

The runnable [reporting-boundary example](examples/reporting_boundary.rs) checks the one-minute Rust case above.

```rust
use rank_raster_profile::profile;

fn main() {
    assert_eq!(profile(&[0, 0, 1, 3], 3), vec![(2, 1), (3, 2)]);
}
```

### Install from GitHub

Add this Git dependency to your Cargo application. If `[dependencies]` already exists, copy the package line into it. Save the example above as `src/main.rs` and run `cargo run`. This immutable commit places the public Rust package from the v0.1.0 release tag at the repository root. Cargo resolves the canonical package directly. The original monorepo tag also has a frozen study manifest with the same package name. [Original versioned release and downloadable crate](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0)

```toml
[dependencies]
rank-raster-profile = { git = "https://github.com/xdlbx/algorithms.git", rev = "f7642b0ed4aa77bf6adc20df90fbb4bb1fc5e6df" }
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

An additional tag-bound test compares the published crate with a wide-integer physical-bin oracle on 7,128 small and near-overflow cases, then rejects a one-cell-short layout. [Proof and mutation check](../python/benchmarks/native-layout/)

Run the following command in either the extracted crate or the source checkout. The packaged tests cover exhaustive small inputs, duplicate timestamps, large widths and storage boundaries.

```sh
cargo test --offline --release
```

## Version and registry

Pin `rank-raster-profile-rust-v0.1.0` or the versioned ZIP. The measured release applies to 60-second bins on the NYC taxi workload. On Apple M1 Pro the packaged crate used 30.3% to 31.3% less median time in its first standalone comparison. Six additional hand-unrolled frequency histograms narrowed the advantage to 25.9% to 29.0%. The same code cleared the 60-second green-taxi transfer check and missed the Linux x86-64 rule. [Language release decisions](../README.md#version-and-installation) · [Installable-crate comparison](../python/benchmarks/rust-study/packaged-reattest/) · [Final Rust challengers](../python/benchmarks/rust-study/literal-stream-challenge/)
