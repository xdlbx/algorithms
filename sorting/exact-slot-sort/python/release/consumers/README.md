# Installing from GitHub

Each of the 60 language guides includes a tested installation from the public repository. The two Rank Raster v0.1.0 packages are the releases. Source pins for the other 58 let readers reproduce the experiments. Check the workload and faster alternatives before choosing a dependency. [Which algorithm was fastest?](../alternatives.md) · [Released packages](../../../../../README.md#released-implementations)

| Language | Ports | How the example was checked |
|---|---:|---|
| Python | 10 | Installed the pinned Git subdirectory with pip, imported the installed module and checked its output. [Results](source-python-ruby-go.json) |
| Ruby | 10 | Used Bundler with a Git source and a gemspec glob. Loaded each public API separately and all ten together from one lockfile. [Results](source-python-ruby-go.json) |
| Go | 9 | Used `go get` on the subdirectory module at its source commit, kept checksum verification enabled, and ran individual and combined consumer programs. [Results](source-python-ruby-go.json) |
| Java | 10 | Compiled and ran each public API from an independent application with Maven and with Gradle. The fetched Java file matched the expected Git bytes in both builds. [Results](source-java.json) · [Run the checks](source-java.py) |
| C++ | 8 | Used CMake FetchContent, compiled and executed the guide example and verified the fetched headers. The released C++ example names the public tag. [Results](source-cpp-rust.csv) · [Run the checks](source-cpp-rust.py) |
| Rust | 10 | Resolved the crate through Cargo's Git support, inspected the manifest and source, and ran each public call. [Results](source-cpp-rust.csv) |
| JavaScript | 1 | Installed the pinned npm Git dependency and ran the example again after a clean `npm ci` with a separate cache. [Results](npm-swift-msbuild.json) |
| Swift | 1 | Built a SwiftPM consumer at a pinned Git revision and ran the public sort. [Results](npm-swift-msbuild.json) |
| C# | 1 | Fetched the pinned source with MSBuild, verified its SHA-256, compiled and ran the consumer, then confirmed that a modified file failed verification. [Results](npm-swift-msbuild.json) |

For npm and SwiftPM, dedicated Git commits expose the package manifest at the repository root. Cargo uses the same technique for the released Rank Raster crate because the full catalog tag also contains benchmark copies of the same crate name. The Rust package-root tree matches the published tag's package directory byte for byte. Its source has no package dependencies. The JavaScript and Swift trees match their canonical source subdirectories in the catalog. These are installable Git revisions. Registry publication is a separate step.

| Package root | Immutable Git commit | Canonical directory |
|---|---|---|
| Rust Rank Raster | [f7642b0](https://github.com/xdlbx/algorithms/tree/f7642b0ed4aa77bf6adc20df90fbb4bb1fc5e6df) | [Released Rust directory](https://github.com/xdlbx/algorithms/tree/rank-raster-profile-rust-v0.1.0/intervals/rank-raster-profile/rust) |
| JavaScript Mean-Width | [886c155](https://github.com/xdlbx/algorithms/tree/886c15524303ebfb2098e10849bb79419c48ded4) | [Catalog directory](https://github.com/xdlbx/algorithms/tree/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/mean-width-pair-sort/javascript) |
| Swift Mean-Width | [a845740](https://github.com/xdlbx/algorithms/tree/a845740c9ebdb1674d12765d3a55662a68993a95) | [Catalog directory](https://github.com/xdlbx/algorithms/tree/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/mean-width-pair-sort/swift) |
