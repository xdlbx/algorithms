# Native platform checks for the Rank Raster Profile releases

Both original v0.1.0 release archives passed on **six native GitHub-hosted machines** on November 28, 2026. Each job built both packages, ran their shipped tests, checked the target architecture of the compiled executables and compared 127 complete profiles per language against a brute-force oracle. Across six machines that gives 1,524 downstream package checks. These jobs measured correctness. The release papers identify the machines and workloads with verified speed gains. [Public Actions run](https://github.com/xdlbx/algorithms/actions/runs/46174619989) · [Six validated job receipts](receipts.json)

| Runner | Architecture | C++ profiles | Rust profiles |
|---|---|---:|---:|
| ubuntu-24.04 | X64 | 127 | 127 |
| ubuntu-24.04-arm | ARM64 | 127 | 127 |
| windows-2025 | X64 | 127 | 127 |
| windows-11-arm | ARM64 | 127 | 127 |
| macos-15-intel | X64 | 127 | 127 |
| macos-15 | ARM64 | 127 | 127 |

Each job downloads both public v0.1.0 release ZIPs, checks their pinned SHA-256 and every bundled ledger entry, and installs the header archive or dependency-free crate into a temporary directory. Each language runs its packaged test suite and a separate downstream consumer. The consumers return complete sparse occupancy histograms for 127 deterministic input/width pairs, including empty input, repeated ticks, dense and sparse coordinates, and unsigned extrema. A Python oracle enumerates every grid phase for the small widths. The empty-input case at the maximum width has its exact answer by definition. This study checks correctness and native execution. The original release's workload-specific performance results are in the [algorithm paper](../../../Rank-Raster-Profile.pdf) and [release decisions](../../../README.md#version-and-installation).

| OS | Standard x64 runner | Standard Arm64 runner | Expected executable |
|---|---|---|---|
| Linux | `ubuntu-24.04` | `ubuntu-24.04-arm` | ELF64 |
| Windows | `windows-2025` | `windows-11-arm` | PE |
| macOS | `macos-15-intel` | `macos-15` | thin Mach-O 64 |

The live workflow runs on relevant pushes to `main` and can be dispatched manually. All six labels are standard GitHub-hosted public runners. It uses read-only permissions, a pinned checkout action and no persistent credentials. Each cell emits a JSON receipt to its public job log and step summary. [Live workflow](../../../../../.github/workflows/rank-raster-platforms.yml) · [Public runs](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Amain) · [Historical workflow](workflow.yml)

The Rank Raster releases predate GitHub's immutable-release setting. The live check compares both annotated tag objects and their commit with the original pins, then checks both downloaded archive digests before extracting the packages. GitHub applies immutable-release protection to future releases when enabled. [Pinned tags and archive hashes](check.py) · [GitHub's release protection](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes)

## Native architecture evidence

The runner compares the Actions runner architecture with the operating-system architecture. On Windows it queries `IsWow64Process2` for the native machine; on macOS it rejects a Rosetta-translated Python process. It builds with the native platform C++ compiler and a Rust compiler hosted on the complete target triple. If the stable Rust toolchain for the runner's native triple is absent, rustup installs that host toolchain in the job. Windows selects the host-native MSVC tool directory, verifies the compiler's PE machine type and loads its matching SDK environment. The driver reads each consumer executable's ELF, PE or Mach-O machine field before running it and compares that with both the runner and the compiler-target constant emitted by the program. An architecture mismatch fails the job. [Driver](check.py) · [C++ consumer](consumer.cpp) · [Rust consumer](consumer.rs) · [Microsoft native machine probe](https://learn.microsoft.com/en-us/windows/win32/api/wow64apiset/nf-wow64apiset-iswow64process2)

## Repeat the live check

From the repository root, dispatch the workflow on `main` and substitute the completed run's numeric ID. The collector checks that each of the six receipts comes from the same attempt and commit and names the pinned releases. [Receipt collector](collect.py)

```sh
path=intervals/rank-raster-profile/python/benchmarks/platforms
gh workflow run rank-raster-platforms.yml -R xdlbx/algorithms --ref main
gh run list -R xdlbx/algorithms --branch main --workflow rank-raster-platforms.yml
gh run view "$run_id" -R xdlbx/algorithms --log | python3 "$path/collect.py" > receipts.json
```

A native host with Python 3.9+, an appropriate C++20 compiler and rustup can run `python3 "$path/check.py"` directly. On Windows use Python 3.9+ with an installed native MSVC toolset. To verify only the packaging, use `python3 "$path/check.py" --verify-packages-only`. Both commands accept an optional `--assets DIRECTORY` containing the two original outer ZIPs. [Published C++ archive](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0) · [Published Rust archive](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0)
