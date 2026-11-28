## Current qualification

Rank Raster Profile computes the distribution of maximum bin occupancy across every integer clock alignment for a sorted series of unsigned timestamps. This release qualifies at **300 seconds** on Apple M1 Pro with 32,768 yellow-taxi pickup events per date. The validated C++20 header beat the fastest independent comparator on all 16 yellow-taxi dates in both workers. Across the four month/worker groups it used 12.5% to 16.8% less median elapsed time. The lower-density green-taxi test and Linux x86-64 tests missed the release criterion. [Research paper](https://github.com/xdlbx/algorithms/blob/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/Rank-Raster-Profile.pdf) · [Performance data](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks)

## Install and verify

Download the attached ZIP and verify it against the SHA-256 below. Unzip the inner header package. Add its include directory to your C++20 compiler's search path and include `rank_raster_profile.hpp`. The ZIP includes the versioned package with its tests, a Lean 4 proof, the paper and per-file checksums. [Install and run the package](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/cpp/README.md) · [Hardware replication](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks/linux-x86) · [Green-taxi replication](https://github.com/xdlbx/algorithms/tree/8aef98de9e5f396d6568c4cc1c8ae87d23045a05/intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer)

Source pin `rank-raster-profile-cpp-v0.1.0`  
Commit `8aef98de9e5f396d6568c4cc1c8ae87d23045a05`  
ZIP SHA-256 `732a8e072c0fd6804c53f911cf0a444235fa36a011711c0af86cf484f054e9e5`
