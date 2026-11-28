"""Offline release decision for the sealed April/November NYC TLC Rank Raster trials."""
from collections import Counter
import csv
from datetime import date
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import median
import struct

PROTOCOL = "rank-raster-tlc-v1"
PIN_FILE = "rank_raster_pins.json"
PIN_SHA256 = "c4175c4bfb685ff18a5a3767154e8c9236020a24269ad5c481b2ec6a50bb1a25"
N = 32768
DAYS = (2, 5, 8, 11, 14, 17, 20, 23)
WIDTHS = (60, 300, 900, 3600)
MONTHS = {"discovery": 4, "confirmation": 11}
BASE = Path("python/benchmarks")
NATIVE = BASE / "native"
RUST = BASE / "rust-study"
LITERAL = RUST / "literal-stream-challenge"
# The frozen Rust runner executes each worker through this host-lock subprocess wrapper.
RUST_LAUNCHER_SHA256 = "9b262dc7fc1aa30c70b542ef4ba4ffd7b637b467f6b62346e49066b72297ac1a"
LITERAL_CONTROLS = frozenset(f"literal{streams}-u16-{kind}" for streams in (4, 8, 16)
                            for kind in ("scalar", "neon"))
NATIVE_CONTROLS = frozenset("""
aligned-prune bank4 bank8 certified-profile component-prune cursor-merge direct event-sweep
hist-prefix hist-tile narrow-bank4 narrow-bank8 rank-hit rolling-bank4 rolling-hist run-block8 run-hist
sliding-envelope sorted-block8 sorted-fill static-hist threshold-windows unpruned
""".split()) | {f"stream{count}-u{bits}{vector}" for count in (4, 8, 16)
               for bits in (16, 32) for vector in ("", "-simd")}
NATIVE_SIBLINGS = frozenset("""
rank-block16 rank-branch rank-compact rank-islands rank-max rank-portable-islands
rank-portable-stream8 rank-repair16 rank-repair32 rank-slide rank-stream8 rank-tile
""".split())
EXPLICIT = frozenset("""
explicit4-u16 explicit4-u32 explicit8-u16 explicit8-u16-simd explicit8-u16-simd-rows
explicit8-u32 explicit8-u32-simd explicit8-u32-simd-rows explicit16-u16 explicit16-u32
""".split())
RUST_CONTROLS = frozenset("""
chronological-dense folded-envelope freq-banks4 freq-banks8 freq-lanes4 freq-lanes8 freq16-special4
freq16-special8 freq16-vector-banks4 freq16-vector1 freq16-vector16 freq16-vector4 freq16-vector8
freq16banks4 freq16x16 freq16x8 frequency-prefix physical point-sweep rank-sectors sorted-fill static-bin-table
""".split())
RUST_SIBLINGS = frozenset("""
rank-branch rank-lanes4 rank-lanes8 rank-max rank-run-ends rank-tile rank16 rank16-skip rank16-special
rank16-vector rank16x16 rank16x8
""".split())


def require(ok, detail):
    if not ok:
        raise ValueError("public release evidence: " + detail)


def physical_file(path):
    require(path.is_file() and path.resolve() == path, f"missing or indirect evidence file {path}")
    return path


def digest(path):
    return sha256(physical_file(path).read_bytes()).hexdigest()


def read_csv(path):
    with physical_file(path).open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def fingerprints(leaf, language):
    path = Path(__file__).resolve().with_name(PIN_FILE)
    require(digest(path) == PIN_SHA256, "changed integrity index for Rank Raster trials")
    inventory = json.loads(path.read_text())
    require(set(inventory) == {"common", "cpp", "java", "rust", "upstream"}, "invalid evidence inventory")
    signed = {**inventory["common"], **inventory[language]}
    upstream = leaf.parent / "peak-pair-profile"
    for base, files in ((leaf, signed), (upstream, inventory["upstream"][language])):
        for relative, expected in files.items():
            require(not Path(relative).is_absolute() and ".." not in Path(relative).parts, "unsafe evidence path")
            require(digest(base / relative) == expected, f"sealed evidence fingerprint mismatch: {relative}")
    return signed


def physical_profile(keys, width):
    """Enumerate every phase and its physical bins using a dense coordinate occupancy prefix."""
    base = keys[0]
    span = keys[-1] - base
    size = span + 1
    prefix = [0] * (size + 1)
    for x in keys:
        prefix[x - base + 1] += 1
    for i in range(1, len(prefix)):
        prefix[i] += prefix[i - 1]
    histogram = Counter()
    # Translation by -base permutes the w phases and preserves their histogram.
    for phase in range(width):
        largest = 0
        for start in range(phase - width, size, width):
            load = prefix[min(start + width, size)] - prefix[max(0, start)]
            if load > largest:
                largest = load
        histogram[largest] += 1
    return "|".join(f"{h}:{histogram[h]}" for h in sorted(histogram))


