# CC0 algorithm source download

The source collection covers two kinds of work. An example for sorting is putting byte offsets from parallel file comparisons back into file order. An example for interval analysis is checking whether a busiest-minute alert would change if you shifted the clock boundary over the same event times. The research guides walk through the inputs and the answers. [File-offset example](../../../../../sorting/exact-slot-sort/#what-problem-does-this-solve) · [Clock-boundary example](../../../../../intervals/rank-raster-profile/#what-problem-does-this-solve)

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

[Download the source ZIP](algorithms-cc0-source.zip) · [SHA-256](algorithms-cc0-source.zip.sha256) · [Reviewed source list](files.txt) · [CC0 1.0 Universal](../../../../../LICENSE)

The archive contains the project's original source for **10 algorithms, 60 language ports and nine languages**, plus their build descriptions, selected tests, ten canonical Lean proofs and one supplemental Lean proof. It preserves the original repository bytes of each selected implementation, test, proof and build file. The project dedicates these materials to the public domain under CC0 1.0 Universal, including its fallback license where applicable. Attribution is optional. The ZIP includes the repository's exact `LICENSE` and a standalone `NOTICE.txt`. CC0 leaves patent and trademark rights outside its scope. [CC0 terms](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en)

| Algorithm | Ports | Languages |
|---|---:|---|
| Exact Slot Sort | 7 | C++, C#, Go, Java, Python, Ruby, Rust |
| One Spill Sort, Twin Bucket Sort, Any Spacing Pair Sort | 6 each | C++, Go, Java, Python, Ruby, Rust |
| Mean Width Pair Sort | 8 | C++, Go, Java, JavaScript, Python, Ruby, Rust, Swift |
| Phase Window Counter and Anchor Mask Counter | 5 each | Go, Java, Python, Ruby, Rust |
| Cadence Fold Counter and Peak Pair Profile | 6 each | C++, Go, Java, Python, Ruby, Rust |
| Rank Raster Profile | 5 | C++, Java, Python, Ruby, Rust |

The inventory covers the ten completed multi-language studies. The project also dedicates its [queue ranker](../../../../../prioritization/research-queue/) and [set-intersection pilot](../../../../../sets/bracket-count/) under the same repository license.

## What the ZIP includes

Each port has its original public entry point, implementation dependencies, normal local package or build manifest, and a standalone language guide. The source includes the two project-authored shared-library ABIs and their public Python and Ruby wrappers. Rank Raster Profile's optional packed CRuby gem also needs the original extension and the three dynamic symbols its constructor resolves. The archive includes the gem's builder, consumer test, C extension and C++ control translation unit for that reason. The library can be compiled from a fresh extraction. The bounds and unsigned-key contracts remain those of the individual ports.

The 11 Lean sources import the Lean standard library. The proofs record mathematical correctness within that model. Runtimes, standard libraries and separately installed build and test dependencies are outside the archive. The selected source can reference these tools and libraries under their own terms.

The full repository also dedicates its original papers under CC0. Their PDFs, historical release bundles, competitor implementations, vendored third-party code, external benchmark software, public datasets, transformed observations, empirical results and survey exports are outside this source download. Source-linked rights notices for external material travel with the full studies. [Full repository and research papers](https://github.com/xdlbx/algorithms)

## File mapping and checks

Each non-comment line in `files.txt` contains a reviewed SHA-256, an archive path, and an optional repository source path, separated by two spaces. An omitted source path means the archive and repository paths match. The archive mirrors the category and algorithm directories. The following mappings are intentional.

- `SOURCE-GUIDE.md` becomes the archive's root `README.md`. Each of the 60 language directories receives the corresponding original standalone guide from `guides/` as its local `README.md`. The packed Ruby gem also gets its own standalone guide. These guides give source and package instructions that work without the omitted research tree.
- The original supplemental `RollingWindow.lean` appears beside `RankRasterProfile.lean`. The two files are individually usable with Lean 4.36.0.
- The archive carries the exact input manifest as `SOURCE-FILES.txt` and its own member ledger as `SHA256SUMS`. The ledger covers every other member, including the root legal text. The adjacent outer checksum covers the whole ZIP.

From a checkout, run the following verification or rebuild into a separate empty output directory. Python 3.9+ and its standard library suffice.

```sh
bundle=sorting/exact-slot-sort/python/release/cc0
python3 "$bundle/build.py"
python3 "$bundle/test_build.py"
tmp=$(mktemp -d)
python3 "$bundle/build.py" --build --out "$tmp"
cmp "$tmp/algorithms-cc0-source.zip" "$bundle/algorithms-cc0-source.zip"
```

The builder reads only explicit entries, validates the approved byte digest of every source and checks each port's core files, manifest and guide. It rejects symlinks along source paths, invalid or duplicate archive paths, missing or extra members, and altered content. Fixed regular-file attributes, sorted names, the ZIP epoch, and stored file bytes give a deterministic archive independent of compression-library version. A new source file stays outside the archive until its exact path and bytes enter the reviewed list.

To check a downloaded ZIP and its checksum file from the same directory, run `shasum -a 256 -c algorithms-cc0-source.zip.sha256`. After extraction, run `shasum -a 256 -c SHA256SUMS` and follow `README.md`. A trusted outer checksum authenticates the member ledger.

## Validation from an extracted copy

On Apple Silicon, all ten Python modules ran a public API check and built wheels, all ten Ruby libraries loaded and built gems, and all ten Java classes compiled under `--release 17`. All ten Rust libraries passed `cargo check --locked --lib`, all nine Go modules built, and the eight C++ public-header test programs passed compiler syntax checks. The JavaScript test suite passed, Swift compiled the library and test executable, and the .NET 10 SDK packed the C# source into a local NuGet package.

Both shared C ABIs compiled and passed their native CTest checks. Rank Raster Profile's C++ and Rust package tests ran successfully. The separate packed Ruby gem built and installed in an isolated gem home. With Fiddle 1.1.8 installed there, its three native entry points matched the physical-bin oracle on arrays and frozen strings, including fallback. All eleven Lean source files passed Lean 4.36.0 with warnings treated as errors. These checks cover source usability and correctness contracts; benchmark evidence is available separately in the full repository. [Archive verifier tests](test_build.py)
