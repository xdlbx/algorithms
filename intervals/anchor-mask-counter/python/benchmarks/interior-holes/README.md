# Interior-hole experiment

Eight held-out workload cells isolate the representation of a narrowed set of valid phases. Every first pair supplies exactly 64 possible phases. The rest of the pairs forbid individual positions inside that witness, leaving exactly 32 phases for every seed. This experiment uses the same fused candidate, matched scalar and projected-difference controls, timing protocol and comparison rules as the primary study. [All comparisons](summary.csv) · [Fastest baseline per cell](comparison.csv) · [Phase Window Counter comparison](versus-phase-window.csv) · [Primary experiment](../README.md)

## Measured outcomes

The mask had a paired median above 1 against the fastest eligible comparator in four of 32 cells. All four involved alternating exclusions. Three had ratios above 1 in every repetition. The fourth, Java’s wrapping witness at 8,192 keys, ranged from 0.86× to 1.62×. Every contiguous case and every Python and Rust comparison favored another method by paired median. No comparison in this panel triggered the short-call flag.

| Language | Witness geometry with a median lead | n | Fastest control | Paired median | Five-pair range |
|---|---|---:|---|---:|---:|
| Ruby | Ordinary alternating | 8,192 | Projected difference | 1.318× | 1.100–1.474× |
| Java | Ordinary alternating | 8,192 | Projected difference | 1.120× | 1.094–1.241× |
| Java | Ordinary alternating | 65,536 | Projected difference | 1.168× | 1.085–5.814× |
| Java | Wrapping alternating | 8,192 | Projected difference | 1.428× | 0.858–1.619× |

At 65,536 keys, the following ratios compare the fastest eligible baseline's time per call with the mask’s time on matched seeds. The full per-control CSV retains the spread for every cell.

| Language | Ordinary alternating | Ordinary contiguous | Wrapping alternating | Wrapping contiguous |
|---|---:|---:|---:|---:|
| Python | 0.602× | 0.437× | 0.613× | 0.434× |
| Ruby | 0.795× | 0.928× | 0.917× | 0.709× |
| Java | 1.168× | 0.683× | 0.544× | 0.771× |
| Rust | 0.976× | 0.717× | 0.964× | 0.718× |


A second reference counted overloaded bins as individual keys moved across bin boundaries. It independently matched all 48 expected counts. [Occupancy verification](occupancy-verification.csv)

## Inputs

The grid width is 65,521 and capacity is one. Each family runs at 8,192 and 65,536 sorted uint64 keys. There are 48 input files, one warm-up seed and five measured seeds per family and size. All four related fixtures use a common repeat-rank sequence at each size and seed. The absolute witness location and direction of trimming vary with the seed. The seed namespaces differ from the primary experiment. The files contain bare little-endian uint64 coordinates. [Exact generated inputs, offsets and SHA-256 digests](fixture-manifest.csv) · [Generator](generate.py)

| Family | First witness | Pass through first 32 single-position exclusions | Final set |
|---|---|---|---|
| ordinary_alternating | Nonwrapping | Remove alternating positions in the 64-phase witness | 32 isolated phases |
| ordinary_contiguous | Nonwrapping | Remove positions successively from one side | 32 consecutive phases |
| wrap_alternating | Wraps through phase zero | Remove alternating positions in local coordinates | 32 isolated phases |
| wrap_contiguous | Wraps through phase zero | Remove positions successively from one side | 32 consecutive phases |

Each `(x,y)` after the first designated pair has gap `width−1`. It forbids exactly `x mod width`. Adjacent pairs are separated by multiple widths, so the windows between pairs add no restrictions. After 32 distinct positions have been excluded once, later pairs revisit those same targets in seeded random order. Thus 32 of the 64 witness phases are removed. The total number of single-position exclusion windows is n/2−1, including repeated targets. The ordered source coordinates begin near 2⁶³. The file manifest lists the actual starting phase, excluded witness positions and expected count.

## Measurement and reproduction

The scalar-per-phase, projected-difference, Phase Window Counter 0.1.0, endpoint sweep and full-domain dense difference baselines are eligible in all eight cells. Full-domain bitset also runs at 8,192 keys. Wider cost products exceed the predeclared bitset budget, and direct occupancy enumeration exceeds its n × width budget at both sizes. All four languages use the same per-cell permuted, rotated schedule. The recorded 312 rows per language include 52 warm-up and 260 measured rows. Timing units, batch method, flag criteria and tool versions are documented in the primary guide. [Scheduled methods and order](schedule.csv) · [Python raw](python/benchmarks/timings.csv) · [Ruby raw](ruby/benchmarks/timings.csv) · [Java raw](java/benchmarks/timings.csv) · [Rust raw](rust/benchmarks/timings.csv)

From this directory, the following command regenerates and independently checks the corpus, builds the four drivers and saves a fresh timing run outside the retained results. This synthetic supplement requires no external data file.

```sh
./replay.sh /path/to/interior-holes-replay
```

To recheck the retained raw results and regenerate summaries in place, run `python3 ../summarize.py --raw-root . --schedule schedule.csv --output .`.
