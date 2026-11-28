"""Validate the frozen .NET sorting study and regenerate its tables from raw worker receipts."""
import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from statistics import median

import design

HERE = Path(__file__).resolve().parent
PRIMARY_IDS = ("pbbs-randomSeq-1000000", "pbbs-randomSeq-10000000-window-8000000-1000000")
FULL_IDS = {"pbbs-randomSeq-10000000", "pbbs-exptSeq-10000000"}
CANDIDATES = {"keys": "exact", "records": "record-exact"}
SIBLINGS = {"sibling-one-spill"}
RUNTIME_FIELDS = ("runtime", "version", "dynamic_code", "arch", "os", "server_gc", "clock_hz",
                  "startup_ms", "registry_ticks", "warm_ticks", "fixture_ticks", "pid",
                  "methods_keys", "methods_records")
OBS_FIELDS = ("mode", "worker", "task", "position", "round", "id", "kind", "n", "method",
              "calls", "ticks", "managed_bytes", "route", "input_sha256", "output_sha256")
VAL_FIELDS = ("mode", "worker", "id", "records", "sha256", "generator_crc", "valsort_crc", "exit", "status")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(raw, label, minimum=0):
    require(isinstance(raw, str) and re.fullmatch(r"0|[1-9][0-9]*", raw), f"Invalid {label}: {raw!r}")
    value = int(raw)
    require(value >= minimum, f"{label} is below {minimum}")
    return value


def csv_rows(path, fields):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == fields, f"Bad CSV header in {path}")
        for row in reader:
            require(None not in row and None not in row.values(), f"Bad CSV record in {path}")
            yield row


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expected_task(worker):
    return "correctness" if worker == "check" else "timing"


def runtime(directory, mode):
    facts = {}
    for line in (directory / "runtime.tsv").read_text(encoding="utf-8-sig").splitlines():
        fields = line.split("\t")
        require(len(fields) == 2 and fields[0] not in facts and fields[1], f"Invalid runtime key in {directory}")
        facts[fields[0]] = fields[1]
    require(set(facts) == set(RUNTIME_FIELDS), f"Runtime fields differ in {directory}")
    major = "11" if mode == "jit11" else "10"
    require(facts["version"].split(".")[0] == major and facts["runtime"] == ".NET " + facts["version"],
            f"Wrong .NET version in {directory}")
    expected_dynamic = "False" if mode == "aot10" else "True"
    require(facts["dynamic_code"] == expected_dynamic and facts["server_gc"] in ("False", "True"),
            f"Runtime configuration differs in {directory}")
    for key in ("clock_hz", "pid", "registry_ticks", "warm_ticks", "fixture_ticks", "startup_ms"):
        integer(facts[key], key, 0 if key == "startup_ms" else 1)
    for key, methods in (("methods_keys", design.KEYS), ("methods_records", design.RECORDS)):
        require(sorted(facts[key].split("|")) == sorted(methods), f"Unregistered or missing method in {directory}")
    return facts


@dataclass(frozen=True)
class Batch:
    calls: int
    elapsed_ns: Fraction
    allocated: Fraction
    resolved: bool


def observation(row, identity, hz, fixture):
    mode, worker, position, rnd, fid, method = identity
    task = expected_task(worker)
    expected = {"mode": mode, "worker": worker, "task": task, "position": str(position), "round": str(rnd),
                "id": fid, "kind": fixture["kind"], "n": str(fixture["n"]), "method": method,
                "input_sha256": fixture["input_sha256"], "output_sha256": fixture["expected_sha256"],
                "route": fixture["expected_route"] if method == CANDIDATES[fixture["kind"]] else "Control"}
    for field, value in expected.items():
        require(row[field] == value, f"{mode}/{worker}/{position}: {field} differs, expected {value!r}, got {row[field]!r}")
    ticks = integer(row["ticks"], "ticks", 1)
    calls = integer(row["calls"], "calls", 1)
    allocated = integer(row["managed_bytes"], "managed_bytes")
    resolved = ticks * 4000 >= hz
    if task == "timing":
        require(1 <= calls <= 16 and (resolved or calls == 16), f"{mode}/{worker}/{position}: invalid batch stop")
    else:
        require(calls == 1 and fid in FULL_IDS and fixture["n"] == 10_000_000, "Invalid ten-million-key check")
    return Batch(calls, Fraction(ticks * 1_000_000_000, hz * calls), Fraction(allocated, calls), resolved)


