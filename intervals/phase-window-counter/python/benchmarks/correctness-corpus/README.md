# Interval-counter correctness corpus

The public Phase Window Counter and Anchor Mask Counter implementations returned the expected answer on 63,470 inputs each in Python, Java, Rust and Ruby, for 507,760 checked calls. Each implementation received the same sorted unsigned 64-bit coordinates, width and capacity, including ten inputs of 1,048,576 keys. Both algorithms count how many phases of a width-`w` integer grid keep every bucket at or below the requested capacity. [Per-implementation results](implementations.csv) · [Cases and input/output digests](checks.csv)

| Case group | Cases per implementation | Independent oracle |
| --- | ---: | --- |
| Exhaustive small multisets | 38,808 | Direct bucket occupancy at every phase. All sorted multisets with length 0–6 over five coordinates, translated to both unsigned endpoints, widths 1–7 and capacities 1 through length plus one. |
| Seeded irregular and boundary inputs | 21,904 | Direct occupancy on each interval where the bucket assignments stay constant. Includes duplicate clusters, uniformly sampled uint64 keys, the signed midpoint, and widths through 2⁶⁴−1. |
| One- and two-key boundary cases | 2,748 | For a pair separated by distance `d` at capacity one, the count is `min(d,w)`. Empty inputs, singletons and capacities covering the pair permit all phases. Starts and gaps straddle the 64-bit mask threshold, signed midpoint and largest unsigned value. |
| Million-key cases | 10 | Analytic answers include zero, 9, 13, 60, 65, 263, 8,388,608 and 18,446,744,073,709,551,615. |

### Independent oracle for large widths

At phase `p` a coordinate `x` belongs to bucket `floor((x−p)/w)`. As the phase increases, this value can change only at `(x mod w)+1`. Partition the phase range at zero, all these change points and the end `w`. Determine occupancy directly at the first phase of each segment, then add its length if it is feasible. This permits checking near-maximum widths exactly and uses no circular-arc or bit-mask intersection. The code cross-checks that oracle against individual phase enumeration at all exhaustive small cases and at the smaller irregular widths.

Six million-key cases regenerate the original Phase Window fixtures and cross-check their raw little-endian key digests. Four additions exercise irregular high keys with all gaps at least the width, a tightly clustered random million terminating at uint64 maximum with capacity `n−1`, identical maximum keys, and repeated short pairs of length 65. For the irregular cluster with capacity `n−1`, the extreme coordinates must fall into distinct buckets. Their span is 2²³ at width 2⁶⁴−1, giving exactly 2²³ feasible phases. [Original six analytic fixtures](../large-inputs/README.md) · [Complementary Anchor mask-pattern and distinguishing-suffix checks](../../../../anchor-mask-counter/python/benchmarks/patterns/README.md)

### Reproduce

From this directory, run `python3 run.py`. Use Python 3.10+, JDK 17+, a Rust compiler supporting edition 2021, and Ruby. The recorded run used Python 3.12.13, OpenJDK 25.0.5.1, rustc 1.95.0 and Ruby 4.0.6 on arm64 macOS. The driver accepts executable overrides through `JAVAC`, `JAVA`, `RUSTC` and `RUBY` and compiles the checked-in public algorithm sources into a temporary directory. Each cross-language reader returns the ordered pair of uint64 results for every input. The driver checks every pair against the oracle before writing the CSVs. Fixture-file hashes include framing, while the million-key rows also record the original key-only little-endian hashes. This suite measures correctness and supplies no timing evidence.
