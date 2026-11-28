# Native cadence-fold experiments

The returned integer is the number of eligible clock alignments across a recorded event trace. A beat or meter timestamp supplies an event coordinate for this reporting calculation. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

Cadence Fold and Record Peak are exact counters for the number of grid offsets that obey a capacity bound on sorted unsigned 64-bit timestamps. Neither method met the two-arm performance criterion on any public source setting in C++ or warmed Java. Two apparent synthetic wins from the first panel disappeared against additional exact controls. All rates below divide candidate elapsed time by the fastest other measured method on the same input, including the other folding method. Lower is better.

## Methods and checks

For a chain of timestamps separated by capacity-index steps, an edge with gap g≤w advances the union of excluded phases by w−g consecutive phases. Cadence Fold emits a single circular interval for the uninterrupted chain; gaps greater than w start a new chain segment. Record Peak uses the transformed chain z[j]=x[j]−j·w. The capacity constraint requires the floors of (z[j]−p)/w to be nondecreasing. While the running maximum of z remains fixed, the largest decline from that maximum determines the complete forbidden arc. Both implementations test a full-circle exclusion before adding a deficit. Neither materializes the potentially overflowing product j·w.

The original Java Phase Window and Anchor Mask implementations and nine controls run from the canonical checkout. Native C++ equivalents support the same input-output contract. Added controls are a single-word global mask with popcount, explicit interval union without folding, and fixed-span probes k=2,4,8,16,32,64 with exact fallback. The two folding methods bring the panel to 16. The optional post-hoc challenge adds verified uniform c-step gaps with a closed-form solution and a running maximum-drawdown impossibility test with Phase Window fallback.

Both original language suites passed **11,934,640 exact-count comparisons per language**. Every method was tested against direct physical occupancy over exhaustive low- and high-word arrays of lengths 0–7 and small widths and over 30,000 varied-width random arrays. A separately sorted endpoint sweep checked the methods supporting large widths on arbitrary uint64 coordinates and widths. Each timed result was checked against the fixture oracle, including every inner call of a timer batch. The unsigned native route assumes a positive width and capacity and sorted keys at entry.

## Results

| Panel | Groups and methods | Checked method batches | Measured batches |
|---|---|---:|---:|
| Original UCI / ComCat and six synthetic families | 20 settings, six groups per arm, 16 methods, two languages | 8,960 | 7,680 |
| Held-out ECG, cluster and meter | 176 distinct input queries, two workers, 16 methods, two languages | 13,056 | 11,264 |
| Post-hoc replay of original panel | 20 settings, six groups per arm, 18 methods, two languages | 10,080 | 8,640 |

The original eight public settings produced zero two-arm wins for either route in either language. The 16-method synthetic screen gave two positives. Their direct challenges were:

| Method and data | Original discovery / confirmation | Stronger discovery / confirmation | Outcome |
|---|---:|---:|---|
| Java Cadence Fold, 256 regularly spaced events | 0.899 / 0.827 | 2.901 / 2.990 | Uniform-progression verification ran faster on all 12 groups. |
| C++ Record Peak, 2,048 events with interrupted cadence | 0.512 / 0.486 | 1.080 / 1.093 | Running drawdown proved impossibility faster on all 12 groups. |

C++ Record Peak passed on the 256-event interrupted-cadence cell only in the post-hoc replay. It missed the initial screen on that same cell.

The external held-out experiment used 16 PhysioNet subjects and 16 Google cluster time shards. Each source contributed four parameter settings and eight independent groups per arm. Two workers repeated all cases with separate method orders and fresh processes. Neither language or folding route passed even one paired discovery/confirmation worker. The closest balanced source setting (by the maximum median fraction across both arms and workers) was ECG width 640 and capacity 6. C++ Record Peak had worker A medians 0.931/0.977 and worker B medians 0.942/1.004. Its candidate won only five/five and five/three groups of eight. Java Cadence Fold had 1.059/0.914 and 1.021/0.910, with four/five and three/seven wins.

The meter extension had six 256-event discovery months and five complete confirmation months. August 2008 supplied 236 qualifying timestamps and appears as a separate confirmation-only diagnostic. All four meter parameter settings consequently lack the prespecified six complete confirmation groups.

[Original summary](results/summary.csv) · [Held-out worker summary](heldout/summary.csv) · [Held-out paired observations](heldout/pairs.csv) · [Stronger-control replay](challenge/results/summary.csv)

## Reproduction

The tested host was an Apple M1 Pro with Darwin 24.6 arm64. Native code used Apple clang 17.0.0, C++20, -O3 and -march=native. Java used Amazon Corretto 25.0.5.1 with a fixed 384 MiB heap and two synthetic prewarm sweeps per worker. Method batches were randomized within each fixture block. Each language process acquired the repository’s shared exclusive timing lock. Measurements came from one shared machine; fresh processes and independent subjects address different sources of variation. Deep or extremely large direct enumeration is restricted to the explicitly affordable workload widths.

The commands below run from this directory. Set ALGORITHMS_ROOT to a checkout containing the original Phase/Anchor algorithms and public-workload tools and JAVA_HOME to a compatible JDK. The historical reference checkout used main 375f992812a2ca3bedcae0f0206e815ca73fb85c. The fixture custodian’s manifest, input files and independent oracle answers are required for the held-out panel. See the accompanying holdout plan and source digests.

```sh
python3 prepare.py build
python3 prepare.py fixtures
./build/verify
"$JAVA_HOME/bin/java" -Xmx384m -cp build/classes Verify
shasum -a 256 -c NATIVE-FREEZE.sha256
python3 run.py
python3 summarize.py results
for worker in A B; do
    python3 heldout.py ../prior/fixtures ../prior/fixtures/answers.csv "heldout/$worker/fixtures" --worker "$worker"
    python3 run.py --fixtures "heldout/$worker/fixtures" --results "heldout/$worker/results"
done
python3 heldout_summary.py heldout
python3 challenge/test_run.py fixtures challenge/results
python3 challenge/summarize.py
```

[Original protocol](PLAN.md) · [Held-out protocol](HELDOUT.md) · [Custodian input plan](../prior/HOLDOUT-PLAN.md) · [Post-hoc protocol](challenge/PLAN.md)
