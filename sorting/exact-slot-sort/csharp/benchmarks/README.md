# Exact Slot Sort on .NET

Exact Slot Sort won **11 of 12 comparisons on constructed jittered slots** and **0 of 72 on public inputs**. Native AOT preserved the advantage on the constructed family. The full algorithm selected its fallback on every public input, including both uniform PBBS cases chosen for the release decision. One Apple M1 Pro supplied two fresh workers per runtime. These counts describe repeated comparisons on fixed inputs, with 12 different public inputs and eight constructed inputs.

[![Exact Slot Sort compared with the fastest independent method on three .NET runtimes, with the range across workers and inputs](comparison.svg)](results/pairs.csv)

## Primary comparison

Each cell contains one million uniformly generated PBBS keys. The discovery input used the one-million-key generator. Confirmation used positions 8,000,000 through 8,999,999 of a separate ten-million-key stream with a wider domain. Elapsed milliseconds are the median of three whole-sort batch means. A release requires a ratio of 0.90 or less and a win in every round for all four cells.

| .NET 10 JIT input | Worker | Route | Candidate | Fastest independent control | Candidate/control |
|---|---|---|---:|---|---:|
| Scaled PBBS | A | Collision fallback | 61.51 ms | 11-bit radix, 4.39 ms | 14.03× |
| Scaled PBBS | B | Collision fallback | 59.83 ms | 11-bit radix, 4.32 ms | 13.84× |
| Held-out window | A | Range fallback | 58.74 ms | Native PBBS serial radix, 5.76 ms | 10.20× |
| Held-out window | B | Range fallback | 60.66 ms | Native PBBS parallel radix on one worker, 5.75 ms | 10.55× |

The package won **0 of 12 individual primary rounds**. C# remains a research implementation. On shuffled exact progressions the candidate placed every key successfully yet lost all 12 comparisons. Counting, bitmap or progression-specific controls can exploit that structure too. [All primary ratios, controls and exact fractions](results/primary.csv) · [Every method and paired comparison](results/)

## What was measured

The same locally installed NuGet library ran on .NET 10.0.15 and .NET 11.0.0 under the JIT. A .NET 10 Native AOT consumer ran the same source as native arm64 machine code. Each invocation included the entire public call, allocations, probes, collision recovery, and any native handoff and writeback. The driver cloned inputs before the call and checked every result after it. Managed-allocation counts exclude native allocations. Each fresh worker had three randomized rounds after warming on separate data. [Design and decision rule](PLAN.md) · [Runtime, startup and allocation measurements](results/) · [Toolchain and artifact identities](toolchains.json)

- **Unsigned keys.** The candidate faced thirteen independent methods plus the earlier One-Spill Sort. Controls included both platform sorts, two radix widths, bounded counting, ordinary and GCD-compressed bitmaps, verified progression, native libc++, Highway VQSort and two upstream CMU PBBS radix implementations. The validation also exercised both complete official ten-million-key streams on every method and runtime.
- **Public records.** Four gensort datasets paired uniform and skewed 100-byte records with disjoint ranges. All eight methods retained every payload byte and ordered by the complete ten-byte key. Upstream valsort accepted all 24 replays of the candidate's actual first output. Deliberate tie cases tested stability separately.
- **NASA and constructed inputs.** The four NASA IS inputs replay classes S and W at iterations 1 and 10, with full sorting and designated rank checks. The eight constructed inputs exercise aligned jitter, exact progressions, full-width keys, and a collision on the final insertion. NASA's successive iterations share most keys. Sorting generated records in RAM measures a different operation from the disk-based competition. [Sources, generation commands and validators](fixtures/)

Across all modes the study checked **5,419 timed calls in 4,896 batches**, plus **90 complete 10-million-key results**. Every batch met the timing-resolution rule. The Lean proof covers the integer algorithm. C# array mutation, record handling and runtime behavior have executable tests. [Raw observations and validator receipts](raw/) · [Decision](results/decision.json) · [C# API tests](../tests/VALIDATION.md) · [Lean proof](../../ExactSlotSort.lean)

## Reproduce

Rebuild the official inputs, installed package, independent comparators and Native AOT driver with the [build guide](BUILD.md). The [preregistered plan](https://github.com/xdlbx/algorithms/commit/aced7b283cc5da029106282545d5edf40e07478d) and [frozen sources](https://github.com/xdlbx/algorithms/commit/ef9d450) predate the timed run. To audit the published results using Python 3.12 or later, run these commands from this directory.

~~~sh
out=$(mktemp -d)
python3 -B analyze.py --raw raw --out "$out"
diff -r results "$out"
python3 -B -m unittest discover -s analysis-tests
shasum -a 256 -c RESULTS.sha256
~~~

The C# port adds 428 respondents to the catalog's source-language coverage in the 2026 Stack Overflow survey. Source languages now overlap 13,401 of the 14,099 respondents who answered the language grid. The result measures software availability across that survey sample. [Respondent-level method and deduplicated counts](../../python/release/language-roster/) · [Full study paper](../../Exact-Slot-Sort.pdf)
