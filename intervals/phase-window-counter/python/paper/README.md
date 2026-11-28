# Counting admissible phases of a uniform integer grid

[Read the paper](../../Phase-Window-Counter.pdf) · [Lean proof](../../PhaseWindowCounter.lean) · [Benchmark implementations](../..)

Run `python3 generate.py` from this directory to check the CSV inputs and rebuild the numeric tables and heatmaps. Run `python3 generate.py --pdf` to rebuild the collection-format PDF at the algorithm root. The numeric audit uses the Python standard library. The PDF uses ReportLab and the collection’s shared paper layout. Its four language chapters follow Python, Java, Rust and Ruby.

## Inputs and checks

The four language directories each supply a primary `timings.csv`. They contain 384 Python, 384 Ruby, 468 Java and 468 Rust records. The generator verifies all 96 fixture identities and counts across languages, unique timing rows, the four expected repeats per eligible method, and all 24 scheduled family-size combinations. The Rust supplement supplies 44 timed batches in [short-call-batches.csv](../../rust/short-call-batches.csv). The script recomputes per-call costs from the integer elapsed totals and call counts, checks the minimum batch duration, and confirms the bitset was the fastest comparator for all eight repeated fixtures.

## Outputs

- [method-comparisons.csv](method-comparisons.csv) records 330 within-language candidate-versus-comparator summaries. Each comparison uses the same four input instances.
- [best-baselines.csv](best-baselines.csv) retains the comparator with the smallest median elapsed time in each of 96 language, family and size combinations. Exact ties are resolved by method name.
- [supplement-summary.csv](supplement-summary.csv) records the two warm-input Rust batch comparisons. [source-checksums.csv](source-checksums.csv) identifies the primary timing sources.
- [build_paper.py](build_paper.py) produces the canonical PDF. [paper.tex](paper.tex) preserves the extended mathematical manuscript. [figures.tex](figures.tex) contains the four color heatmaps and two absolute-time tables generated from the primary timing sources.

The primary speed ratio is the median of comparator elapsed time divided by candidate elapsed time on each matched fixture. Two Rust cells contain a zero-duration candidate observation. Their ratio fields are empty and the corresponding heatmap entries read **limit**. The original times contribute to the separately reported elapsed medians. No warm-input batched timing replaces a single-call observation.

The [million-coordinate correctness record](../benchmarks/large-inputs/checks.csv) records six deterministic cases with an analytic answer in each of four languages. The generator checks these 24 results separately from its timing tables.
