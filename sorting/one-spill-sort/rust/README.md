# One-Spill Sort in Rust

[Algorithm guide](../README.md) · [Research paper](../One-Spill-Sort.pdf)

## Overview and API

Use a mutable u64 slice. The function writes the sorted words back into the slice and returns the selected route. A signed i64 can be encoded as (x as u64) ^ (1u64 << 63), and the inverse transform recovers the signed result.

## Source usage

From this language directory, save the example as `example.rs` in a temporary directory. Compile the standalone source and link that example against it.

```rust
use one_spill_sort::sort;

fn main() {
    let mut keys = [u64::MAX, 8, 0, 8];
    let _route = sort(&mut keys);
    assert_eq!(keys, [0, 8, 8, u64::MAX]);
}
```

```sh
out=$(mktemp -d)
rustc --edition=2021 --crate-name one_spill_sort --crate-type rlib src/lib.rs --out-dir "$out"
rustc --edition=2021 /path/to/example.rs --extern one_spill_sort="$out/libone_spill_sort.rlib" -o "$out/example"
"$out/example"
```

## Local package usage

In a consumer project, add this crate by local path and put the same example in `src/main.rs`.

```sh
cargo add one-spill-sort --path /absolute/path/to/algorithms/sorting/one-spill-sort/rust
cargo run
```

The local package version is 0.1.1. Its [Cargo manifest](Cargo.toml) excludes research tables and fixture files from the package.

## Tests

Run the checks from this directory.

```sh
cargo test --locked
```

## Version and registry

Version **0.1.1** has its own private [GitHub release](https://github.com/xdlbx/algorithms/releases/tag/one-spill-sort-rust-v0.1.1). Pin the annotated tag `one-spill-sort-rust-v0.1.1`. The release ZIP contains the offline package, usage instructions, proof, paper and checksums.

## Benchmarks

The [shared Rust sorting benchmark](../../exact-slot-sort/rust/benchmarks/README.md) describes the workload, controls, timing protocol and results.
