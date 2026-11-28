"""Build the paper's cross-suite C++ table from checked timings for each matched input."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
CANDIDATES = (
    "exact-slot-sort",
    "one-spill-sort",
    "twin-bucket-sort",
    "any-spacing-pair-sort",
    "mean-width-pair-sort",
)


def read(path):
    with path.open() as fp:
        yield from csv.DictReader(fp)


def observations():
    for row in read(HERE / "nas/results/timings.csv"):
        assert (
            row["full_vector_checked"] == "true"
            and row["official_probes_checked"] == "5"
        )
        yield (
            "NAS",
            row["class"],
            int(row["n"]),
            (row["iteration"], row["block"]),
            row["method"],
            int(row["elapsed_ns"]),
            row["route"],
        )
    for row in read(HERE / "pbbs/results/cpp.csv"):
        if int(row["rep"]) == 0:
            continue
        assert row["verified"] == "yes" and row["language"] == "cpp"
        yield (
            "PBBS",
            row["family"],
            int(row["n"]),
            row["rep"],
            row["method"],
            int(row["elapsed_ns"]),
            row["route"],
        )
    for row in read(HERE / "sort-benchmark/observations.csv"):
        assert row["generator_checksum"] == row["validator_checksum"]
        assert row["n"] == row["validator_records"] and row["validator_errors"] == "0"
        yield (
            "Sort Benchmark",
            row["distribution"],
            int(row["n"]),
            row["offset"],
            row["method"],
            int(row["ns"]),
            row["route"],
        )


def summarize():
    panels = defaultdict(lambda: defaultdict(dict))
    routes = defaultdict(Counter)
    for suite, family, n, pair, method, elapsed, route in observations():
        panel = panels[suite, family, n]
        if method in panel[pair] or elapsed <= 0:
            raise ValueError((suite, family, n, pair, method, elapsed))
        panel[pair][method] = elapsed
        routes[suite, family, n, method][route] += 1
    expected = {
        "NAS": {("S", 2**16), ("W", 2**20), ("A", 2**23)},
        "PBBS": {(f, n) for f in ("randomSeq", "exptSeq") for n in (10**6, 10**7)},
        "Sort Benchmark": {
            (f, n) for f in ("uniform", "skewed") for n in (2**16, 10**6)
        },
    }
    for suite, expected_cells in expected.items():
        if {(f, n) for s, f, n in panels if s == suite} != expected_cells:
            raise ValueError("incomplete workloads for " + suite)
    fields = (
        "suite",
        "family",
        "n",
        "algorithm",
        "pairs",
        "control",
        "candidate_median_ms",
        "control_median_ms",
        "median_control_over_candidate",
        "median_candidate_over_control",
        "min_pair_ratio",
        "max_pair_ratio",
        "wins_vs_control",
        "route_counts",
    )
    with (HERE / "cpp-summary.csv").open("w", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(fields)
        for (suite, family, n), pairs in panels.items():
            methods = set(next(iter(pairs.values())))
            if set(CANDIDATES) - methods or not all(
                set(obs) == methods for obs in pairs.values()
            ):
                raise ValueError("unmatched methods")
            if len(pairs) != {"NAS": 30, "PBBS": 5, "Sort Benchmark": 3}[suite]:
                raise ValueError((suite, family, n, len(pairs)))
            med = {m: median(obs[m] for obs in pairs.values()) for m in methods}
            control = min(sorted(methods - set(CANDIDATES)), key=med.get)
            for candidate in CANDIDATES:
                ratios = [obs[control] / obs[candidate] for obs in pairs.values()]
                counts = routes[suite, family, n, candidate]
                writer.writerow(
                    (
                        suite,
                        family,
                        n,
                        candidate,
                        len(ratios),
                        control,
                        f"{med[candidate] / 1e6:.6f}",
                        f"{med[control] / 1e6:.6f}",
                        f"{median(ratios):.9f}",
                        f"{median(obs[candidate] / obs[control] for obs in pairs.values()):.9f}",
                        f"{min(ratios):.9f}",
                        f"{max(ratios):.9f}",
                        sum(r > 1 for r in ratios),
                        "|".join(f"{r}:{v}" for r, v in sorted(counts.items())),
                    )
                )


if __name__ == "__main__":
    summarize()
