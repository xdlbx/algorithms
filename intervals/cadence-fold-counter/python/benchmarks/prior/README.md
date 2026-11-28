# Held-out event windows

The ECG annotations, job submissions and meter readings supply real event times. Each query asks how many ways a fixed reporting clock can be aligned while keeping every bin within a given capacity. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The plan identifies the source files, calendar splits, ECG subjects and cluster trace shards. The source and fixture manifests pin their SHA-256 digests. Regenerate the per-group coordinates with Python 3.11+, WFDB 4.3.0 and the documented source archives. The original raw event archives and extracted binary payloads are generated locally.

```sh
python3 prepare_fixtures.py /tmp/cadence-public-cache fixtures
python3 oracle.py fixtures/manifest.csv fixtures/answers.csv
```

[Sampling plan](HOLDOUT-PLAN.md) · [Pinned sources](sources.csv) · [Every independently checked answer](fixtures/answers.csv) · [Incomplete groups](fixtures/input-availability.csv)

## Data sources and reuse

- **ECG.** The results use George Moody’s *MIT-BIH Normal Sinus Rhythm Database*, version 1.0.0, hosted by PhysioNet and available under the Open Data Commons Attribution License 1.0. The extractor selects the first 2,048 annotated beats at or after one hour in each selected recording and retains their 128 Hz sample coordinates. [Database and DOI](https://doi.org/10.13026/C2NK5R) · [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) · [Pollard et al. (2026), *PhysioNet as a global platform for biomedical research*](https://doi.org/10.1038/s44360-026-00096-z)
- **Job submissions.** John Wilkes and Charles Reiss published Google’s *ClusterData2011_2*, version 2.1, under Creative Commons Attribution 4.0. The extractor selects eligible submissions and rounds their timestamps down to 100-millisecond ticks. [Trace and documentation](https://github.com/google/cluster-data/blob/master/ClusterData2011_2.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Meter readings.** Georges Hébrail and Alice Bérard created *Individual Household Electric Power Consumption*, distributed by the UCI Machine Learning Repository under Creative Commons Attribution 4.0. The extractor selects readings of at least 3 kW and encodes their local civil timestamps as integer seconds. [UCI dataset](https://doi.org/10.24432/C58K54) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
