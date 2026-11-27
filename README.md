# Algorithms

A private research repository for named algorithms, machine-checked proofs and reproducible experiments. Algorithms are grouped by problem class. Each research folder includes a README, implementations, tests, Lean source, and a paper with measurements.

## Sorting

The first series asks when the numeric values of keys predict where they belong in sorted order. It studies two established placement strategies from the initial report and three extensions that allow multiple double-occupied buckets. Workload assumptions and failure cases accompany every result.

| Algorithm | What it tests |
| --- | --- |
| [Exact Slot Sort](sorting/dyadic-strict/) | A checked, direct placement into one slot per key. |
| [One-Spill Sort](sorting/dyadic-one-spill/) | Repair one extra key and skip its matching hole. |
| [Twin-Bucket Sort](sorting/dyadic-pair-buckets/) | Allow any number of two-key buckets using a compact dyadic grid. |
| [Any-Spacing Pair Sort](sorting/spacing-pair-sort/) | Round the cell width down for a shift-only placement guarantee on stratified keys. |
| [Mean-Width Pair Sort](sorting/mean-width-pair-sort/) | Test how ordinary integer division changes the space and speed tradeoff. |

The original [research paper](research/prior-study/Sorting-one-key-per-dyadic-cell.pdf) and [reproduction package](research/prior-study/Dyadic-sort-research-artifact.zip) preserve the first study. The common experiment fixtures are regenerated locally. Generated arrays do not need to be committed.
