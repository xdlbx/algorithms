"""Measure per-method process peak RSS in fresh workers, independently of timings."""

import csv
from pathlib import Path
import resource
import subprocess
import sys

import numpy as np

from discover import LIMIT, fitted, full_sort, histogram_bytes, native_methods, partition, requested, select_counts

NAMES = ("striped", "scalar", "nth", "radix", "vector", "sort", "partition", "fitted")


def peak():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss if sys.platform == "darwin" else rss * 1024


def sample(library, fixture, name):
    native, values = native_methods(library), np.fromfile(fixture, dtype="<u4")
    fitted_peak = histogram_bytes(values) if name == "fitted" else None
    if fitted_peak is not None and fitted_peak > LIMIT:
        return "excluded"
    methods = {**native, "vector": select_counts, "sort": full_sort, "partition": partition, "fitted": fitted}
    before = peak()
    result = methods[name](values, requested(values.size))
    assert result.shape == (4,)
    return f"{before},{peak()}"


if __name__ == "__main__":
    library = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 4:
        print(sample(library, Path(sys.argv[2]), sys.argv[3]))
    else:
        folder = Path(sys.argv[2]).resolve()
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("day", "method", "process_peak_before_bytes", "process_peak_after_bytes"))
        for day in range(1, 9):
            for name in NAMES:
                values = subprocess.check_output([
                    sys.executable, "-B", __file__, str(library), str(folder / f"{day:02d}.u32"), name
                ], text=True).strip().split(",")
                writer.writerow([day, name, *values])
