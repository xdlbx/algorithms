# Phase Window Counter benchmarks

Each query on recorded timestamps fixes a bin width and maximum occupancy. The output counts clock alignments that satisfy that occupancy in every bin. For three meter readings at seconds `[58, 61, 122]`, 60-second bins can each hold at most one reading at three alignments. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

- [Public household-meter and earthquake measurements](public-workloads/)
- [Large inputs](large-inputs/)
- [Correctness corpus](correctness-corpus/)
