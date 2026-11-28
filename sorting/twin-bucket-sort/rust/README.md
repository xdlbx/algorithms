# Twin-Bucket Sort in Rust

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#twin-bucket-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Twin-Bucket Sort took **13.94 ms**. The fastest method tested was counting sort with the known key bound at **6.48 ms**. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/rust_ports.rs) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To restore playback order for per-frame audio peaks, `sort(&mut keys)` can handle several pairs caused by a clip offset. For 8-sample frames starting at 4, `[42, 14, 30, 10, 46, 24]` sorts to `[10, 14, 24, 30, 42, 46]` by ordering three pairs. [How a clip offset produces several pairs](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Twin-Bucket-Sort.pdf)

## Overview and API

Use a mutable u64 slice. The function writes the sorted words back into the slice and returns the selected route. A signed i64 can be encoded as (x as u64) ^ (1u64 << 63), and the inverse transform recovers the signed result.

## Source usage

From this language directory, save the example as `example.rs` in a temporary directory. Compile the standalone source and link that example against it.

```rust
use twin_bucket_sort::sort;

fn main() {
    let mut keys = [u64::MAX, 8, 0, 8];
    let _route = sort(&mut keys);
    assert_eq!(keys, [0, 8, 8, u64::MAX]);
}
```

```sh
out=$(mktemp -d)
rustc --edition=2021 --crate-name twin_bucket_sort --crate-type rlib src/lib.rs --out-dir "$out"
rustc --edition=2021 /path/to/example.rs --extern twin_bucket_sort="$out/libtwin_bucket_sort.rlib" -o "$out/example"
"$out/example"
```

### Install from GitHub

In a Cargo application, use the dependency section below. If the section already exists, copy the package line into it. The full Git revision pins the experiment-only source. Save the example above as `src/main.rs`, then run `cargo run`. Cargo fetches the repository and resolves the `twin-bucket-sort` package from `sorting/twin-bucket-sort/rust`.

```toml
[dependencies]
twin-bucket-sort = { git = "https://github.com/xdlbx/algorithms.git", rev = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb" }
```

## Local package usage

In a consumer project, add this crate by local path and put the same example in `src/main.rs`.

```sh
cargo add twin-bucket-sort --path /absolute/path/to/algorithms/sorting/twin-bucket-sort/rust
cargo run
```

The local package version is 0.1.0. Its [Cargo manifest](Cargo.toml) excludes research tables and fixture files from the package.

## Tests

Run the checks from this directory.

```sh
cargo test --locked
```

## Version and registry

This implementation is available from this repository for source use and local packaging. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.463x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Rust sorting benchmark](../../exact-slot-sort/rust/benchmarks/README.md) describes the workload, controls, timing protocol and results.
