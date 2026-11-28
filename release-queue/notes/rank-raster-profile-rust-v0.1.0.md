## Current qualification

Rank Raster Profile computes the distribution of maximum bin occupancy across every integer clock alignment for a sorted series of unsigned timestamps. This release qualifies at **60 seconds** on Apple M1 Pro with 32,768 yellow-taxi pickup events per date. The standalone Rust crate beat the fastest independent comparator on all 16 yellow-taxi dates in both workers. Against a new hand-unrolled histogram the four monthly worker medians used 25.9% to 29.0% less elapsed time. A 4,096-record green-taxi transfer showed 16.4% to 19.5% less time against the expanded control panel. The Linux x86-64 tests missed the release criterion. [Research paper](https://github.com/xdlbx/algorithms/blob/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/Rank-Raster-Profile.pdf) · [Performance data](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks)

## Install and verify

Download the attached ZIP and verify it against the SHA-256 below. Extract the inner .crate file and add its extracted directory as a Cargo path dependency. The crate builds and tests offline. The ZIP includes the versioned package with its tests, a Lean 4 proof, the paper and per-file checksums. [Install and run the package](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/rust/README.md) · [Hardware replication](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks/linux-x86) · [Green-taxi replication](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer)

Source pin `rank-raster-profile-rust-v0.1.0`  
Commit `8aef98de9e5f396d6568c4cc1c8ae87d23045a05`  
ZIP SHA-256 `998d7b9520b0bb2781a53206b56937dc7e92f6ec49e0d2071f7c6e4f611b62df`