def public_inputs(leaf):
    corpus = leaf / BASE / "corpus"
    f = corpus / "fixtures"
    manifest = read_csv(f / "manifest.csv")
    answers = read_csv(f / "answers.csv")
    exact = {}
    identities = set()
    for stage, month in MONTHS.items():
        for day in DAYS:
            when = date(2019, month, day)
            ident = when.isoformat()
            path = f"keys/taxi-{ident}.u64le"
            gz = physical_file(f / (path + ".gz"))
            with gzip.open(gz, "rb") as fp:
                raw = fp.read(8 * N + 1)
            require(len(raw) == 8 * N, f"wrong number of events for {ident}")
            sha = sha256(raw).hexdigest()
            require(sha not in identities, f"repeated discovery/confirmation input: {ident}")
            identities.add(sha)
            keys = struct.unpack(f"<{N}Q", raw)
            dayzero = (when - date(1970, 1, 1)).days * 86400
            require(dayzero + 7 * 3600 <= keys[0] <= keys[-1] < dayzero + 86400
                    and all(a <= b for a, b in zip(keys, keys[1:])), f"ticks out of day, range or order: {ident}")
            for w in WIDTHS:
                exact[(stage, ident, w)] = (sha, path, physical_profile(keys, w))
    for records, is_answer in ((manifest, False), (answers, True)):
        seen = set()
        for r in records:
            key = (r["stage"], r["id"], int(r["w"]))
            require(key in exact and key not in seen, "missing, unexpected or duplicate public fixture")
            seen.add(key)
            sha, path, result = exact[key]
            require(r["source"] == "taxi" and r["n"] == str(N), "incorrect public source or size")
            if is_answer:
                require(r["profile"] == result, f"physical-bin oracle mismatch on {key}")
            else:
                require((r["sha256"], r["path"]) == (sha, path), f"wrong fixture bytes on {key}")
        require(seen == exact.keys(), "missing independent calendar date or width")
    return exact


def read_arm(schedule, raw, exact, worker, stage, language, extended, literal=False):
    rust = language == "rust"
    candidate = "rank16-special-skip" if rust else "package-rank"
    independent = RUST_CONTROLS if rust else NATIVE_CONTROLS | (EXPLICIT if extended else set())
    if literal:
        require(rust, "unexpected language in the literal-stream challenge")
        independent = independent | LITERAL_CONTROLS
    siblings = RUST_SIBLINGS if rust else NATIVE_SIBLINGS
    expected_keys = {key for key in exact if key[0] == stage and (not literal or key[2] == 60)}
    seen = set()
    eligible_times = {}
    raw = iter(raw)
    for entry in schedule:
        width = int(entry["w"])
        key = (entry["stage"], entry["id"], width)
        require(key in expected_keys and key not in seen, f"unexpected, crossed or duplicate scheduled date {key}")
        seen.add(key)
        sha, path, profile = exact[key]
        source = "source" if rust else "family"
        answer = "expected" if rust else "profile"
        file_matches = entry["path"] == path if rust else entry["input_file"] == Path(path).name
        require(entry[source] == "taxi" and entry[answer] == profile and file_matches,
                f"schedule does not identify its actual fixture/answer: {key}")
        if rust:
            require(entry["sha256"] == sha, "Rust schedule fixture hash mismatch")
        else:
            require(entry["n"] == str(N) and entry["rep"] == "1", "wrong native fixture size or repeat")
        methods = entry["methods"].split("|")
        rivals = set(independent)
        if rust and width * N > 4_000_000:
            rivals.remove("physical")
        if not rust and width * N > 12_000_000:
            rivals.remove("direct")
        full = rivals | siblings | {candidate}
        require(len(methods) == len(full) and set(methods) == full,
                f"missing, added, repeated or reclassified preregistered comparator: {key}")
        times = {}
        for order, method in enumerate(methods):
            row = next(raw, None)
            require(row is not None and (row["stage"], row["id"], row["w"], row["n"], row[source],
                        row["method"], row["profile"]) == (stage, key[1], str(width), str(N), "taxi", method, profile),
                    f"missing row, wrong method order, date, source or output on {key} at {method}")
            if rust:
                require((row["worker"], row["verified"], row["sha256"]) == (worker, "yes", sha),
                        "wrong Rust worker, input hash or verification status")
            else:
                require(row["language"] == {"cpp": "C++", "java": "Java"}[language] and row["rep"] == "1"
                        and int(row["order"]) == order, "wrong native language, order or repeat")
            ns, calls = int(row["elapsed_ns"]), int(row["calls"])
            require(ns > 0 and calls > 0, "invalid timing observation")
            if rust:
                require(calls >= 5 and ns >= 5_000_000, "incomplete Rust timing batch")
            else:
                require(calls <= 4096 and (ns >= 350_000 or calls == 4096), "incomplete native timing batch")
            if method == candidate or method in rivals:
                times[method] = (Fraction(ns, calls), ns, calls)
        fastest = min(times[m][0] for m in rivals)
        for m in {candidate} | {m for m in rivals if times[m][0] == fastest}:
            ns_per, ns, calls = times[m]
            require(ns_per >= 1000 or (calls >= 16 and ns >= 20000), f"unresolved timing batch: {key} {m}")
        eligible_times[key] = times[candidate][0] / fastest
    require(next(raw, None) is None and seen == expected_keys, "extra observations or missing dates/widths")
    return eligible_times


