# Shared sorting corpus

[Algorithm guide](../../../README.md) · [Python implementation](../../README.md) · [Research paper](../../../Exact-Slot-Sort.pdf)

## Overview

The generator writes a manifest with SHA-256 and 264 little-endian uint64 files into generated/. This directory is ignored by Git. The three sizes are 4,096, 65,536 and 262,144 keys. Each workload/size has one discarded warm-up input and five measured seeds. All 19 families appear at the first two sizes. A focused six appear at the largest size. The generator is the authoritative definition of each distribution and late-defect construction; the source folder documents the two UCI series. Python’s seeded Random and the generator version define this corpus. The native language harnesses read the same materialized inputs.

## Reproduce

Run `python3 generate.py` in this directory.
