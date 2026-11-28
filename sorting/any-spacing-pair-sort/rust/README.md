# Any-Spacing Pair Sort in Rust

[Algorithm guide](../README.md) · [Research paper](../Any-Spacing-Pair-Sort.pdf)

## Overview and API

Use a mutable u64 slice. The function writes the sorted words back into the slice and returns the selected route. A signed i64 can be encoded as (x as u64) ^ (1u64 << 63), and the inverse transform recovers the signed result.

## Source usage

From this language directory, save the example as `example.rs` in a temporary directory. Compile the standalone source and link that example against it.

```rust
use any_spacing_pair_sort::sort;

fn main() {
    let mut keys = [u64::MAX, 8, 0, 8];
    let _route = sort(&mut keys);
    assert_eq!(keys, [0, 8, 8, u64::MAX]);
}
```

```sh
out=$(mktemp -d)
rustc --edition=2021 --crate-name any_spacing_pair_sort --crate-type rlib src/lib.rs --out-dir "$out"
rustc --edition=2021 /path/to/example.rs --extern any_spacing_pair_sort="$out/libany_spacing_pair_sort.rlib" -o "$out/example"
"$out/example"
```

## Local package usage

In a consumer project, add this crate by local path and put the same example in `src/main.rs`.

```sh
cargo add any-spacing-pair-sort --path /absolute/path/to/algorithms/sorting/any-spacing-pair-sort/rust
cargo run
```

The local package version is 0.1.0. Its [Cargo manifest](Cargo.toml) excludes research tables and fixture files from the package.

## Tests

Run the checks from this directory.

```sh
cargo test --locked
```

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.461x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Rust sorting benchmark](../../exact-slot-sort/rust/benchmarks/README.md) describes the workload, controls, timing protocol and results.
