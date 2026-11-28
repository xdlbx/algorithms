# Go sorting study

Five Go candidates sort unsigned keys in a caller-owned slice. Six controls use the same contract. The primary suite covers 44 family/size combinations with five measured seeds. A second panel covers 18 family/size combinations with nine measured seeds, including 16 combinations present in both panels. The generators and seed sets predate the Go ports. All 4,202 measured calls produced the complete expected output.

| Go candidate | Primary cells passing | Confirmation cells passing | Same family and size passing both |
|---|---:|---:|---|
| Exact Slot | 0/44 | 0/18 | 0/16 |
| One Spill | 0/44 | 0/18 | 0/16 |
| Twin Bucket | 1/44 | 0/18 | 0/16 |
| Any-Spacing Pair | 3/44 | 1/18 | 1/16 |
| Mean-Width Pair | 1/44 | 1/18 | 0/16 |

Only Any-Spacing passed both times on the same geometry. At 4,096 shuffled keys with one key in each translated width-five source cell and a deliberately constructed triple for the coarser predictor, primary and confirmation median time fractions were 0.7510 and 0.7589. Individual fractions ranged from 0.7074 to 0.8773 and from 0.3417 to 0.8046. Mean-Width was the fastest single alternative by median in both runs. Primary Twin Bucket passed two late collisions at 4,096. Mean-Width passed half-shift at 262,144 in primary and time in seconds at 4,096 in confirmation. Neither repeated on a matched family/size. Full result rows include uniform keys, skew, ordered inputs and real timestamps and voltages. [All cells](comparisons.csv) · [Decision table](decision.csv) · [Primary raw](timings.csv) · [Confirmation raw](confirmation-timings.csv)

A follow-up tested a bounded presence bitmap with duplicate validation and fallback. At 4,096 keys it beat Any-Spacing on all 24 independently generated fixtures across two twelve-seed panels, taking median fractions 0.448 and 0.461 of the candidate time. It also won all 24 cases at 65,536. The original width-five fixture spans about 5n integers, while its compressed counting control permits 4n entries. The stronger comparison overturns the original panel’s only repeated signal. All seven Go ports remain research implementations. [Independent bitmap check](independent-bitmap-check.csv)

![Go primary ratios](go-sorting-primary.png)
![Go confirmation ratios](go-sorting-confirmation.png)

## Controls and decision rule

The study imports each public Go module into a separate consumer. Controls comprise Go's standard `slices.Sort`, an ordered-input prescan followed by `slices.Sort` when needed, stable `slices.SortStableFunc`, byte-wise LSD radix with uniform digits skipped, compressed counting that removes shared trailing zero difference bits and caps counts at 4n entries, and a high-bits bucket histogram/scatter with locally sorted buckets. The controls are transparent implementations in this study. All methods include their own allocations and fallback work.

Each measured fixture uses a fresh slice copy for every method. Copying, hashing, decoding and full output comparison occur outside the timer. Warm-up seed zero precedes measurement. Case order within a seed and method order within a case use a reproducible Go PRNG. Per-host process lock, shared Apple M1 Pro, ten logical CPUs, 16 GiB, macOS 15.7.7 and Go 1.27.4. Single timed call per sorting observation, ordinary Go GC, no affinity or isolation from desktop activity. The largest timed sort has 262,144 keys. Million-key sorting is a separate correctness check.

For each seed, divide the candidate elapsed time by the fastest elapsed time of **all other** eligible methods, including all four sibling candidates. A material cell requires a nonfallback placement on every seed, every fraction strictly below one, and a median fraction at most 0.90. Mensuration uses exact rational arithmetic before rounding. The fastest median alternative and fastest median noncandidate alternative are also recorded. This is an exploratory, single-machine screen with multiple cells, without a significance or false-discovery claim.

## Correctness and testing

The portable corpus checks each Go public function against a separate eight-pass integer radix reference, cross-checked by Python's built-in ordering. The route oracle counts fitted-bin occupations on the sorted reference. It checks every output element and the returned route on 12,626 inputs and 12,304,134 keys per algorithm, including six 1,048,576-key inputs. Cases include extrema, duplicates, sorted/reversed/organ pipe, power-of-two boundaries, stratified and collision inputs, real UCI readings, and seeded random keys. Expected binary SHA-256 is `f43a420c9688b43b0f1e1a1f22f8840447eb81fa67837d6fbcf82d124ebce478`. Each leaf also checks all 19,531 sequences of lengths zero through six over a five-key alphabet with an independent insertion-sort oracle. All seven public Go modules have executable examples, deterministic tests, randomized fuzzing, static checks and race-detector results. The uncovered sorting statements belong to allocation guards at impractical slice sizes. [Corpus results](corpus-checks.csv) · [Seven-module validation](validation.csv)

## Replay

From the repository root, using Go 1.22+, Python 3.10+, and a POSIX host for the shared lock, execute the following. Keep the binary and regenerated results under a scratch directory.

```sh
repo=$(pwd)
study="$repo/sorting/exact-slot-sort/go/study"
base="$repo/sorting/exact-slot-sort/python/benchmarks"
run=$(mktemp -d)
(cd "$study" && go test -count=1 ./... && go build -o "$run/sort-study" .)
python3 "$base/fixtures/generate.py"
python3 "$study/make-confirmation-fixtures.py" "$repo" "$run/confirmation"
cmp "$study/confirmation-manifest.csv" "$run/confirmation/manifest.csv"
python3 "$base/with_timing_lock.py" "$run/sort-study" panel "$base/fixtures/generated/manifest.csv" > "$run/primary.csv"
python3 "$base/with_timing_lock.py" "$run/sort-study" panel "$run/confirmation/manifest.csv" > "$run/confirmation.csv"
python3 "$study/make-correctness-corpus.py" "$repo" "$run/corpus"
"$run/sort-study" corpus "$run/corpus/corpus.bin" > "$run/corpus-checks.csv"
cmp "$study/corpus-checks.csv" "$run/corpus-checks.csv"
```

Run `python3 "$study/summarize.py"` to rebuild the decision and comparisons CSVs from the retained raw data for both subjects. To rebuild figures, run `python3 "$study/plot.py"` with Matplotlib 3.10.8 installed. Source fixtures for the two UCI channels credit and link their original dataset. [Trace provenance](../../python/benchmarks/fixtures/source/README.md) · [Interval study](../../../../intervals/anchor-mask-counter/go/study/README.md)
