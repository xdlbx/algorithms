# Exact Slot Sort .NET benchmark fixtures

The integer manifest identifies 16 timing inputs and two 10-million-key correctness inputs. Each file contains exactly `n` unsigned little-endian 64-bit integers without a header. The separate record manifest identifies four binary datasets with 100 bytes per record and a 10-byte unsigned lexicographic key. Both manifests contain SHA-256 digests for the complete input and the complete expected output. All binary paths are relative to the selected output directory. [Integer manifest](manifest.csv) · [Record manifest](records.csv) · [Study plan](../PLAN.md)

## Reproduce

Run the following from the repository root on macOS or Linux with Python 3.12+, Git, Bash, make, a C/C++20 toolchain, zlib and OpenMP. The Apple toolchain uses Homebrew libomp or an existing installation selected by `LIBOMP_PREFIX`. Linux defaults to GCC for the NASA reference. Set `CC` and `CXX` to select compilers. Keep at least 2 GB free in the scratch directory.

```sh
study=sorting/exact-slot-sort/csharp/benchmarks/fixtures
scratch=$(mktemp -d)
python3 "$study/prepare.py" --build "$scratch/build" --output "$scratch/fixtures"
python3 "$study/prepare.py" --output "$scratch/fixtures" --verify-only
```

The first command retrieves pinned sources, rebuilds and runs the upstream programs, regenerates every input and oracle, and compares seven evidence tables and 44 complete binary files with the published identities. To use local sources, append `--pbbs-checkout /path/to/pbbsbench --nas-archive /path/to/NPB3.4.4.tar.gz --gensort-archive /path/to/gensort-1.5.tar.gz`. The PBBS checkout must include its pinned ParlayLib submodule. The verification-only command requires only Python and the completed output directory. [Fixture builder](prepare.py)

## CMU Problem Based Benchmark Suite

