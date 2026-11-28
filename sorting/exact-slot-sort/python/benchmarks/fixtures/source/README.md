# UCI measurement samples

[Algorithm guide](../../../../README.md) · [Python implementation](../../../README.md) · [Research paper](../../../../Exact-Slot-Sort.pdf)

## Overview

Georges Hebrail and Alice Berard, [Individual Household Electric Power Consumption](https://doi.org/10.24432/C58K54), UCI Machine Learning Repository, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The two derived little-endian uint64 files contain the first 65,536 timestamps and first 65,536 measured voltages. Timestamps are civil seconds since 1970-01-01 00:00:00 without time-zone adjustment, and voltage is in centivolts. From the first 65,542 records six missing voltage values were skipped. The measurement fields and timestamps were converted to integer keys, with no household identifiers added. The extraction script accepts the UCI download and output directory.

## Reproduce

Pass the UCI archive and a destination directory to the extraction script.

```sh
python3 prepare_trace.py /path/to/household.zip /path/to/output
```