def validate_fixture_metadata(cases):
    for fixture in cases.values():
        for field in ("input_sha256", "expected_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", fixture[field]), f"Invalid {field} in {fixture['id']}")
        require(fixture["expected_route"] in design.ROUTES.values(), "Unknown route in fixture inventory")
    require({i for i, f in cases.items() if f["purpose"] == "correctness"} == FULL_IDS, "Full PBBS inputs missing")
    require([cases[i]["stage"] for i in PRIMARY_IDS] == ["discovery", "confirmation"], "Wrong PBBS primary stages")
    pbbs = {r["id"]: r for r in design.rows("pbbs-checks.csv")}
    require(set(pbbs) == {i for i, f in cases.items() if f["suite"] == "pbbs"}, "Missing official PBBS reference")
    for fid, r in pbbs.items():
        require(r["serial_radix_exit"] == r["isort_check_exit"] == "0" and int(r["n"]) == cases[fid]["n"],
                f"Official reference failed for {fid}")
        parent = f"pbbs-{r['generator']}-{r['parent_n']}"
        require(r["parent_sha256"] == cases[parent]["input_sha256"], f"Incorrect PBBS parent for {fid}")
    nas = {(r["class_id"], int(r["iteration"])): r for r in design.rows("nas-checks.csv")}
    for fid, f in cases.items():
        if f["suite"] == "nas":
            _, cls, iteration = fid.split("-")
            r = nas[cls, int(iteration)]
            require(r["official_verification"] == "SUCCESSFUL" and r["probes_verified"] == "5" and
                    int(r["n"]) == f["n"] and len(f["probes"].split("|")) == 5, f"NASA probes failed for {fid}")
    return cases


def check_valsort(raw, cases):
    references = {r["id"]: r for r in design.rows("record-checks.csv")}
    ids = {i for i, f in cases.items() if f["kind"] == "records"}
    require(set(references) == ids, "Record generator references differ from the manifest")
    expected = {(m, w, i) for m in design.MODES for w in design.WORKERS for i in ids}
    seen = set()
    for row in csv_rows(raw / "valsort.csv", VAL_FIELDS):
        key = (row["mode"], row["worker"], row["id"])
        require(key in expected and key not in seen, f"Unexpected/duplicate valsort receipt {key}")
        seen.add(key)
        f, ref = cases[row["id"]], references[row["id"]]
        require(ref["generator_exit"] == ref["valsort_exit"] == "0" and ref["complete_record_multiset"] == "matched"
                and ref["bytes_per_record"] == "100" and ref["records"] == str(f["n"]), f"Bad record reference {key}")
        require(row["status"] == "verified" and row["exit"] == "0" and row["records"] == str(f["n"])
                and row["sha256"] == f["expected_sha256"], f"Unverified actual record output {key}")
        require(row["generator_crc"] == row["valsort_crc"] == ref["generator_crc"] == ref["valsort_crc"],
                f"Record CRC mismatch {key}")
    require(seen == expected, "Missing valsort output receipts")
    return len(seen)


def read_processes(raw, cases):
    samples, processes, checks = defaultdict(dict), [], []
    expected_dirs = {f"{m}-{w}" for m in design.MODES for w in (*design.WORKERS, "check")}
    found = {p.parent.name for p in raw.glob("*/observations.csv.gz")}
    require(expected_dirs == found, f"Missing or extra process observations: {sorted(expected_dirs ^ found)}")
    for mode in design.MODES:
        for worker in (*design.WORKERS, "check"):
            task = expected_task(worker)
            directory = raw / f"{mode}-{worker}"
            facts = runtime(directory, mode)
            hz = int(facts["clock_hz"])
            schedule = design.order(mode, worker, task)
            files = {name: sha(content) for name, content in design.job_files(mode, worker, task).items()}
            receipt = (directory / "schedule.sha256").read_text().splitlines()
            expected_receipt = [f"{files[name]}  {name}" for name in sorted(files)]
            require(receipt == expected_receipt, f"Wrong frozen schedule or job inventory digest in {directory}")
            digest = files["order.tsv"]
            rows = list(csv_rows(directory / "observations.csv.gz", OBS_FIELDS))
            require(len(rows) == len(schedule), f"Observation count differs in {directory}")
            counts = Counter(schedule)
            expected = {(r, i, m) for i, f in cases.items() if f["purpose"] == task
                        for m in (design.KEYS if f["kind"] == "keys" else design.RECORDS)
                        for r in ((1, 2, 3) if task == "timing" else (0,))}
            require(set(counts) == expected and max(counts.values()) == 1, "Design schedule has missing or duplicate rows")
            calls = 0
            for pos, ((rnd, fid, method), row) in enumerate(zip(schedule, rows)):
                batch = observation(row, (mode, worker, pos, rnd, fid, method), hz, cases[fid])
                calls += batch.calls
                if task == "timing":
                    samples[mode, worker, fid, method][rnd] = batch
                else:
                    checks.append({k: row[k] for k in ("mode", "worker", "id", "n", "method", "calls", "route",
                                                        "input_sha256", "output_sha256")})
            processes.append(dict(mode=mode, worker=worker, task=task, batches=len(rows), calls=calls,
                                  schedule_sha256=digest, **facts))
    require(len({(p["arch"], p["os"]) for p in processes}) == 1, "Workers disagree on host/architecture")
    for mode in design.MODES:
        ps = [p for p in processes if p["mode"] == mode]
        require(len({(p["version"], p["clock_hz"], p["server_gc"]) for p in ps}) == 1,
                f"Workers disagree on setup for {mode}")
    return samples, processes, checks


