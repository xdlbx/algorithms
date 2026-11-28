# Million-key phase-count checks

[Algorithm guide](../../../README.md) · [Python implementation](../../README.md) · [Research paper](../../../Phase-Window-Counter.pdf)

## Overview

Six deterministic inputs of 1,048,576 sorted unsigned 64-bit coordinates exercise the four public implementations. The [record](checks.csv) includes the expected count, each returned count, and a SHA-256 digest per binary fixture. The generator uses a temporary directory and one file per active case.

| Scenario | Analytic answer |
| --- | --- |
| Repeated pairs separated by 9 in width-37 cells | Each restricted pair permits the same 9 residues. |
| Translated pairs ending at the maximum uint64 | All short pairs permit the same 13 residues after translation. |
| Synthetic meter readings one minute apart | All 60 possible origins work at width 60. |
| Three equal coordinates at the end | Every origin exceeds capacity two. |
| Capacity equal to the number of keys | All 18,446,744,073,709,551,615 origins work. |
| Two incompatible windows followed by widely spaced keys | The two disjoint residue sets have no common origin. |

## Reproduce

From this directory run `python3 check.py` with Java 17 or newer, Rust 2021 and Ruby on PATH. You can override the executables with `JAVAC`, `JAVA`, `RUSTC` and `RUBY`. These are correctness tests. The [primary study](../../../Phase-Window-Counter.pdf) uses repeated elapsed measurements and independent baselines.
