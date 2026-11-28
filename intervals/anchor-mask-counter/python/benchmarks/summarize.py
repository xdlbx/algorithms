"""Validate the retained schedule and outputs, then write paired per-cell results."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ALGORITHM = HERE.parents[1]
COLUMNS = (
    "language",
    "family",
    "n",
    "w",
    "c",
    "baseline",
    "candidate_median_ns",
    "baseline_median_ns",
    "paired_median",
    "paired_min",
    "paired_max",
    "reps",
    "short_call_sensitive",
)
LANGUAGES = ("Python", "Ruby", "Java", "Rust")


def load(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def write(directory, name, records):
    with (directory / name).open("w", newline="") as file:
        out = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        out.writeheader()
        for row in records:
            out.writerow(
                {k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()}
            )


def summarize(raw_root, schedule_path, directory):
    schedule = load(schedule_path)
    directory.mkdir(parents=True, exist_ok=True)
    expected = {
        (row["family"], int(row["n"]), int(row["rep"]), method): (
            int(row["w"]),
            int(row["c"]),
            int(row["expected"]),
            order,
        )
        for row in schedule
        for order, method in enumerate(row["methods"].split("|"))
    }
    pairs, winners, previous = [], [], []
    for language in LANGUAGES:
        cells = defaultdict(lambda: defaultdict(dict))
        seen = set()
        for row in load(raw_root / language.lower() / "benchmarks/timings.csv"):
            w, c, rep, n, elapsed, calls = (
                int(row[k]) for k in ("w", "c", "rep", "n", "elapsed_ns", "calls")
            )
            method, family = row["method"], row["family"]
            index = family, n, rep, method
            assert index not in seen and row["language"] == language
            assert (w, c, int(row["result"]), int(row["order"])) == expected[index]
            assert elapsed > 0 and 1 <= calls <= 4096 and (rep != 0 or calls == 1)
            seen.add(index)
            if rep:
                cells[family, n, w, c][method][rep] = elapsed / calls, elapsed
        assert seen == set(expected), (language, len(seen), len(expected))
        for (family, n, w, c), methods in sorted(cells.items()):
            cand = methods.pop("anchor-mask")
            group = []
            for name, base in sorted(methods.items()):
                assert cand.keys() == base.keys() == {1, 2, 3, 4, 5}
                a = median(x[0] for x in cand.values())
                b = median(x[0] for x in base.values())
                ratios = [base[i][0] / cand[i][0] for i in sorted(cand)]
                sensitive = (
                    min(a, b) < 1000
                    or min(x[1] for x in (*cand.values(), *base.values())) < 50000
                )
                group.append(
                    dict(
                        zip(
                            COLUMNS,
                            (
                                language,
                                family,
                                n,
                                w,
                                c,
                                name,
                                a,
                                b,
                                median(ratios),
                                min(ratios),
                                max(ratios),
                                len(ratios),
                                "yes" if sensitive else "no",
                            ),
                        )
                    )
                )
            pairs.extend(group)
            winners.append(
                min(group, key=lambda r: (r["baseline_median_ns"], r["baseline"]))
            )
            previous.append(next(r for r in group if r["baseline"] == "phase-window"))
    write(directory, "summary.csv", pairs)
    write(directory, "comparison.csv", winners)
    write(directory, "versus-phase-window.csv", previous)
    for lang in LANGUAGES:
        subset = [r for r in winners if r["language"] == lang]
        regular = [r for r in subset if r["short_call_sensitive"] == "no"]
        wins = [r for r in regular if r["paired_median"] > 1]
        print(
            lang,
            len(subset),
            "cells;",
            len(regular),
            "unflagged;",
            len(wins),
            "median wins;"
            + " "
            + ", ".join(
                f"{r['family']}/{r['n']}={r['paired_median']:.2f}" for r in wins
            ),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-root", type=Path, default=ALGORITHM)
    parser.add_argument("--schedule", type=Path, default=HERE / "schedule.csv")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    summarize(args.raw_root, args.schedule, args.output)