def scalar(value):
    if isinstance(value, Fraction):
        return format(float(value), ".12g")
    if isinstance(value, bool):
        return int(value)
    return value


def choice(values):
    minimum = min(values.values())
    tied = sorted(m for m, v in values.items() if v == minimum)
    return tied[0], minimum, "|".join(tied)


def compare(base, candidate, batches):
    """Use exact rational batch means; the strongest control may change every round."""
    rnds = (1, 2, 3)
    metrics, medians = [], {}
    for method, by_round in batches.items():
        times = [by_round[r].elapsed_ns for r in rnds]
        medians[method] = mid = median(times)
        role = "candidate" if method == candidate else ("sibling" if method in SIBLINGS else "independent")
        route = base["route"] if method == candidate else "Control"
        metrics.append({**base, "method": method, "route": route, "role": role, "median_ns": mid,
                        "ns_per_item": mid / base["n"], "median_managed_bytes": median([by_round[r].allocated for r in rnds]),
                        "min_ns": min(times), "max_ns": max(times), "rounds": 3,
                        "resolved": all(by_round[r].resolved for r in rnds),
                        **{f"round{r}_ns": by_round[r].elapsed_ns for r in rnds},
                        **{f"round{r}_calls": by_round[r].calls for r in rnds}})
    rival_values = {m: v for m, v in medians.items() if m != candidate}
    independent = {m: v for m, v in rival_values.items() if m not in SIBLINGS}
    fastest, fastest_ns, tied = choice(independent)
    all_fastest, all_ns, all_tied = choice(rival_values)
    cn = medians[candidate]
    ratio = cn / fastest_ns
    both = {candidate, *independent}
    resolved = all(batches[m][r].resolved for m in both for r in rnds)
    fields, wins = {}, 0
    for r in rnds:
        name, best, names = choice({m: batches[m][r].elapsed_ns for m in independent})
        fraction = batches[candidate][r].elapsed_ns / best
        wins += int(fraction < 1)
        fields.update({f"round{r}_ratio": fraction, f"round{r}_fastest": name, f"round{r}_tied": names})
    # PLAN requires every timing in the primary setting to resolve, including its sibling sensitivity.
    all_resolved = all(b.resolved for by_round in batches.values() for b in by_round.values())
    pair = dict(base, candidate=candidate, fastest=fastest, ratio=ratio, **fields,
                round_wins=wins, margin_pass=(ratio <= Fraction(9, 10) and wins == 3 and all_resolved),
                all_fastest=all_fastest, all_ratio=cn / all_ns, candidate_ns=cn, fastest_ns=fastest_ns,
                resolved=all_resolved, independent_resolved=resolved, fastest_tied=tied, all_fastest_tied=all_tied)
    pair["ratio_exact"] = str(ratio)
    return metrics, pair


def summaries(cases, samples):
    methods, pairs = [], []
    for mode in design.MODES:
        for worker in design.WORKERS:
            for fid, f in sorted(cases.items()):
                if f["purpose"] != "timing":
                    continue
                names = design.KEYS if f["kind"] == "keys" else design.RECORDS
                base = {k: f[k] for k in ("id", "kind", "suite", "stage", "n")}
                base.update(mode=mode, worker=worker, route=f["expected_route"])
                m, p = compare(base, CANDIDATES[f["kind"]], {k: samples[mode, worker, fid, k] for k in names})
                methods.extend(m)
                pairs.append(p)
    by_case = defaultdict(list)
    for p in pairs:
        by_case[p["mode"], p["id"]].append(p)
    groups = []
    for rows in by_case.values():
        r = rows[0]
        rs = [v["ratio"] for v in rows]
        names = Counter(v["fastest"] for v in rows)
        groups.append({**{k: r[k] for k in ("mode", "id", "kind", "suite", "stage", "n")}, "workers": len(rows),
                       "median_ratio": median(rs), "min_ratio": min(rs), "max_ratio": max(rs),
                       "worker_wins": sum(v["ratio"] < 1 for v in rows), "round_wins": sum(v["round_wins"] for v in rows),
                       "passing_workers": sum(v["margin_pass"] for v in rows),
                       "resolved_workers": sum(v["resolved"] for v in rows),
                       "fastest_counts": "|".join(f"{k}:{n}" for k, n in sorted(names.items()))})
    return methods, pairs, groups


