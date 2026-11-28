# Private release verification and offline bundles

Each algorithm has its own semantic version and scoped annotated tag. For version 0.1.0, the tag for Exact Slot Sort is `exact-slot-sort-v0.1.0`. The other five use the corresponding folder slug. GitHub release ZIP names match their tags.

Run these commands from a repository checkout with Python 3.11 or later:

```sh
python3 sorting/exact-slot-sort/python/release/verify_release.py --version 0.1.0
python3 sorting/exact-slot-sort/python/release/verify_release.py --algorithm exact-slot-sort --require-tags --at-head
```

The first command accepts missing local tags while preparing a release. When a tag exists the verifier requires an annotated tag directly naming a commit, four matching package IDs and versions in the working tree, and the same manifest values at the tag. The second form requires the tag and checks its peeled commit against the checkout's HEAD. When needed, fetch the repository's tags before verification.

## Build assets

Install setuptools, wheel and pip in the build Python environment. A RubyGems executable, a working Cargo toolchain, and JDK 17+ tools must be available. From the repository root:

```sh
python3 sorting/exact-slot-sort/python/release/build_bundles.py --output /tmp/release-assets --packages /tmp/release-native-packages --rebuild
python3 sorting/exact-slot-sort/python/release/build_bundles.py --output /tmp/release-assets --packages /tmp/release-native-packages --require-tags
```

The first run stages fresh source files in temporary directories, builds the wheel, gem, crate and JAR, and stores hash-checked packages in the cache. Subsequent invocations recheck cached input and output digests, insert the current algorithm-specific PDF and self-contained Lean source, write offline usage instructions and SHA256SUMS, and verify every ZIP member. If package inputs change, run with `--rebuild` again. When tags are present the bundler also checks each packaged source, paper, and Lean file against the tag before assembling a release ZIP. Environment variables `GEM`, `CARGO`, `JAVAC` and `JAR` can select tools explicitly.

Every archive contains the four packages for that algorithm, its paper, proof, install README and checksums. Mean-Width Pair Sort additionally includes portable C ABI source, build files and tests for its optional native wrappers. The build and verification tools only read Git refs.

To build one independently versioned release, add `--algorithm <folder-name>` to the bundle command. Repeat the option to select several algorithms.