def passes_arm(ratios):
    require(len(ratios) == 8, "eight independent calendar days required")
    return all(value < 1 for value in ratios) and median(ratios) <= Fraction(9, 10)


def check_literal_schedule(schedule, worker, stage):
    """Reproduce this worker's independently seeded order of dates and algorithms."""
    rng = random.Random(f"yellow-literal-challenge-v1/{stage}/{worker}")
    days = [date(2019, MONTHS[stage], day).isoformat() for day in DAYS]
    rng.shuffle(days)
    require([r["id"] for r in schedule] == days, "wrong worker-specific order of challenge dates")
    for row in schedule:
        methods = sorted(RUST_CONTROLS | LITERAL_CONTROLS | RUST_SIBLINGS | {"rank16-special-skip"})
        rng.shuffle(methods)
        require(row["methods"].split("|") == methods, "wrong worker-specific order of challenge methods")


def check_literal_processes(records):
    """The frozen driver spawns one checked child per row. OS PIDs were not retained."""
    counts = Counter((r["worker"], r["stage"]) for r in records)
    require(counts == Counter((w, s) for w in ("A", "B") for s in MONTHS),
            "missing, repeated or unexpected Rust challenge process")
    for row in records:
        stem = f"results/{row['worker']}-rust-{row['stage']}"
        require((row["raw_file"], row["schedule_file"], row["process_exit_status"])
                == (stem + ".csv", stem + "-schedule.csv", "0"),
                "wrong worker outputs or failed Rust challenge process")


def evaluate(leaf, language, exact, pins):
    rust = language == "rust"
    series = ((RUST / "results", RUST / "packaged-reattest") if rust else
              (NATIVE / "results", NATIVE / "explicit-streams/results"))
    if language == "cpp":
        series += (NATIVE / "packaged-reattest/results",)
    if rust:
        series += (LITERAL / "results",)
        launcher = leaf.parents[1] / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
        require(digest(launcher) == RUST_LAUNCHER_SHA256, "changed Rust challenge process launcher")
        require(str(LITERAL / "processes.csv") in pins, "missing sealed challenge process roster")
        check_literal_processes(read_csv(leaf / LITERAL / "processes.csv"))
    passing = set(WIDTHS)
    raw_ids = set()
    for index, study in enumerate(series):
        literal = study == LITERAL / "results"
        for stage in MONTHS:
            schedules = set()
            for worker in ("A", "B"):
                stem = f"{worker}-{stage}"
                if rust:
                    if literal:
                        stem = f"{worker}-rust-{stage}"
                    schedule = study / (stem + "-schedule.csv")
                    raw = study / (stem + ".csv")
                else:
                    schedule = study / "schedules" / (stem + ".csv")
                    raw = study / f"{worker}-{language}-{stage}.csv"
                require(str(schedule) in pins and str(raw) in pins, "missing sealed worker schedule or timings")
                require(pins[str(raw)] not in raw_ids, "reused timings across workers/stages or reattestation")
                raw_ids.add(pins[str(raw)])
                require(pins[str(schedule)] not in schedules, "independent workers reused the same schedule")
                schedules.add(pins[str(schedule)])
                scheduled = read_csv(leaf / schedule)
                if literal:
                    check_literal_schedule(scheduled, worker, stage)
                ratios = read_arm(scheduled, read_csv(leaf / raw), exact,
                                  worker, stage, language, index >= 1, literal)
                for w in ((60,) if literal else WIDTHS):
                    block = [value for (s, ident, width), value in ratios.items() if width == w]
                    if not passes_arm(block):
                        passing.discard(w)
    return passing


def validate_rank_raster(root, leaf, language, spec):
    require(leaf == root / "intervals/rank-raster-profile" and language in {"cpp", "java", "rust"},
            "algorithm or language outside the frozen Rank Raster native study")
    require(set(spec) == {"protocol", "source", "n", "widths"} and spec["protocol"] == PROTOCOL
            and spec["source"] == "taxi" and type(spec["n"]) is int and spec["n"] == N,
            "unregistered Rank Raster protocol, source, size, or selector")
    widths = spec["widths"]
    require(isinstance(widths, list) and widths and all(type(w) is int and w in WIDTHS for w in widths)
            and widths == sorted(set(widths)), "invalid, duplicate or unsorted claimed widths")
    pins = fingerprints(leaf, language)
    allowed = evaluate(leaf, language, public_inputs(leaf), pins)
    require(set(widths) <= allowed, f"{language} failed primary or strengthened audit at widths {sorted(set(widths)-allowed)}")
