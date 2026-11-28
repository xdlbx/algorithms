# Rust source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

From this directory, run `cargo build --lib --release` to build the library. Add the library to a separate Cargo application as a local path dependency. The package name comes from Cargo.toml and the Rust import name replaces hyphens with underscores. The public functions and their exact signatures are in `src/lib.rs`. Local source builds have no publication prerequisite.

Phase Window Counter's full-repository manifest also describes an optional benchmark target and its optional checksum dependency. Use the default library target in this source distribution. Cargo may consult its registry to resolve optional metadata if its cache is empty. Rank Raster Profile's library includes `src/fallback.rs`.
