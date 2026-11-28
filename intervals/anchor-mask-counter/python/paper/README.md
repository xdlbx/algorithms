# Anchor Mask Counter paper and figures

[Algorithm guide](../../README.md) · [Research paper](../../Anchor-Mask-Counter.pdf) · [Standalone proof](../../AnchorMaskCounter.lean)

With Python, Pillow and ReportLab installed, run `python build_paper.py` from this directory. The generator reads the four timing CSVs and the fixture manifest, verifies the common answers, checks the reported strongest baselines and paired ratios, and creates the canonical PDF and README comparison figure. The layout and language order match the other studies.

The [protocol and measurements](../benchmarks/README.md) describe comparator eligibility, timing batches and reproducible seeds. The [proof audit](lean-audit.txt) records the dependencies of the declared theorems.
