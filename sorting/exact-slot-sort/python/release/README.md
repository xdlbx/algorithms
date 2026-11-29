# Independent language releases

Each qualified algorithm and language has an independent version, annotated source tag and offline ZIP. The usual tag and ZIP stem is `<algorithm>-<language>-v<version>`. Use the exact language folder token from the audit, including `cpp` for C++. A project with an empty qualification list produces zero releases. The tools read existing Git refs and build local files. Go uses the module subdirectory tag described below.

The Cap and Select Python bundle carries a single source distribution. Install it with CPython 3.12 and a C++17 compiler. The release check compares the distribution's code with the immutable tag and builds and calls the native API from the extracted package. Native wheel checks record Linux, Windows and macOS installation and correctness separately from the Apple M1 Pro speed results.

Each algorithm and language guide puts its measured adoption verdict before any installation command. A slower implementation identifies a concrete faster method, its workload, the size of the difference and a link to the tested code. A mixed result records the cells that improved and the reason a release was withheld. These recommendations follow the strongest measured same-contract comparison. [Fastest measured alternatives](alternatives.md) · [Tested GitHub dependency instructions](consumers/)

## Native platform evidence

Apply the same platform review to existing and new studies. For each implementation, record the algorithm, language, API tested, operating system, native CPU architecture, runtime or compiler, source revision, executed tests, and result. Use the algorithm's own input contract and public workloads. A timestamp-interval query and an in-place sorter need different oracles. Record any unavailable toolchain or missing workload cell explicitly. [Catalog platform matrix](platforms/matrix.md) · [Tests of the original released packages](../../../../intervals/rank-raster-profile/python/benchmarks/platforms/)