The PBBS V2 maintainers specify uniform and exponential unsigned-key streams and an official small size of 10 million. We ran both `randomSeq -t int N file` and `exptSeq -t int N file` at that size and at a scaled size of one million. Their deterministic generators have a size-dependent key domain. The one-million generated inputs serve as discovery. Each confirmation fixture consists of zero-based positions 8,000,000 through 8,999,999 of its corresponding ten-million stream. These adapted windows cover disjoint positions from discovery and preserve the ten-million parent domain. They provide a test of transfer across positions and domain sizes. The two complete ten-million streams are correctness fixtures. Auxiliary payloads and competing size classes lie outside this integer panel. [PBBS ISORT specification](https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html) · [Pinned generators](https://github.com/cmuparlay/pbbsbench/tree/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/testData/sequenceData)

For each of the six files, the official serial radix driver wrote the expected text. The upstream checker independently stable-sorted the input, checked the declared type and length, and compared every position. Its exit status was zero for all six. The preparation compares each window's packed input with the corresponding bytes of its pinned parent and records hashes for the original and sorted textual sequences. The radix width is 20 bits for the standard one-million input and 24 bits for both the full ten-million input and its window. PBBS revision `3932578095bb73a2b5dbf8102ed5ebe3f5041b19` and ParlayLib revision `f8e38c71efc209ff60cf31bce3723e74d3730832` are MIT-licensed. [Six checker receipts](pbbs-checks.csv) · [Maintainers’ checker](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/bench/isortCheck.C) · [PBBS license](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/LICENSE) · [ParlayLib license](https://github.com/cmuparlay/parlaylib/blob/f8e38c71efc209ff60cf31bce3723e74d3730832/LICENSE)

## NASA Advanced Supercomputing Division

NAS Parallel Benchmarks 3.4.4 OpenMP Integer Sort classes S and W each completed ten iterations with one thread and successful official verification. A separately instrumented executable exported the exact array after NASA's per-iteration key changes and wrote its final sorted array. All 22 capture hashes matched the earlier pinned reference. For each of the 20 input arrays, an independent frequency count recovered the five strict ranks at NASA's designated keys and verified their original indices. Python sorted the four selected inputs from iterations 1 and 10, and both iteration-10 results also matched NASA's complete final output. Packed conversion widens each unsigned 32-bit value directly to 64 bits. Successive iterations share almost all keys. The subsequent .NET timing measures sorting these arrays in memory. NASA's score concerns its own reference kernel. [NASA benchmark description](https://www.nas.nasa.gov/software/npb.html) · [NASA source archive](https://www.nas.nasa.gov/assets/npb/NPB3.4.4.tar.gz) · [Capture instrumentation](../../../python/benchmarks/public-workloads/nas/prepare.py)

The official archive SHA-256 is `1ae219398e02a0a79ad51b7460fcffbf7b5df83a69d5d3d3a9dc2d8acf523549`. Its IS source permits use, copying, distribution and modification and asks derived works to reference NAS Parallel Benchmarks 3.4. The replay keeps unmodified reference transcripts in `build/nas/evidence/official-S.txt` and `official-W.txt`. [Capture digests](nas-captures.csv) · [All 100 expected rank probes](nas-ranks.csv) · [Independent verification](nas-checks.csv)

## Ordinal Technology Sort Benchmark records

Chris Nyberg's gensort 1.5 produced uniform and skewed binary data at starting positions 4,296,015,872 and 281,474,977,759,232. Each file contains 65,536 consecutive complete records. Within each distribution the positions are disjoint from one another and from the earlier study. The two distributions intentionally use the same offsets. Python's stable sort used the first ten unsigned bytes and retained the complete record. A separate pass compared the complete input/output record multisets and key order. Upstream valsort accepted all four expected outputs and reproduced the generator's additive CRC for each. No fixture contained two equal full keys. A stable ordering claim for ties therefore also needs separate deliberate tie cases. [Generator and validator documentation](https://www.ordinal.com/gensort.html) · [Previous input ranges](../../../python/benchmarks/public-workloads/sort-benchmark/observations.csv) · [Checks and CRCs](record-checks.csv)

The single-thread build uses the 1.5 source distribution under its bundled GPL terms, with SHA-256 `7f7573783d8298cef3dd4aa1db8225c914de1a0cfed283965ea20b69838a67ad`. The following commands illustrate validation of an actual sorted record file. Omit `-s` to generate uniform keys. Full-record validation includes bytes outside the key. The Sort Benchmark competition also requires file I/O in its timed scope. [Source archive](https://www.ordinal.com/try.cgi/gensort-1.5.tar.gz) · [Competition rules](https://sortbenchmark.org/)

```sh
tools="$scratch/build/gensort/gensort-1.5"
"$tools/gensort" -s -c -b4296015872 65536 "$scratch/skewed.input"
"$tools/valsort" "$scratch/fixtures/records/gensort-skewed-4296015872.sorted.bin"
```

## Constructed mechanism checks

The two fixed seeds, 1729 and 65537, each produce four 65,536-key inputs. The generator resets SplitMix64 for each family. Its Fisher–Yates shuffle uses rejection sampling. All input and oracle hashes appear in the integer manifest.

| Family | Construction | Expected behavior on these seeds |
|---|---|---|
| Aligned jitter | One unsigned key per aligned width-64 slot starting at 2⁶³, with the low and high endpoints fixed, then shuffled | All placements succeed |
| Late duplicate | Remove the middle slot from that grid, shuffle the other keys, append a second copy of the one-third slot's key | The last insertion hits the occupied slot |
| Full-width random | Draw 65,536 successive 64-bit SplitMix64 outputs | The endpoint count triggers fallback |
| Exact progression | Shuffle 65,536 consecutive integers starting at 2⁶³ | All placements succeed |

Python's independent numerical sort produced the complete expected output for each fixture. A separate computation of the dyadic slots verified the source route, including the position of the late collision. [Deterministic construction](synthetic.py)
