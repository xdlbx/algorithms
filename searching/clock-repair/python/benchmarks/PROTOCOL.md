# Clock Repair discovery protocol

The caller has sorted one-dimensional contiguous int64 arrays of observed and query timestamps in seconds. Return int64 source indices for the last observation at or before each query within the inclusive tolerance, or −1. Tolerance is an integer from zero through INT64_MAX. The last row in a duplicate run wins. The API validates layout and tolerance, and accepts sorted order as a caller precondition.

## Mechanism and alternatives

Estimate an hourly slot using the first observed timestamp as the origin. Clamp the estimate and check the predecessor bracket against the real timestamps. Try one neighboring slot, then fall back to a right bound. Exercise both a vectorized NumPy implementation and a fused native implementation called through Python. A preregistered grouped refinement reuses a validated predecessor across consecutive queries before the real successor. Timing a grouped linear merge with the identical run emission separates the value of prediction from ordinary predecessor reuse.

Compare against NumPy searchsorted with exact overflow-safe tolerance filtering, pandas merge_asof, Polars join_asof, a Python scalar linear merge, a fused compiled linear merge, and the grouped compiled merge. Use the same two input arrays and materialized output array per call. Include library frame conversion, checked public entry points, and the Python native-call boundary. Treat parsing and compilation as setup and report the native optimizer and runtime. The primary candidate is the fused grouped implementation. The per-query fused and vectorized variants diagnose the mechanism and may motivate a new study. No variant earns independent confirmation by selection on discovery data alone.

## Data and correctness

Discovery uses the NOAA BUZM3 continuous-wind timestamps as queries and standard observations as the source, within each calendar month from January through August 2023, using UTC. Each month is an independent fixture, with no carryover across its boundary. Drop rows outside the requested year and month, retain duplicate timestamps in archived order and use an inclusive 3,600-second tolerance. Reserve DESW1 January through August 2024 for independent confirmation. Verify the frozen gzip SHA-256 values before running. Do not publish extracted records.

Verify every output against scalar right-bound search with unbounded integer subtraction. Test empty inputs, duplicates and a duplicate run longer than the repair window, clock shifts, gaps, inclusive tolerance, before and after the observed range, full signed-int64 endpoints, and dense and sparse query orders. Pandas and Polars must match the same NOAA output. Their unadapted extreme behavior is outside the discovery workload and is not evidence of general int64 agreement.

## Timing and decision

Run two fresh Python workers serially on the same machine. Before timing verify full output in each worker. Warm each call once and run nine paired randomized rounds per month with twenty complete calls per observation. Random seeds are 190731 and 391889 for A and B. Pin Polars to one thread. Store all timings, including losses. Against the fastest independent control in each paired round, the grouped candidate must use at most 0.90 median elapsed time across all 72 matched ratios in each worker and strictly less elapsed time in every monthly fixture median. A miss keeps confirmation untouched. We will inspect the repair and fallback rates and the matched grouped merge before deciding whether another mechanism warrants a new experiment.

[NOAA historical archive](https://www.ndbc.noaa.gov/historical_data.shtml) · [NumPy searchsorted](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) · [pandas merge_asof](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html) · [Polars join_asof](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join_asof.html)
