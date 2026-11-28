# Any-Spacing Pair Sort in Go against specialized integer sorters

[Go implementation](../README.md) · [Algorithm guide](../../README.md) · [Original Go study](../../../exact-slot-sort/go/study)

## Qualification result

**Research only.** On 4,096 shuffled width-five jittered keys, Any-Spacing Pair Sort beat the fastest of three published Go packages on all 24 fresh inputs. A bounded bitmap sorter that accepts the same unsigned slice contract beat Any-Spacing on every one of those inputs. It also won all 24 larger comparisons. This overturns the original release screen for this family.

The ratios below use elapsed time of the comparator divided by Any-Spacing time. A value below 1 favors the comparator. Each fixture contributed nine full calls per method; the table uses medians of paired fixture ratios, equally weighting each of the 12 independent fixtures in each panel.

| Keys | Fresh panel | Fastest published / Any-Spacing | Bitmap / Any-Spacing | Bitmap ratio, min–max | Any-Spacing wins against all controls |
|---:|---|---:|---:|---:|---:|
| 4,096 | Screening | 4.159× | 0.448× | 0.435–0.482× | 0/12 |
| 4,096 | Confirmation | 4.061× | 0.461× | 0.419–0.475× | 0/12 |
| 65,536 | Screening | 2.413× | 0.316× | 0.286–0.425× | 0/12 |
| 65,536 | Confirmation | 2.378× | 0.331× | 0.293–0.442× | 0/12 |

At 4,096 keys, the pooled median comparator/Any-Spacing ratios were 4.116× for sorty, 4.555× for Zermelo, 9.954× for Radsort, 1.277× for the Mean-Width Pair Sort sibling, 1.925× for the enlarged direct-count table, and 6.351× for the verified-progression implementation. Both Any-Spacing and Mean-Width accepted all measured inputs. An exact arithmetic-progression check rejected every input and correctly fell back. [Every method by fixture](method-by-seed.csv) · [Strongest opponent by fixture](seed-results.csv) · [Decision](decision.csv)

## Why this stronger control applies

Each input has one observation per five-value stratum. The first three observations are fixed at offsets 3, 5 and 10 from the stratum origin before shuffling. With `n` keys, the span from smallest to largest is between `5n−8` and `5n−4`. The original suite's compressed-counting control allows four counters per input and falls back on these fixtures. Only roughly five bits per key are required to represent presence in the entire interval. For both tested sizes, the fitted-width sibling uses width five and the Any-Spacing shift uses width four. Either bucket scheme can accept this family.

The bitmap control discovers the unsigned extrema, then allocates at most one 64-bit bitmap word per input key. It checks each bit before setting it. A duplicate or a span beyond the memory budget triggers the standard unsigned comparison sort on the original, still-intact input. On success it enumerates set bits in order and writes all keys back to the caller's slice. It receives neither a uniqueness promise nor a known domain. This is a bounded adaptation of classic bitmap sorting; an augmented counter table handles duplicates directly at higher memory cost. [Bentley, *Programming Pearls*, column 1](https://www.pearson.com/en-us/subject-catalog/p/programming-pearls/P200000000127/9780201657883) · [Control implementation](additional.go)

## Benchmark protocol

The experiment ran on an Apple M1 Pro, Darwin arm64, Go 1.27.4 with default `GOMAXPROCS=10`. The shared host lock serialized timed processes. Each panel used an independent seed namespace and verified every fixture hash was absent from the original Go screen and confirmation. Each of two sizes and two panels used one warm-up plus 12 measured inputs. Each input received nine paired rounds with independently shuffled method order. Every complete sorted result was verified against a separately sorted copy. The 7,956 whole-sort calls comprise 7,344 measured calls and 612 warm-ups.

The timer includes extrema and feasibility checks, every algorithm allocation, fallback and writeback. Cloning the common input, computing the oracle and comparing the full result are outside the timer. All methods accept arbitrary `[]uint64` with duplicates and write back into the caller's slice. External libraries used their one-call public APIs and default parallel settings, with no preallocated caller workspace. Every source passed a basic full-unsigned-range and duplicate differential test. The three added controls also passed all 9,331 arrays up to length five over six boundary values. [Frozen plan](plan.md) · [Fixture manifest](fixtures.csv) · [Raw times and routes](timings.csv)

The 17 methods include all five public fitted-grid sorts and six original Go controls (native, prescan-native, stable sort, byte-radix, bounded compressed counting and fitted buckets). This challenge adds a verified regular-progression test, direct counting with a sixteen-counter-per-input memory bound, a bounded bitmap, and the following published unsigned integer sorts.

| Public API | Version | Comparator |
|---|---|---|
| `sorty.SortSlice` | 2.1.3 | Type-specialized sorting with concurrency available; the default permits up to three goroutines. [Source](https://github.com/jfcg/sorty/tree/v2.1.3) |
| `zermelo.Sort` | 2.1.0 | Generic integer radix sorting, instantiated for uint64. [Source](https://github.com/shawnsmithdev/zermelo/tree/v2.1.0) |
| `radsort.Uint64s` | 1.1.0 | Specialized stable integer radix entry point. [Source](https://github.com/klauspost/radsort/tree/v1.1.0) |

The release screen requires successful placement, an advantage on each input against the fastest eligible rival, and a median candidate/fastest elapsed-time ratio of at most 0.90 in both fresh panels. The results concern this particular synthetic family, one machine and the specified controls.

## Reproduce

Use a checkout with the four sibling modules, Go 1.25 or newer and Python 3.9 or newer. Go 1.27.4 was used for the recorded measurements. From this directory run the following. Dependencies are pinned by the [module manifest](go.mod) and [checksums](go.sum). The first run downloads the third-party Go modules.

```sh
./replay.sh /path/to/scratch-output
```

The script verifies module hashes, runs the differential tests, regenerates and checks fixtures, runs the benchmark under the shared host lock, and writes fresh timing and decision CSVs to the given directory. To verify the retained summaries without timing, run `python3 summary.py --output /path/to/scratch-output` against the shipped timings and compare the output CSVs with the retained files. Timing results depend on the host.
