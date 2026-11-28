# Independent language releases

Each qualified algorithm and language has an independent version, annotated source tag and offline ZIP. For example, the Java tag and ZIP stem for Anchor Mask Counter 0.1.1 are both `anchor-mask-counter-java-v0.1.1`. Use the exact language folder token from the audit, including `cpp` for C++. A project with an empty qualification list produces zero releases. The tools inspect existing Git refs and build local files.

## Select packages

Every algorithm requires `python/paper/eligibility.json`, containing a list such as `{"qualified":["java","rust"]}`. The verifier rejects duplicates, unknown language names, absent language directories and missing manifests. Other audit fields can document the evidence behind each decision. Language source directories may remain available for research independently of eligibility. Versions come from the qualified language's own `pyproject.toml`, gemspec, `Cargo.toml`, Maven POM or `cpp/VERSION.txt`.

Run with Python 3.11+ from the repository root:

```sh
tools=sorting/exact-slot-sort/python/release
python3 "$tools/verify_release.py"
python3 "$tools/verify_release.py" --algorithm anchor-mask-counter --language java --version 0.1.1
```

Without filters, the tools select all qualified releases. Repeat `--algorithm` to select multiple projects or `--language` to restrict the language set. An explicit algorithm/language request must qualify. A language-wide filter without an algorithm selects that language wherever qualified. All commands accept `--root PATH` to operate on another checkout.

## Build and validate

Build tools depend on the selected languages. Python requires pip and the setuptools/wheel build backend. Ruby requires RubyGems. Java uses JDK 17+ javac. Rust uses Cargo in offline mode with any optional benchmark dependencies already available to the package builder. C++ header packages need only Python to assemble. The scripts honor `GEM`, `CARGO` and `JAVAC` executable overrides.

```sh
python3 "$tools/build_bundles.py" --output /tmp/language-assets --packages /tmp/package-cache --rebuild
python3 "$tools/verify_release.py" --assets /tmp/language-assets --exact-assets --recompile-java
python3 "$tools/check_consumers.py" --assets /tmp/language-assets
```

Use a dedicated output directory. Each language archive contains one wheel, gem, JAR, crate or C++ headers ZIP under `packages/`, along with the paper, standalone Lean source, offline instructions and SHA-256 checksums. Qualified Python or Ruby Mean-Width packages additionally carry CMake/ABI sources and their own wrapper test. Their C++ headers serve as a dependency for the opted-in wrapper. The C++ header product places headers under `include/` and its guide and version at the package root.

The default verifier checks the selected packages' source identities and annotated tags when present. Passing `--assets` checks the ZIP allowlist, checksums, paper, proof, package contents/metadata and companion source files. Add `--exact-assets` to reject missing and stray ZIPs in a dedicated batch directory. Add `--recompile-java` to byte-compare JARs to fresh source builds with the same JDK. The builder caches each package under its individual tag and rejects stale inputs or changed cached products. Use `--rebuild` to refresh it.

The consumer check installs the wheel and gem in temporary locations, invokes a Java class through its JAR, runs a Cargo path-dependent consumer with an empty registry cache and compiles a C++20 consumer from extracted headers. It verifies outputs through public APIs, including unsigned-order duplicate cases for sorting and feasible/infeasible phase counts for interval counters. For either optional Mean-Width native wrapper it also builds the C/C++ library, runs CTest and executes the installed wrapper's fixture test. These checks require the matching language runtime/compiler. CMake 3.16+ and C/C++ compilers are needed for the wrapper checks. Ruby's loader requires Fiddle. `JAVA`, `RUBY`, `CXX` and `CMAKE` can select these tools.

## Build from release tags

```sh
python3 "$tools/build_bundles.py" --output /tmp/tagged-release --algorithm anchor-mask-counter --language java --require-tags
python3 "$tools/verify_release.py" --algorithm anchor-mask-counter --language java --assets /tmp/tagged-release --require-tags --exact-assets --recompile-java
```

The selected port must qualify in both the working tree and the tagged commit. When a tag exists, the package manifest, consumed source files, paper, proof and optional ABI sources must match it byte for byte for bundled assets. `--at-head` additionally requires the selected tags to name the current HEAD. Independently versioned release tags can validly identify different commits. Regenerate pre-tag assets after the annotated tag exists so the install guide records the revision. A release ZIP's outer SHA-256 can then be compared with the hosting service's upload digest.
