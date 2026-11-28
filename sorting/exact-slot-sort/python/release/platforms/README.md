# Native correctness tests across the catalog

All **360 declared source suites passed**. Each of 60 ports ran on genuine Linux, Windows and macOS machines on x64 and Arm64. Each cell identifies its exact suite and limitations. The public standard runners used in both workflows are free for this public repository. [Per-algorithm results](matrix.md) · [Machine-readable cells](cells.csv) · [GitHub runner billing](https://docs.github.com/en/actions/concepts/billing-and-usage)

Two independent workflows covered the catalog. The Rust and Python jobs checked 120 cells. Seven more languages added 240. These checks establish that the stated source entry points worked on the recorded platforms. Held-out comparisons with the best applicable alternative are required to qualify a speed claim. [Rust and Python jobs](https://github.com/xdlbx/algorithms/actions/runs/46175614531) · [Seven-language jobs](https://github.com/xdlbx/algorithms/actions/runs/46177048542) · [Speed comparisons](../alternatives.md)

### Seven-language workflow

Go ran each module's native test harness, C++ compiled and executed the published-header test, Java used JUnit, Ruby ran its source tests, JavaScript used the Node harness, Swift ran its exhaustive console suite and C# ran an offline exhaustive source consumer. The Windows x64 Swift worker also inspected the built executable's PE architecture and ran all 9,331 array cases. Tool versions, native-target evidence and test counts appear in the individual job records. [Workflow template](other-workflow.yml) · [Driver](other.py) · [Receipts](other.json)

### Rust and Python workflow

The catalog workflow exercises each of the five sorting and five interval algorithm libraries in its normal source-language test harness. Each of six public GitHub-hosted workers runs all ten Rust and all ten pure Python suites. Each worker emits its results only after its twenty suites finish. This is a correctness study. It records neither timings nor release eligibility.

| Runner image | Native architecture | Rust target |
|---|---|---|
| `ubuntu-24.04` | x86-64 | `x86_64-unknown-linux-gnu` |
| `ubuntu-24.04-arm` | ARM64 | `aarch64-unknown-linux-gnu` |
| `windows-2025` | x86-64 | `x86_64-pc-windows-msvc` |
| `windows-11-arm` | ARM64 | `aarch64-pc-windows-msvc` |
| `macos-15-intel` | x86-64 | `x86_64-apple-darwin` |
| `macos-15` | ARM64 | `aarch64-apple-darwin` |

**Source coverage.** The five sorting libraries are Exact Slot, One-Spill, Twin Bucket, Any-Spacing Pair and Mean-Width Pair. The five interval libraries are Phase Window, Anchor Mask, Cadence Fold, Peak Pair and Rank Raster. Every receipt identifies the manifest and tested source files for every port, plus the exact checkout, toolchains, and operating system. An identity covers the library modules, test modules and shared sorting-test helpers, with CRLF normalized to Git LF. The driver checks each file against its Git blob. The manifest and an ordered inventory of names and matching blob IDs are hashed independently with SHA-256.

**Rust.** All ten packages use their shipped `Cargo.lock`, default features, release optimization and an explicit native target. The runner first fetches Phase Window’s locked public dependency metadata and crates for the optional benchmark feature. All test invocations run offline. Separate `cargo test --locked --offline --release --target <target> --lib --tests` and `--doc` commands distinguish library/integration tests from doctests. The driver checks the build host, test-binary headers, file formats and the native MSVC linker on Windows. Reported counts are the observed Rust test functions, including separate ignored-test counts. An individual test can exercise thousands of inputs internally.

**Python.** Each port runs its shipped standard-library unittest suite in its own CPython process. The workflow installs CPython 3.13.17 for the exact architecture. The driver checks the process executable on Linux and Windows, the translated-process flag and available Mach-O slices on macOS, and the process/native-machine pair on Windows. Python's sorting ports share exhaustive checks of equality with the sorted input and dispatch route. The interval tests use their own physical grid oracles. This panel exercises the pure entry points. Mean-Width’s separate native-loader test module is excluded. Rank Raster’s one optional shared-library test is recorded as a named skip. An unexpected skip, empty suite, mismatched source, wrong architecture or failed test fails the job. The workflow builds from checked-out sources and does not certify wheel or crate installation.

**Run and collect.** The reference template goes at `.github/workflows/catalog-portability.yml` on the independent `research/catalog-portability` branch. It runs only on pushes to that branch of the public `xdlbx/algorithms` repository, has read-only repository permission, saves no credentials, and uses no Actions artifact or cache upload. Its non-cone sparse checkout includes each crate's manifest, lockfile, library/tests and build metadata, each Python package's root modules/manifest, the three shared sorting-test helpers, and these platform scripts. The worker needs no fixture or private service.

```sh
gh run view <run-id> --repo xdlbx/algorithms --log |
  python3 sorting/exact-slot-sort/python/release/platforms/collect.py \
    --run <run-id> --commit <full-workflow-commit> > catalog-portability.json
```

The collector rejects missing, duplicate, mixed or mismatched records. Individual test counts may differ when a port declares platform-specific tests. A local checkout with Git, native CPython 3.11+, rustup and the platform linker can run `python3 sorting/exact-slot-sort/python/release/platforms/check.py`. Set `PLATFORM_RUST_TOOLCHAIN` to the name of an installed native rustup toolchain if needed. A local run checks its own native host and produces an unstamped diagnostic record. The collector requires all six GitHub runner records from one run and attempt.
