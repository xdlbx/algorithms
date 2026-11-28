# Algorithms source collection

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

This source distribution contains the Algorithms project's original unsigned integer sorting and interval-profile implementations, local build descriptions, selected tests and Lean proofs. The [dedication](NOTICE.txt) and [full terms](LICENSE) apply to the included project material. Every language folder contains a standalone guide.

| Algorithm | Source languages |
|---|---|
| [Exact Slot Sort](sorting/exact-slot-sort/) | C++, C#, Go, Java, Python, Ruby, Rust |
| [One Spill Sort](sorting/one-spill-sort/) | C++, Go, Java, Python, Ruby, Rust |
| [Twin Bucket Sort](sorting/twin-bucket-sort/) | C++, Go, Java, Python, Ruby, Rust |
| [Any Spacing Pair Sort](sorting/any-spacing-pair-sort/) | C++, Go, Java, Python, Ruby, Rust |
| [Mean Width Pair Sort](sorting/mean-width-pair-sort/) | C++, Go, Java, JavaScript, Python, Ruby, Rust, Swift |
| [Phase Window Counter](intervals/phase-window-counter/) | Go, Java, Python, Ruby, Rust |
| [Anchor Mask Counter](intervals/anchor-mask-counter/) | Go, Java, Python, Ruby, Rust |
| [Cadence Fold Counter](intervals/cadence-fold-counter/) | C++, Go, Java, Python, Ruby, Rust |
| [Peak Pair Profile](intervals/peak-pair-profile/) | C++, Go, Java, Python, Ruby, Rust |
| [Rank Raster Profile](intervals/rank-raster-profile/) | C++, Java, Python, Ruby, Rust |

The five sorters accept unsigned 64-bit keys and produce ascending order. The interval algorithms accept sorted unsigned ticks. The three counters return the number of legal grid phases for a positive bin width and capacity. The two profiles return the sparse histogram of maximum bin occupancy across grid phases for a positive width. Check each language's public declarations for argument types, in-place behavior and return values.

To check a canonical proof, run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AlgorithmName.lean` from its algorithm directory, substituting the local filename. The additional RollingWindow.lean file is included beside RankRasterProfile.lean. To check the extracted archive's member digests on a POSIX system, run `shasum -a 256 -c SHA256SUMS` from this directory.

The full repository also dedicates the project’s original research papers under CC0, and supplies the papers, measurements, historical studies and source-specific notices for independently licensed materials. [Full algorithm catalog](https://github.com/xdlbx/algorithms)
