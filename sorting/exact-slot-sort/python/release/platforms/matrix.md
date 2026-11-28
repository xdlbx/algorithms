# Native source correctness by platform

Across 60 implementations on six standard GitHub-hosted runners, the 360 outcomes were **360 passed**, **0 failed**, **0 unavailable**, **0 partial**. Each cell covers the source suite named in the detailed CSV. These runs measure correctness and toolchain availability. [All cells, counts and limitations](cells.csv) · [Rust and Python run 46175614531, attempt 1](https://github.com/xdlbx/algorithms/actions/runs/46175614531/attempts/1) · [Other seven languages run 46177048542, attempt 1](https://github.com/xdlbx/algorithms/actions/runs/46177048542/attempts/1)

A pass means the declared source suite completed on a matching native runner. A partial result records a successful command with a test skipped inside it. Unavailable means the runner lacked a usable native toolchain or necessary test prerequisite. Failed means an actual source check or worker prerequisite errored. The CSV preserves the reason and recorded scope for each cell. One test function can exercise thousands of inputs.

The pure CPython Mean Width suite excludes its separate native-loader module. Rank Raster's pure CPython suite reports its optional shared-library test as a named skip. Its pure Ruby suite also excludes the optional binding. C# uses the public offline source consumer and an exhaustive unsigned corpus. The run did not exercise NuGet installation or the separate xUnit project. These explicitly scoped suites retain a pass when their declared checks complete. [Rust and Python receipts](rust-python.json) · [Other language receipts](other.json)

## Anchor Mask Counter

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Any Spacing Pair Sort

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Cadence Fold Counter

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Exact Slot Sort

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| C# | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Mean Width Pair Sort

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| JavaScript | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |
| Swift | Pass | Pass | Pass | Pass | Pass | Pass |

## One Spill Sort

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Peak Pair Profile

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Phase Window Counter

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Rank Raster Profile

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Twin Bucket Sort

| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |
|---|---|---|---|---|---|---|
| C++ | Pass | Pass | Pass | Pass | Pass | Pass |
| Go | Pass | Pass | Pass | Pass | Pass | Pass |
| Java | Pass | Pass | Pass | Pass | Pass | Pass |
| Python | Pass | Pass | Pass | Pass | Pass | Pass |
| Ruby | Pass | Pass | Pass | Pass | Pass | Pass |
| Rust | Pass | Pass | Pass | Pass | Pass | Pass |

## Reproduction

Run the following from the repository root with Python 3.11 or newer. The generator reads the ten eligibility manifests for the port inventory and verifies the pinned run IDs, attempts, revisions and receipt digests. It checks the native architecture, suite completion and completeness of all 360 cells. The matrix references the two final run attempts. Earlier attempts and separate release or performance studies have their own evidence and do not supply cells here.

```sh
p=sorting/exact-slot-sort/python/release/platforms
python3 "$p/matrix.py" --check
```

Use the same command without `--check` to regenerate both tables from the pinned public receipts. [Matrix generator](matrix.py)
