"""Audit the two Go sorting panels and the two Go interval panels. Standard library only."""

import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

SORT = Path(__file__).resolve().parent
INTERVAL = SORT.parents[3] / "intervals/anchor-mask-counter/go/study"
SORTERS = ("exact-slot-sort", "one-spill-sort", "twin-bucket-sort",
           "any-spacing-pair-sort", "mean-width-pair-sort")
COUNTERS = ("anchor-mask", "phase-window")
FAST = {"placed", "pairs", "repaired"}
MARGIN = Fraction(9, 10)


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(raw, label, candidates, reps):
    cells = defaultdict(lambda: defaultdict(dict))
    intervals = candidates == COUNTERS
    for r in csv.DictReader(raw.open()):
        assert r["verified"] == "yes"
        rep = int(r["rep"])
        if rep == 0:
            continue
        cell = (r["family"], int(r["n"]), r.get("w", ""), r.get("c", ""))
        block = cells[cell][r["method"]]
        assert rep not in block
        ns = int(r["elapsed_ns"])
        block[rep] = (Fraction(ns, int(r.get("calls", 1))), r["sha256"], ns, r.get("route", ""))
    rows = []
    for (family, n, width, cap), methods in sorted(cells.items()):
        med = {m: median(a[0] for a in values.values()) for m, values in methods.items()}
        for method, obs in methods.items():
            assert set(obs) == set(range(1, reps + 1))
            assert all(item[1] == methods[candidates[0]][i][1] for i, item in obs.items())
        for name in candidates:
            others = set(methods) - {name}
            ext = others - set(candidates)
            fastest = min(others, key=lambda m: (med[m], m))
            external = min(ext, key=lambda m: (med[m], m))
            fractions = []
            sensitive = False
            for i in sorted(methods[name]):
                winner = min(others, key=lambda m: (methods[m][i][0], m))
                obs, control = methods[name][i], methods[winner][i]
                fractions.append(obs[0] / control[0])
                if intervals and min(obs[2], control[2]) < 50000:
                    sensitive = True
            sensitive |= intervals and min(med[name], med[fastest]) < 1000
            frac = median(fractions)
            routes = {r[3] for r in methods[name].values()}
            active = routes <= FAST if not intervals else family not in {
                "n_le_c", "no_short_empty", "duplicate_cluster"
            }
            screen = active and not sensitive and max(fractions) < 1 and frac <= MARGIN
            printfrac = lambda x: format(float(x), ".6f")
            rows.append(dict(panel=label, method=name, family=family, n=n, width=width,
                             capacity=cap, reps=reps, route="|".join(sorted(routes)),
                             method_median_ns=printfrac(med[name]), fastest_other=fastest,
                             other_median_ns=printfrac(med[fastest]), fastest_external=external,
                             external_median_ns=printfrac(med[external]),
                             paired_min_fraction=printfrac(min(fractions)),
                             paired_median_fraction=printfrac(frac),
                             paired_max_fraction=printfrac(max(fractions)),
                             every_pair_faster=int(max(fractions) < 1),
                             short_call_sensitive=int(sensitive), active=int(active),
                             passes_cell_screen=int(screen)))
    return rows


def main():
    panels = ((SORT, "timings.csv", "primary", SORTERS, 5),
              (SORT, "confirmation-timings.csv", "confirmation", SORTERS, 9),
              (INTERVAL, "primary.csv", "primary", COUNTERS, 5),
              (INTERVAL, "interior-holes.csv", "interior-holes", COUNTERS, 5))
    for folder in (SORT, INTERVAL):
        rows = []
        for root, file, label, candidates, reps in panels:
            if root == folder:
                rows.extend(summarize(root / file, label, candidates, reps))
        write(folder / "comparisons.csv", rows)
        rollup = []
        for name in dict.fromkeys(row["method"] for row in rows):
            subsets = defaultdict(list)
            for row in rows:
                if row["method"] == name:
                    subsets[row["panel"]].append(row)
            groups = []
            for panel, rr in subsets.items():
                passing = {(r["family"], r["n"]) for r in rr if r["passes_cell_screen"]}
                groups.append(passing)
                rollup.append(dict(method=name, panel=panel, cells=len(rr),
                                   passing_cells=len(passing),
                                   detail=" | ".join(f"{f}/{n}" for f, n in sorted(passing)) or "none"))
            matched = groups[0] & groups[1]
            overlap = {(r["family"], r["n"]) for r in subsets["primary"]} & {
                (r["family"], r["n"]) for k, v in subsets.items() if k != "primary" for r in v
            }
            rollup.append(dict(method=name, panel="matched family-size across panels",
                               cells=len(overlap), passing_cells=len(matched),
                               detail=" | ".join(f"{f}/{n}" for f, n in sorted(matched)) or "none"))
        write(folder / "decision.csv", rollup)


if __name__ == "__main__":
    main()
