# Research frontier

The first series established exact acceptance for two bounded-collision policies, a phase-robust two-key bucket for dyadic cells, and two endpoint-only fits that accept arbitrary positive integer spacing under one-per-cell stratification. The [phase counter](../../../../intervals/phase-window-counter/) answers the different question of counting all feasible grid origins. Proofs on this host and cross-language differential tests support these results. All timing results remain single-machine measurements.

## Next falsifiable questions

1. **More than one sample per source interval.** For an unknown positive width with at most k records per source cell and gaps in the source cells, characterize which endpoint calibration guarantees bounded output bucket loads. For one observation per occupied cell, [Mean-Width Pair Sort](../../../mean-width-pair-sort/) now proves the sufficient uniform budget gD ≤ n and a matching boundary counterexample at D = 1. Characterize larger multiplicities or position-dependent guarantees and test those predictions on clustered gaps.
2. **Robust continuation after a triple.** Compare retaining and sorting sparse overflow records against a full restart and against conventional histogram bucketing. Charge allocations, rejected probes, and duplicate handling. Ask how many excess records a profitable policy can tolerate before radix wins.
3. **Packing occupancy and values.** Quantify the time/space cost of compact bit occupancy versus ordinary words and reuse of scratch. Treat payloads and stability as separate semantics. Test on a second CPU family and real out-of-order records before generalizing.
4. **Online interval updates.** The phase counter assumes sorted, static keys. Test whether an insertion/deletion can update feasible phase measure efficiently when cap is small. Account for locating affected pairs, duplicates, maximum width, and the coverage data structure. Compare with recomputation and established interval segment trees.
5. **Opening the interval search.** Test when an adaptive dense/sparse counter beats both policies after charging selector overhead. A selector that merely switches at an in-sample crossover is insufficient evidence.

The experimental baselines already defeated the five pure-Python candidates when NumPy round trips were included. On many families the bounded bucket policies also lost to ordinary compiled radix and counting sort. Preserve these findings when extending the work.
