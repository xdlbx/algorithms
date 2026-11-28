"""Rebuild the Go figures from retained cell comparisons (matplotlib 3.10.8)."""

import csv
from math import log2
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from summarize import COUNTERS, INTERVAL, SORT, SORTERS

PALETTE = LinearSegmentedColormap.from_list("ratio", ["#23878a", "#ffffff", "#a34927"])


def plot(root, panels, methods, filename, title):
    data = {}
    for row in csv.DictReader((root / "comparisons.csv").open()):
        if row["panel"] in panels:
            key = (row["panel"], row["family"], int(row["n"]))
            data[key, row["method"]] = row
    keys = sorted({key for key, method in data},
                  key=lambda k: (panels.index(k[0]), k[1], k[2]))
    fig, ax = plt.subplots(figsize=(9.5, 2.1 + 0.235 * len(keys)))
    matrix = [[log2(float(data[key, m]["paired_median_fraction"])) for m in methods] for key in keys]
    ax.imshow(matrix, cmap=PALETTE, vmin=-2, vmax=2, aspect="auto")
    for i, key in enumerate(keys):
        for j, method in enumerate(methods):
            row = data[key, method]
            value = float(row["paired_median_fraction"])
            suffix = "*" if row["passes_cell_screen"] == "1" else ("~" if row["short_call_sensitive"] == "1" else "")
            ax.text(j, i, f"{value:.2f}{suffix}", ha="center", va="center", fontsize=8.1,
                    color="#ffffff" if abs(matrix[i][j]) >= 1.6 else "#18282b")
    names = ("Exact Slot", "One Spill", "Twin Bucket", "Any-Spacing", "Mean-Width") if len(methods) == 5 else ("Anchor Mask", "Phase Window")
    ax.set_xticks(range(len(names)), labels=names, fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(keys)), labels=[f"{f}   {n:,}" for _, f, n in keys], fontsize=8.5)
    for i in range(1, len(keys)):
        if keys[i][0] != keys[i-1][0]:
            ax.axhline(i-.5, color="#1b3345", linewidth=1.5)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.suptitle(title, x=0.03, ha="left", y=0.995, fontsize=15, weight="bold")
    fig.text(.03, .017, "Median candidate time / fastest alternative on each seed; 1.00 = tie.\n"
             "Teal < 1; brown > 1.  * passes the cell screen.  ~ sensitive to short-call timing.", fontsize=9)
    fig.subplots_adjust(left=.37, right=.98, bottom=.065 if len(keys)>25 else .12, top=.935 if len(keys)>25 else .90)
    fig.savefig(root / filename, dpi=150)
    plt.close(fig)


plot(SORT, ["primary"], SORTERS, "go-sorting-primary.png", "Go sorting • primary workloads")
plot(SORT, ["confirmation"], SORTERS, "go-sorting-confirmation.png", "Go sorting • independently seeded confirmation")
plot(INTERVAL, ["primary", "interior-holes"], COUNTERS, "go-intervals.png", "Go phase counting • primary and interior-hole workloads")