Run correctness on the standard public Linux, Windows and macOS x64 and Arm64 runners where supported. For a speed claim on a new platform, repeat the applicable public performance benchmark there with its strongest native competitors, including the measured call boundary, fresh workers, discovery and confirmation. Retain hardware-specific results and update the paper, README and evidence tables after each replication. A passing native unit suite supplies portability evidence. Each published performance claim still names the workload, platform and runtime that met its threshold. [GitHub's standard public runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

## Public release lifecycle

After publishing, feature each qualified release in the root README's Released implementations section. Give every released language a visible version and its own release link, alongside the measured workload, platform and installation guide.

Every public release, annotated tag, and downloadable asset keeps its original version. When new evidence limits an earlier performance claim, update the algorithm README, paper, and eligibility record. Ship changed code under a fresh language-specific version. Build and verify the package from its tagged source, attach the checked ZIP to a draft, and publish the completed release. The repository's [release catalog](https://github.com/xdlbx/algorithms/releases) lists the published versions.

During private research, language releases could be withdrawn and later requalified under fresh versions. The [operations archive](https://github.com/xdlbx/algorithms/tree/release-operations) records those decisions. Previously withdrawn names stay retired.

### Independent packaging audit

Before publishing each language version, have a specialist who did not assemble the candidate review the exact tagged archive. Check the tag and the benchmarked build inputs, archive contents and checksums, a clean install and public API smoke test, native platform receipts, and the scope of the published speed claim. Record the reviewed revision, archive digest, findings, and how they were resolved in the release closeout. After a material fix, repeat the affected checks before publishing. Download the public asset and verify its digest against the reviewed candidate after publication. [Example release closeout](../../../../prioritization/research-queue/audits/2026-11-29-cap-and-select-release.md)

## Release evidence

Describe the decision the measured call supports. For example, a monitoring engineer can check whether the same burst of events crosses a threshold under different choices of minute boundary. Recorded pickup times exercise that computation at two densities. The published measurements cover the time to produce the peak distribution for the stated inputs and hardware. [Clock-boundary example](../../../../intervals/rank-raster-profile/#what-problem-does-this-solve)

An external public benchmark is required for every release. A qualifying algorithm must show reproducibly lower paired median elapsed time against the fastest applicable same-contract control on a named public workload. Every preregistered fixture group must favor the candidate in both discovery and independent confirmation. Any resolved improvement can qualify. Record the gain and its variability, upstream version, workload and complete output checks. Published benchmark rules govern official scores. A port replay reports its own API timings.

Retain original release decisions and their protocol-specific checks. Audit old raw results against the current rule separately. A newly eligible-looking result is grounds for a fresh preregistered test with current controls and independent inputs before approval. Preserve public versions and archives throughout. [Experiment decision rule](../../../../RESEARCH_QUEUE.md#six-hour-cycle)

When a new control or public benchmark overturns an earlier qualification, the current manifest and decision guide record the outcome. With zero eligible entries the unfiltered verifier, builder, and consumer check select zero packages for a new release. Previously published versions remain available. Language-only filters may also return zero. An explicitly requested algorithm-language pair must qualify. An exact-asset verification rejects any stale ZIP in an otherwise empty build directory.

A qualified entry must name its registered public protocol in `entries[language].public_evidence`, and the manifest must declare `"release_evidence": "public-workloads"`. For the recorded-events protocol, the evidence object identifies the input source, number of events, grid width and capacity, for example `{"protocol":"recorded-events-v1","source":"meter","n":256,"w":60,"c":1}`. This example identifies a query; it becomes eligible only if its raw observations pass.

The [offline evidence checker](public_evidence.py) verifies pinned source/sample digests, distinct calendar months for both arms, full count answers, the required method set, time resolution, six pairwise wins, exact median fractions, and a fresh-worker replay. Repeated timings of one fixed public input cannot establish an independent holdout. To add a new external benchmark for any algorithm family, implement a protocol adapter, register its identifier in `PROTOCOLS` and add verification tests. The adapter binds public input identities to an independently checked complete output, names all applicable controls, validates independent discovery and confirmation units, and feeds paired raw measurements through the common threshold check. [Verifier tests](test_public_evidence.py)

The Rank Raster protocol uses 16 complete daily timestamp samples from two NYC taxi months, four integer widths and two timing workers. It recomputes every phase's peak from the deposited input, checks program and measurement hashes, verifies the competitor inventories, and repeats the gate on the final package. Source-level variants of the rank-overwrite mechanism have a separate sensitivity panel. [Protocol verifier](rank_raster_evidence.py) · [Raw inputs and registered design](../../../../intervals/rank-raster-profile/python/benchmarks/corpus/) · [Release decisions and paper](../../../../intervals/rank-raster-profile/)

The Cap and Select gate checks the runtime, comparator and timing-harness sources against their benchmarked revision. It reconstructs the method order for each seeded worker and rejects duplicate timings across workers and benchmark arms, even when rows have been rearranged into the expected schedule. Run fresh, separate processes and retain their raw output and build details for the independent packaging audit. [Protocol verifier](cap_select_evidence.py) · [Mutation tests](test_cap_select_evidence.py)

## Select packages

Every algorithm requires `python/paper/eligibility.json`, containing a list such as `{"qualified":[]}` when no language meets the public evidence rule. The verifier rejects duplicates, unknown language names, absent language directories and missing manifests. Other audit fields can document the evidence behind each decision. Language source directories may remain available for research independently of eligibility. Versions come from the qualified language's own `pyproject.toml`, gemspec, `Cargo.toml`, Maven POM `cpp/VERSION.txt`, or `go/VERSION.txt` (`go/version.txt` is also accepted).

Run with Python 3.11+ from the repository root:

```sh
tools=sorting/exact-slot-sort/python/release
python3 "$tools/verify_release.py"
python3 "$tools/public_evidence.py" --root .
```

Without filters, the tools select all qualified releases. Repeat `--algorithm` to select multiple projects or `--language` to restrict the language set. An explicit algorithm/language request must qualify. A language-wide filter without an algorithm selects that language wherever qualified. All commands accept `--root PATH` to operate on another checkout.

## Build and validate

Build tools depend on the selected languages. Python requires pip and the setuptools/wheel build backend. Ruby requires RubyGems. Java uses JDK 17+ javac. Rust uses Cargo in offline mode with any optional benchmark dependencies already available to the package builder. C++ header packages need only Python to assemble. Go uses its local toolchain to parse go.mod and to run the offline tests. The scripts honor `GEM`, `CARGO`, `GO` and `JAVAC` executable overrides.

```sh
python3 "$tools/build_bundles.py" --output /tmp/language-assets --packages /tmp/package-cache --rebuild
python3 "$tools/verify_release.py" --assets /tmp/language-assets --exact-assets --recompile-java
python3 "$tools/check_consumers.py" --assets /tmp/language-assets
```

Use a dedicated output directory. Each language archive contains one wheel, gem, JAR, crate or source ZIP for C++ or Go under `packages/`, along with the paper, standalone Lean source, offline instructions and SHA-256 checksums. Qualified Python or Ruby Mean-Width packages additionally carry CMake/ABI sources and their own wrapper test. Their C++ headers serve as a dependency for the opted-in wrapper. The C++ header product places headers under `include/` and its guide and version at the package root.

The default verifier checks the selected packages' source identities and annotated tags when present. Passing `--assets` checks the ZIP allowlist, checksums, paper, proof, package contents/metadata and companion source files. Add `--exact-assets` to reject missing and stray ZIPs in a dedicated batch directory. Add `--recompile-java` to byte-compare JARs to fresh source builds with the same JDK. The builder caches each package under its individual tag and rejects stale inputs or changed cached products. Use `--rebuild` to refresh it.

The consumer check installs the wheel and gem in temporary locations, invokes a Java class through its JAR, runs a Cargo path-dependent consumer with an empty registry cache and compiles a C++20 consumer from extracted headers. It verifies outputs through public APIs, including unsigned-order duplicate cases for sorting and feasible/infeasible phase counts for interval counters. For either optional Mean-Width native wrapper it also builds the C/C++ library, runs CTest and executes the installed wrapper's fixture test. These checks require the matching language runtime/compiler. CMake 3.16+ and C/C++ compilers are needed for the wrapper checks. Ruby's loader requires Fiddle. `JAVA`, `RUBY`, `CXX` and `CMAKE` can select these tools.

## Build from release tags

```sh
python3 "$tools/build_bundles.py" --output /tmp/tagged-release --require-tags
python3 "$tools/verify_release.py" --assets /tmp/tagged-release --require-tags --exact-assets --recompile-java
```

The selected language and version must qualify in the current audit and at its annotated tag. By default the build, asset verification and consumer commands run the tagged release recipe in a temporary local clone of that revision. The paper, proof, source documentation, packages, archive guide and cache checks therefore come from that release even when later commits revise them. The original working tree stays in place. Select an older still-qualified version by working from its tag if the development version has advanced. When no tag exists, draft builds read the working source. Rebuild draft ZIPs after tagging so the guide records the revision.

Use `--at-head` for a strict current-checkout audit. It requires HEAD to match each selected tag and checks bundled file contents against that commit. Independently versioned release tags can point to different commits. The source must be a Git checkout with its annotated local tags available; fetch tags from the authorized remote when needed. A release ZIP's SHA-256 can be compared with the hosting service's upload digest.

The C++ archive includes the standalone differential test when the source supplies `test.cpp`. Rust crates preserve their integration tests under `tests/`. The offline consumer check builds a separate application, then compiles and runs the package's own tests.

## Go subdirectory modules

For a qualified module stored at `<category>/<slug>/go`, the Git tag is `<category>/<slug>/go/vX.Y.Z`, while the asset is a flat filename `<slug>-go-vX.Y.Z.zip`. The module directive must match `github.com/xdlbx/algorithms/<category>/<slug>/go`; for major versions 2 and later append `/vN` to the module path. The annotated tag keeps the physical subdirectory prefix. These conventions let the Go command resolve a semantic version for an individual module in a shared repository. [Go module paths and subdirectory version tags](https://go.dev/ref/mod#module-path)

The source ZIP contains the single root Go package, its tests, go.mod, version file, and root go.sum, README or license when present. Separate nested study modules stay outside this package. This ZIP is an offline source distribution. Once a qualifying Go module has a public tag, run `go get github.com/xdlbx/algorithms/<category>/<slug>/go@vX.Y.Z` from a consumer project.

For offline use, extract the inner ZIP locally and use the version-specific `require` and local `replace` commands in the outer archive's guide. The consumer check runs the module's tests and a separate importing program with module proxy access and checksum lookups disabled, an empty module cache, and workspace inheritance disabled. No Go proxy, registry or duplicate flat Git tag is required.