def table(out, name, rows):
    require(rows, f"Refusing to write empty table {name}")
    with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: scalar(v) for k, v in row.items()})


def validate_build(build, processes, allow_rebuild):
    pins = json.loads((HERE / "toolchains.json").read_text())
    catalog = pins["official_toolchains"]
    versions = {m: catalog["runtime11.json" if m == "jit11" else "sdk.json"]["runtime"] for m in design.MODES}
    require(build["versions"] == versions and all(p["version"] == versions[p["mode"]] for p in processes),
            "Runtime version does not match the pinned SDK/runtime")
    require(build["environment"] == {"DOTNET_TieredCompilation": "1", "DOTNET_TieredPGO": "1",
                                     "PARLAY_NUM_THREADS": "1"}, "Unexpected tiering or PBBS thread environment")
    require(bool(build["os"]) and bool(build["workers"]) and bool(build["machine"]), "Missing CPU/host description")
    require(all(p["arch"].lower() == build["machine"].lower() for p in processes), "Runtime/host CPUs differ")
    roles = {"package": "package", "package_il": "installed_package_il", "assembly": "jit_driver",
             "aot": "aot_driver", "library": "native_controls", "valsort": "valsort"}
    digests = build["sha256"]
    require(set(digests) == set(roles) | {"dotnet10", "dotnet11", "jit_runtimeconfig", "jit_deps"}
            and all(re.fullmatch("[0-9a-f]{64}", s) for s in digests.values()), "Missing or malformed build digest")
    if not allow_rebuild:
        require(build["machine"].lower() == pins["host"]["machine"], "Published CPU family differs")
        for role, pin in roles.items():
            require(digests[role] == pins["artifacts_sha256"][pin], f"Published {role} binary digest differs")


def analyze(raw, out, allow_rebuild=False):
    cases = validate_fixture_metadata(design.fixtures())
    build_path = raw / "build.json"
    build = json.loads(build_path.read_text())
    require(isinstance(build, dict) and build, "Missing build identity")
    samples, processes, checks = read_processes(raw, cases)
    validate_build(build, processes, allow_rebuild)
    vs = check_valsort(raw, cases)
    methods, pairs, groups = summaries(cases, samples)
    primary = [p for p in pairs if p["mode"] == "jit10" and p["id"] in PRIMARY_IDS]
    arms = {(p["worker"], p["id"]) for p in primary}
    require(arms == {(w, i) for w in design.WORKERS for i in PRIMARY_IDS} and len(primary) == 4, "Incomplete primary")
    require(len(checks) == 90 and vs == 24, "Incomplete correctness evidence")
    accepted = sum(p["margin_pass"] for p in primary)
    verdict = {
        "primary": ".NET 10 JIT, PBBS randomSeq scaled and held-out window, two fresh workers",
        "artifact_validation": "local rebuild, binaries unpinned" if allow_rebuild else "published binary identities",
        "primary_pass": accepted == 4, "eligible_arms": accepted, "required_arms": 4,
        "timing_batches": sum(p["batches"] for p in processes if p["task"] == "timing"),
        "timing_calls": sum(p["calls"] for p in processes if p["task"] == "timing"),
        "correctness_10m_calls": len(checks), "verified_valsort_outputs": vs, "modes": list(design.MODES),
        "timing_fixtures": len({p["id"] for p in pairs}), "worker_fixture_cells": len(pairs),
        "all_resolved_cells": sum(p["resolved"] for p in pairs), "build_receipt_sha256": sha(build_path.read_bytes()),
        "rule": "Median candidate/control time at most 9/10; strictly faster than every independent control in each paired round; every timed batch in the cell resolved.",
        "ratio_definition": "Candidate median of three per-call batch means divided by the minimum independent-control median. Round ratios use each round's minimum independent control.",
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("methods", methods), ("pairs", pairs), ("groups", groups), ("primary", primary),
                       ("processes", processes), ("correctness", checks)):
        table(out, name, data)
    (out / "decision.json").write_text(json.dumps(verdict, indent=2) + "\n")
    return verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--local-rebuild", action="store_true",
                        help="Allow fresh binary hashes; mark results as a separate local replication")
    args = parser.parse_args()
    print(json.dumps(analyze(args.raw, args.out, args.local_rebuild), indent=2))


if __name__ == "__main__":
    main()
