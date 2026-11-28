# Go phase counting study

Anchor Mask and Phase Window count safe integer offsets on ascending uint64 coordinates. Both methods returned the expected number in every timed call. Neither reached a repeatable 10% reduction against the fastest same-contract alternative in any of the 28 primary or eight supplemental workload cells. The two panels have different workload families, so there is no independently seeded same-family confirmation for either counter in this study. [All cells](comparisons.csv) · [Decision table](decision.csv) · [Primary raw](primary.csv) · [Interior holes raw](interior-holes.csv)

On the 1,048,576-key early wrapping witness, Anchor took 1.746 ms by median and projected difference took 1.734 ms. Against the fastest permitted alternative on each seed, Anchor's median time fraction was 1.021. On the late wrapping witness at that size it took 2.008 ms, against 1.260 ms for dense difference, and the paired median fraction was 1.611. Results also cover capacity-satisfied inputs, duplicates, UCI minute timestamps, distributed exclusions, tiny widths, and controlled interior holes. Short-call-sensitive cells are identified in the comparison table.

![Go interval comparison](go-intervals.png)

## Controls and method

Two public Go modules run alongside a full sorted-endpoint sweep, allocation-bounded dense difference and full-domain bitset when the original schedule permits, and direct bin-occupancy inspection on small domains. Two more comparators share the candidate's first-short-witness discovery. Scalar enumeration checks each surviving offset against every necessary constraint, stopping on rejection. Projected difference uses at most 65 signed counters, trims endpoints directly and merges interior exclusions. Pure Go, same read-only sorted-slice contract.

Identical schedule, eligibility, hashes and expected counts to the four-language interval study. Each cell has one warm-up seed and five measured seeds. The primary panel includes 955 measured method/fixture observations and the interior-hole panel includes 260. Method order rotates within seeded fixture blocks. For short operations the driver batches calls toward 0.5 ms with a cap of 4,096 and accepts 0.25 ms; elapsed/calls yields time per call. Every batch invocation checks the fixture answer inside the timer, adding a common loop and branch cost. The input stays warm for repeats. Width can exceed 32 bits. Large full-domain representations and direct enumeration run only within the schedule's work limits. Conditions were Go 1.27.4, shared Apple M1 Pro, ten CPUs, 16 GiB, macOS 15.7.7, and a per-host advisory timing lock. No CPU isolation or GC pause filtering.

Cell ratios divide candidate time per call by the fastest time per call of any other method on that same fixture. The screen requires all five ratios below one, a median at most 0.90, a meaningful path, and a nonsensitive cell. Trivial capacity, immediate duplicates and immediate contradictions are excluded. A cell is marked sensitive if either the candidate median or the fastest competitor median is below one microsecond or a candidate/fastest-alternative batch totals less than 50 microseconds. See the common exact-rational analyzer. [Analyzer](../../../../sorting/exact-slot-sort/go/study/summarize.py)

## Correctness and replay

Each public module checks 33,264 exhaustive combinations of ascending small inputs, width and capacity against a direct occupancy oracle. Extra tests cover MaxUint64, nil, short/wrapping constraints, invalid parameters and the 63/64/65 transition. Each module passed Go fuzzing, examples, race detection, static checks, and deterministic tests with 100% statement coverage. The study's independent direct control checks every other implementation on another 1,056 input/width/capacity combinations. Historic fixture expected counts were also verified by an occupancy sweep. [Primary fixture and oracle audit](../../python/benchmarks/README.md) · [Interior-hole fixtures](../../python/benchmarks/interior-holes/README.md) · [Module validation](../../../../sorting/exact-slot-sort/go/study/validation.csv)

From the repository root, supply the original UCI archive. The fixture generator checks its identifier and digest. [UCI Individual Household Electric Power Consumption](https://doi.org/10.24432/C58K54)

```sh
repo=$(pwd)
study="$repo/intervals/anchor-mask-counter/go/study"
fixture="$repo/intervals/anchor-mask-counter/python/benchmarks"
lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
run=$(mktemp -d)
(cd "$study" && go test -count=1 ./... && go build -o "$run/counter-study" .)
python3 "$fixture/generate.py" --uci /path/to/uci-archive.zip --output "$run/primary"
python3 "$fixture/interior-holes/generate.py" "$run/holes"
python3 "$fixture/schedule.py" "$run/primary"
python3 "$fixture/schedule.py" "$run/holes"
cmp "$fixture/schedule.csv" "$run/primary/schedule.csv"
cmp "$fixture/interior-holes/schedule.csv" "$run/holes/schedule.csv"
python3 "$lock" "$run/counter-study" "$run/primary/schedule.csv" > "$run/primary.csv"
python3 "$lock" "$run/counter-study" "$run/holes/schedule.csv" > "$run/interior-holes.csv"
python3 "$repo/sorting/exact-slot-sort/go/study/summarize.py"
```
