# Held-out event windows

The plan identifies the source files, calendar splits, ECG subjects and cluster trace shards. The source and fixture manifests pin their SHA-256 digests. Regenerate the per-group coordinates with Python 3.11+, WFDB 4.3.0 and the documented source archives. The original raw event archives and extracted binary payloads are generated locally.

```sh
python3 prepare_fixtures.py /tmp/cadence-public-cache fixtures
python3 oracle.py fixtures/manifest.csv fixtures/answers.csv
```

[Sampling plan](HOLDOUT-PLAN.md) · [Pinned sources](sources.csv) · [Every independently checked answer](fixtures/answers.csv) · [Incomplete groups](fixtures/input-availability.csv)
