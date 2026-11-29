"""Verify Cap and Select's scoped speed and final package qualification."""

import csv
from datetime import date
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
from statistics import median
import tomllib

WORKERS = ("A", "B")
DAYS = range(1, 9)
ROUNDS = range(9)
CONTROLS = {"scalar", "sort", "nth", "radix", "partition", "fitted", "zstd_full", "zstd_block"}
KERNEL = "42baf812956296c5267e854a9cb7a3bd9396236e5919f73ea08746ae2199b6f8"
# Runtime and build inputs to the installed wheel and six native consumer jobs.
BENCHMARKED_REVISION = "7ff9cc78c0d3f7efe339739574cdee0493569b4c"
PACKAGE_SOURCE = {
    "cap_and_select.py": "0419720b9a2ed3888acda166f1560aa31dce7c8a6575f6b22244c0d4c6552a38",
    "native.cpp": KERNEL,
    "pyproject.toml": "e2b5d8f75603636f1ee21346bd7540377072a9ed6e0f253063d113f6b500486c",
    "python_module.cpp": "d3f0c9033fb829c1f4a286aeede686f14b05aeb6a7205258441fb22324942b1c",
    "setup.py": "7864cc3be77673d32c00c54b5554e2e3520432f444e33bd284e77475039df21b",
}
CELLS = {(system, arch) for system in ("Linux", "Windows", "Darwin") for arch in ("X64", "ARM64")}
ARMS = ("january-challenge", "july-confirmation", "final-wheel")


def require(ok, message):
    if not ok:
        raise ValueError("Cap and Select release evidence: " + message)


def rows(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def fixtures(path, month):
    values = rows(path)
    expected_dates = [f"{date(2025, month, day).isoformat()}T00:00:00Z" for day in DAYS]
    require([row["hour_utc"] for row in values] == expected_dates, "unexpected Wikimedia hours")
    for field in ("gzip_sha256", "uint32_le_sha256"):
        digests = [row[field] for row in values]
        require(len(set(digests)) == 8 and all(re.fullmatch(r"[a-f0-9]{64}", h) for h in digests),
                "missing or repeated fixture fingerprints")
    sizes = {day: int(row["count"]) for day, row in zip(DAYS, values)}
    require(all(n > 0 for n in sizes.values()), "empty fixture")
    return sizes, {r["uint32_le_sha256"] for r in values}


def paired(folder, sizes, expected_answers=None):
    answers = {} if expected_answers is None else expected_answers.copy()
    for worker in WORKERS:
        samples = {}
        for row in rows(folder / f"{worker}.csv"):
            day, round_no = int(row["day"]), int(row["round"])
            require(row["worker"] == worker and day in DAYS and round_no in ROUNDS, "unexpected timing row")
            expected = (sizes[day], *(int(row[k]) for k in
                        ("tail_count", "fitted_estimated_bytes", "q50", "q90", "q99", "q999")))
            require(int(row["n"]) == sizes[day] and answers.setdefault(day, expected) == expected,
                    "timing rows disagree on fixture or exact answers")
            method = row["method"]
            timing = Decimal(row["ns_per_call"])
            group = samples.setdefault((day, round_no), {})
            require(method not in group and timing.is_finite() and timing >= 1000, "duplicate or unresolved timing")
            group[method] = timing
        require(set(samples) == set(product(DAYS, ROUNDS)), "incomplete paired worker")
        ratios = {day: [] for day in DAYS}
        for (day, _), values in samples.items():
            controls = CONTROLS if answers[day][2] <= 128 * 1024 * 1024 else CONTROLS - {"fitted"}
            require(set(values) == controls | {"striped", "vector"}, "strongest comparator set is incomplete")
            ratios[day].append(values["striped"] / min(values[name] for name in controls))
        require(all(median(day) < 1 for day in ratios.values())
                and median([ratio for day in ratios.values() for ratio in day]) <= Decimal("0.9"),
                "the paired speed gate failed")
    return answers


def validate_cap_and_select(root, leaf, language, spec):
    require(leaf == root / "selection/cap-and-select" and language == "python", "unexpected release port")
    port = leaf / "python"
    base = port / "benchmarks"
    for name, digest in PACKAGE_SOURCE.items():
        path = port / name
        require(path.is_file() and path.resolve() == path and sha256(path.read_bytes()).hexdigest() == digest,
                f"package source differs from the benchmarked revision: {name}")
    version = tomllib.loads((port / "pyproject.toml").read_text())["project"]["version"]
    wanted = {"fixtures.csv", "july-fixtures.csv", "results/final-wheel/native-platforms.json",
              "results/final-wheel/local-wheel.json", "CHALLENGE.md", "PACKAGE.md"}
    wanted.update(f"results/{arm}/{worker}.csv" for arm, worker in product(ARMS, WORKERS))
    pins = spec.get("sha256", {})
    require(set(pins) == wanted, "missing evidence pins")
    for name, digest in pins.items():
        path = base / name
        require(path.is_file() and path.resolve() == path and sha256(path.read_bytes()).hexdigest() == digest,
                f"fingerprint disagreement for {name}")
    jan_sizes, jan_digests = fixtures(base / "fixtures.csv", 1)
    july_sizes, july_digests = fixtures(base / "july-fixtures.csv", 7)
    require(not jan_digests & july_digests, "discovery and confirmation overlap")
    paired(base / "results/january-challenge", jan_sizes)
    answers = paired(base / "results/july-confirmation", july_sizes)
    paired(base / "results/final-wheel", july_sizes, answers)
    evidence = json.loads((base / "results/final-wheel/native-platforms.json").read_text())
    local = json.loads((base / "results/final-wheel/local-wheel.json").read_text())
    jobs = evidence["jobs"]
    require(evidence["version"] == version and evidence["native_cpp_sha256"] == KERNEL
            and evidence["revision"] == local["revision"] == BENCHMARKED_REVISION
            and local["consumer"] == "passed"
            and local["arch"] == "ARM64" and local["system"] == "Darwin" and local["kernel_sha256"] == KERNEL,
            "incorrect wheel or consumer identity")
    require(len(jobs) == 6 and {(j["system"], j["architecture"]) for j in jobs if j["consumer"] == "passed"} == CELLS
            and len({j["job_id"] for j in jobs}) == 6,
            "native clean-install matrix is incomplete")
    for artifacts in [local["artifacts"], *(j["artifacts"] for j in jobs)]:
        require(len(artifacts) == 2 and all(re.fullmatch(r"[a-f0-9]{64}", d) for d in artifacts.values())
                and set(artifacts) >= {f"cap_and_select-{version}.tar.gz"}
                and any(name.startswith(f"cap_and_select-{version}-cp312-") and name.endswith(".whl")
                        for name in artifacts), "wrong native distribution inventory")
