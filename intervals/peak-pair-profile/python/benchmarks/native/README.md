# Peak pair profiles in C++ and Java

The compared functions answer a reporting question for a fixed trace. Each result gives the peak events per bin and how many clock placements yield that peak. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The native study computes the complete distribution of maximum bin occupancy as integer phase varies across one period. For input [0,1] and width 4, it returns (1,1) and (2,3): one phase separates the keys and three phases place them together. Every timed invocation returned its entire sparse profile in peak order.

Rank Hit and the full aligned-bin pruning variant missed the material speed threshold on all six published-source settings in both languages. The strongest public result belonged to a control: a width-sized array of within-bin prefix counts directly evaluated every neighboring-bin profile on the New York City taxi dates. At 60 seconds, worker A's median candidate/fastest-other fractions were 0.514 and 0.478 in C++, and 0.385 and 0.353 in Java. Java's static histogram passed both workers at all three taxi widths; C++ passed at 60 and 300 seconds. Google cluster blocks changed the fastest method across groups. None of the native implementations passed the gate on any Google width.

Java Rank Hit did pass on an intentionally constructed case with two competing bursts among 8,192 keys. Against the fastest alternative on each input (the threshold-window control in every group), worker A's arm medians were 0.649/0.655 and worker B's were 0.557/0.707. It won all 24 paired observations. This controlled example establishes a conditional laboratory result. The public trials above demonstrate how the result changes on independently selected workloads.

[Complete medians, counts, ranges and controls](results/summary.csv) · [Per-input comparisons](results/pairs.csv) · [Frozen study design](PLAN.md)

## Algorithms compared

* **Rank Hit** estimates a floor for every phase's maximum from 33 deterministic sampled ranks, aligned bucket counts, within-width runs and coincident keys. Every shifted bucket containing more than this floor hits an event at ranks L, 2L+1, 3L+2 and so on. Binary searches identify its two possible neighboring aligned bucket pairs. The remaining candidate pairs contribute exact piecewise-constant occupancy curves.
* **Aligned Prune** obtains a floor from the largest aligned bucket population and drops every neighboring pair whose total cannot exceed that floor. **Unpruned** uses the same local curve engine for every pair.
* **Threshold Windows** checks each span of L+1 consecutive sorted keys to identify potentially dominant aligned pairs. **Component Prune** bounds contributions by the sizes of components separated by gaps of at least one width. **Certified Profile** includes a closed-form result for a single compact or provably dominant compact component.
* **Event Sweep** moves individual keys between aligned bins at their residue change points, using a frequency table of live occupancies to maintain the maximum. **Static Histogram** scans per-bucket residue-prefix counts and directly takes their pointwise maxima on bounded widths. Its fallback is Event Sweep when width exceeds 4,096 or the estimated matrix size exceeds four million cells.
* **Sliding Envelope** merges the sorted start and end streams of unrestricted width-window occupancy, projects potentially maximal plateaus onto the phase circle, and fills their union by decreasing height with a successor structure. **Direct** tries every phase and recomputes physical occupancy. It enters cells with n·w≤12,000,000.

## Cases and verification

The source custodian selected eight temporal groups in each arm for each dataset. Google ClusterData v2.1 contributes 20,000 original-microsecond job-submission times per block at widths 1, 5 and 60 seconds. NYC TLC contributes 32,768 original-second pickup times per date at widths 60, 300 and 900 seconds. Six synthetic distributions at 512 and 8,192 keys each contribute six seeded groups per arm. Two workers use fresh processes and separate random method orders on all cases; the criterion requires every within-group lead and at least a 10% median reduction in both arms of both workers. Benchmarks use one shared Apple M1 Pro; neither the second worker nor a second language supplies independent hardware replication.

The native drivers recorded 10,304 full-profile batches, including 9,344 measured batches. They compared every returned histogram with the complete oracle inside the measured invocation loop. Inputs were checksum-verified before timing. Each language separately passed 681,490 complete profile comparisons over 69,149 input/width cases, including small exhaustive inputs, full-width unsigned arithmetic, duplicates and extreme coordinates. Direct physical binning checks finite small widths. Arbitrary wide inputs use an independent physical-event sweep as the differential oracle. [Input and oracle derivation](../corpus/)

## Reproduce

Use Python 3.10+, a C++20 compiler and JDK 17+. Set JAVA_HOME to the JDK root. This study was measured on arm64 Darwin 24.6.0 using Apple clang 17.0.0 with -O3 -march=native and Amazon Corretto 25.0.5.1. Java used a fixed 512 MiB heap and three synthetic prewarm sweeps before each measured worker/arm. The published-source corpus must be generated under ../corpus/fixtures, with the two matching archived CSV hashes. The raw input slices can be regenerated from the pinned upstream data. The repository excludes generated key binaries, build products and machine-specific absolute-path schedules.

```sh
mkdir -p build/classes
c++ -O3 -march=native -std=c++20 bench.cpp -o build/bench
c++ -O3 -march=native -std=c++20 verify.cpp -o build/verify
"$JAVA_HOME/bin/javac" --release 17 -d build/classes Peak.java Envelope.java Bench.java Verify.java
./build/verify
"$JAVA_HOME/bin/java" -Xmx384m -cp build/classes Verify
python3 study.py prepare
python3 study.py run
python3 summary.py
```

The frozen source and original host schedule fingerprints are retained in FROZEN.sha256. Generated schedules embed absolute paths, so their file hash depends on the checkout location; the seeds, sorted input contents, full expected answers and method ordering are independent of that location. Raw output files identify the original source groups directly. Git preserves the archived measurements when reproductions write new results.
