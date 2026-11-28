"""Recompute the canonical 360 catalog source-correctness cells from public job receipts."""
import argparse
import ast
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re

from check import test_module
import collect as rust_python
import other

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
# The public workflow identity and exact normalized raw bytes are sealed after collection.
PINS = {
    "rust-python.json": ("46175614531", "1", "8386cc3844484399277c91781fd27a71288ec94f",
                         "1d857ac2627a4013b4a80453b200a36a6d12aea13139f4cc573ed51c75ce0ba0"),
    "other.json": ("46177048542", "1", "04653b77c46cab7649125b21c6f45ba98a6ffc3f", "b07dad356a8e0530367b4b04b533d407b9798b98c10b7839b55163c772151d69"),
}
LABELS = ("ubuntu-24.04", "ubuntu-24.04-arm", "windows-2025", "windows-11-arm", "macos-15-intel", "macos-15")
# Public Actions REST job IDs, in LABELS order. Each row links its exact worker.
JOBS = {
    "46175614531": dict(zip(LABELS, (141073476289, 141073476336, 141073476298,
                                    141073476304, 141073476130, 141073476434))),
    "46177048542": dict(zip(LABELS, (141078009687, 141078009654, 141078009616,
                                    141078009627, 141078009597, 141078009457))),
}
NAMES = {"cpp": "C++", "csharp": "C#", "go": "Go", "java": "Java", "javascript": "JavaScript",
         "python": "Python", "ruby": "Ruby", "rust": "Rust", "swift": "Swift"}
FIELDS = ("algorithm", "language", "platform", "status", "suite", "tests_passed", "count_unit", "declared_skips",
          "reason", "source_revision", "run_id", "attempt", "run_url", "job_url", "native_arch", "toolchain", "source_set_sha256",
          "manifest_sha256", "evidence_detail")
STATUSES = ("passed", "failed", "unavailable", "partial")


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def unique_pairs(pairs):
    d = {}
    for key, value in pairs:
        demand(key not in d, f"Duplicate JSON field {key}")
        d[key] = value
    return d


def load_raw(name):
    run, attempt, commit, digest = PINS[name]
    demand(re.fullmatch(r"[1-9]\d*", run) and re.fullmatch(r"[1-9]\d*", attempt)
           and re.fullmatch(r"[a-f0-9]{40}", commit) and re.fullmatch(r"[a-f0-9]{64}", digest),
           f"{name} has no approved final run identity")
    raw = (HERE / name).read_bytes()
    demand(hashlib.sha256(raw).hexdigest() == digest, f"{name} differs from the approved raw evidence")
    jobs = json.loads(raw, object_pairs_hook=unique_pairs)
    demand(isinstance(jobs, list) and len(jobs) == 6, f"Expected six jobs in {name}")
    for j in jobs:
        demand((str(j["run"]), str(j["attempt"]), j["commit"] if name == "rust-python.json" else j["sha"])
               == (run, attempt, commit), f"{name} contains a different run, attempt or revision")
    demand({j["label"] for j in jobs} == set(LABELS), f"Wrong runner coverage in {name}")
    return jobs


def inventory():
    cells = set()
    for p in sorted(ROOT.glob("*/*/python/paper/eligibility.json")):
        m = json.loads(p.read_text(), object_pairs_hook=unique_pairs)
        leaf = p.parents[2]
        demand(leaf.name == m["algorithm"], f"{p}: algorithm name differs")
        for lang in m["entries"]:
            demand(lang in NAMES and (leaf / lang).is_dir(), f"Unsupported port: {leaf.name}/{lang}")
            cells.add((leaf.relative_to(ROOT).as_posix(), lang))
    demand(len(cells) == 60 and len({p for p, _ in cells}) == 10, "Expected 60 ports across ten manifests")
    return cells


def common(port, lang, job, revision):
    run = str(job["run"])
    job_id = JOBS[run][job["label"]]
    job_url = f"https://github.com/xdlbx/algorithms/actions/runs/{run}/job/{job_id}"
    if "job_id" in job:
        demand(str(job["job_id"]) == str(job_id), "GitHub job ID does not match the hosted runner")
    if "job_url" in job:
        demand(job["job_url"] == job_url, "GitHub job URL mismatch")
    return dict(algorithm=port.split("/")[1], language=lang, platform=job["label"], status="passed", suite="",
                tests_passed="", count_unit="", declared_skips="", reason="", source_revision=revision,
                run_id=job["run"], attempt=job["attempt"], run_url=f"https://github.com/xdlbx/algorithms/actions/runs/{job['run']}/attempts/{job['attempt']}",
                job_url=job_url, native_arch=rust_python.LABELS[job["label"]], toolchain="", source_set_sha256="", manifest_sha256="",
                evidence_detail="")


def python_and_rust(raw, catalog):
    # The original collector verifies source digests, the complete native triple,
    # CPython version/probe, Windows linker and the registered exception.
    jobs = rust_python.collect(["CATALOG_RECEIPT " + json.dumps(j) for j in raw])
    out = []
    for j in jobs:
        for lang in ("rust", "python"):
            entries = j[f"{lang}_ports"]
            demand(set(entries) == {p for p,l in catalog if l == lang}, f"Unexpected {lang} port set")
            for port, entry in entries.items():
                r = common(port, lang, j, j["commit"])
                r.update(source_set_sha256=entry["sources_sha256"], manifest_sha256=entry["manifest_sha256"])
                if lang == "python":
                    r.update(tests_passed=entry["passed"], count_unit="unittest methods",
                             suite="CPython unittest " + test_module(port),
                             toolchain="CPython " + j["python"],
                             declared_skips="; ".join(entry["skipped"]), evidence_detail=j["python_probe"])
                    if port.endswith("/mean-width-pair-sort"):
                        r["reason"] = "Pure source suite; separate test_native_loader module outside this panel."
                    elif entry["skipped"]:
                        r["reason"] = "Optional shared-library test skipped by the pure source suite."
                else:
                    r.update(tests_passed=entry["passed"] + entry["doc_passed"], count_unit="tests and doctests",
                             suite="cargo test --locked --offline --release --lib --tests and --doc",
                             toolchain=j["compiler"] + " / " + j["target"],
                             evidence_detail=f"{entry['passed']} unit/integration; {entry['doc_passed']} doc; {entry['native_test_executables']} native test binaries")
                    if entry["ignored"] or entry["doc_ignored"]:
                        r.update(declared_skips=f"{entry['ignored']} unit/integration and {entry['doc_ignored']} doc ignored")
                out.append(r)
    return out


def count_match(pattern, text):
    match = re.search(pattern, text, re.M | re.I)
    demand(match, "No positive test count for " + text[:150])
    n = int(match[1].replace(",", ""))
    demand(n > 0, "Empty suite in " + text[:150])
    return n


def validate_detail(lang, slug, detail):
    """Return the measured assertion unit and any skips reported inside a passing command."""
    demand(isinstance(detail, str) and detail, f"Missing {lang} test completion for {slug}")
    if lang == "java":
        status = {label: int(n) for n, label in re.findall(r"(\d+) tests (found|skipped|started|aborted|successful|failed)", detail)}
        demand(set(status) == {"found", "skipped", "started", "aborted", "successful", "failed"}
               and status["successful"] > 0 and not status["aborted"] and not status["failed"]
               and status["started"] == status["successful"] and status["found"] == status["started"] + status["skipped"],
               "Inconsistent JUnit totals " + detail)
        return status["successful"], "JUnit methods", f"{status['skipped']} JUnit methods" if status["skipped"] else ""
    if lang == "go":
        n = count_match(r"(\d+) passing tests", detail)
        found = re.search(r"skipped=(\[.*?\]);", detail)
        demand(found, "Go skip evidence missing")
        skips = ast.literal_eval(found[1])
        demand(isinstance(skips,list) and all(isinstance(x, str) for x in skips), "Invalid Go skips")
        return n, "Go test functions", "; ".join(skips)
    if lang == "javascript":
        n = count_match(r"\bpass\s+(\d+)", detail)
        for name in ("fail", "cancelled"):
            demand(re.search(r"\b" + name + r"\s+0\b", detail), "Unsuccessful JavaScript result")
        counts = [f"{m[1]} {m[2]}" for m in re.finditer(r"\b(skipped|todo)\s+([1-9]\d*)", detail)]
        return n, "node:test cases", "; ".join(counts)
    if lang in ("csharp", "swift"):
        n = count_match(r"(\d[\d,]*) exhaustive (?:unsigned-boundary |input )?arrays", detail)
        demand(n == 9331, f"Unexpected {lang} exhaustive corpus")
        return n, "exhaustive arrays (plus consumer/route assertions)", ""
    if lang == "cpp":
        if "test.cpp returned exit 0" in detail or "100% tests passed" in detail:
            return 1, "native test executable", ""
        n = count_match(r"(\d[\d,]*) (?:complete |physical |differential |exhaustive |direct )", detail)
        return n, "reported differential cases (plus boundary assertions)", ""
    patterns = [(r"(\d[\d,]*) Ruby inputs", "sort inputs"),
                (r"(\d[\d,]*) occupancy comparisons", "occupancy comparisons"),
                (r"(\d[\d,]*) direct-binning cases", "direct-binning inputs (plus extremes and validation)"),
                (r"(\d[\d,]*) differential inputs", "differential inputs (plus boundary assertions)")]
    for pattern, unit in patterns:
        if re.search(pattern, detail):
            return count_match(pattern, detail), unit, ""
    raise ValueError("Unrecognized Ruby completion " + detail[:180])


def expected_suite(slug, lang, label, arch):
    # The hosted worker selected its Swift entry using its own OS.
    if lang == "swift":
        if label == "windows-2025":
            return "swift build -c release --product MeanWidthPairSortChecks; native PE executable"
        return "swift run -c release MeanWidthPairSortChecks"
    return other.suite_name(slug, lang, arch)


def other_languages(jobs, catalog):
    expected = {p + "/" + l for p,l in catalog if l not in ("python", "rust")}
    out = []
    for j in jobs:
        label = j["label"]
        arch = rust_python.LABELS[label]
        demand(j["schema"] == 1 and j["system"] == {"ubuntu": "Linux","windows": "Windows","macos": "Darwin"}[label.split("-")[0]]
               and all(other.arch(j[k]) == arch for k in ("runner_arch", "native_arch", "expected_arch")),
               f"{label}: runner/host inconsistency")
        demand(not j.get("error") and set(j["ports"]) == expected and set(j["tools"]) == set(other.LANGUAGES),
               f"{label}: incomplete port or tool inventory")
        counts = Counter(r["status"] for r in j["ports"].values())
        demand(dict(counts) == j["counts"] and j["exit"] == int(bool(counts["failed"])),
               f"{label}: inconsistent worker exit or totals")
        for key, entry in j["ports"].items():
            cat, slug, lang = key.split("/")
            r = common(cat + "/" + slug, lang, j, j["sha"])
            info = j["tools"][lang]
            status, suite = entry["status"], entry["suite"]
            demand(status in {"passed","failed","skipped"} and suite == expected_suite(slug, lang, label, arch),
                   f"{label}/{key}: unknown suite or outcome")
            r.update(status={"passed":"passed","failed":"failed","skipped":"unavailable"}[status],
                     suite=suite, reason=entry.get("reason", ""))
            if "status" in info:
                demand(info["status"] in ("skipped","failed") and status == info["status"] and r["reason"],
                       f"{label}/{key}: tool status disagrees")
            else:
                demand(info["version"] and info["executable"] and other.arch(info["target"]) == arch
                       and (lang != "go" or other.arch(info["host"]) == arch)
                       and (lang != "java" or info["junit_sha256"] == other.JUNIT_SHA),
                       f"{label}/{key}: unusable native toolchain")
                demand(other.arch(entry["target"]) == arch, f"{label}/{key}: per-port architecture mismatch")
                r["toolchain"] = info["version"] + " / " + info["target"]
            if status == "passed":
                demand(not r["reason"] and "status" not in info, f"{label}/{key}: contradictory success")
                detail = entry["detail"]
                amount, unit, skipped = validate_detail(lang, slug, detail)
                if lang == "swift" and label == "windows-2025":
                    demand("PE machine 0x8664" in detail, "Missing native Windows x64 Swift PE evidence")
                r.update(tests_passed=amount, count_unit=unit, declared_skips=skipped,
                         evidence_detail=" ".join(detail.split()))
                if skipped:
                    r.update(status="partial", reason="The successful command also reported skipped tests.")
                elif lang == "ruby" and slug == "rank-raster-profile":
                    r["reason"] = "Pure Ruby source tested; optional native binding outside this command."
                elif lang == "csharp":
                    r["reason"] = "Offline source consumer covers both public methods; NuGet packaging and xUnit outside this command."
            else:
                demand(r["reason"] and not entry.get("detail"), f"{label}/{key}: invalid non-pass")
            out.append(r)
    return out


def assemble():
    catalog = inventory()
    rows = python_and_rust(load_raw("rust-python.json"), catalog)
    rows.extend(other_languages(load_raw("other.json"), catalog))
    expected = {(p.split("/")[1], l, host) for p,l in catalog for host in LABELS}
    got = {(r["algorithm"],r["language"],r["platform"]) for r in rows}
    demand(got == expected and len(rows) == len(got) == 360, "Duplicate, absent or unregistered matrix cells")
    return sorted(rows, key=lambda r: (r["algorithm"],r["language"],LABELS.index(r["platform"])))


def table_bytes(rows):
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue().encode("utf-8")


def markdown(rows):
    overall = Counter(r["status"] for r in rows)
    counts = ", ".join(f"**{overall[s]} {s}**" for s in STATUSES)
    links = []
    for name, audience in (("rust-python.json","Rust and Python"),("other.json","Other seven languages")):
        run, attempt, commit, _ = PINS[name]
        links.append(f"[{audience} run {run}, attempt {attempt}](https://github.com/xdlbx/algorithms/actions/runs/{run}/attempts/{attempt})")
    body = ["# Native source correctness by platform", "",
            f"Across 60 implementations on six standard GitHub-hosted runners, the 360 outcomes were {counts}. "
            "Each cell covers the source suite named in the detailed CSV. These runs measure correctness and toolchain availability. "
            f"[All cells, counts and limitations](cells.csv) · {' · '.join(links)}", "",
            "A pass means the declared source suite completed on a matching native runner. A partial result records "
            "a successful command with a test skipped inside it. Unavailable means the runner lacked a usable "
            "native toolchain or necessary test prerequisite. Failed means an actual source check or worker prerequisite errored. "
            "The CSV preserves the reason and recorded scope for each cell. One test function can exercise thousands of inputs.", "",
            "The pure CPython Mean Width suite excludes its separate native-loader module. Rank Raster's pure CPython suite "
            "reports its optional shared-library test as a named skip. Its pure Ruby suite also excludes the optional binding. "
            "C# uses the public offline source consumer and an exhaustive unsigned corpus. The run did not exercise NuGet "
            "installation or the separate xUnit project. These explicitly scoped suites retain a pass when their declared "
            "checks complete. [Rust and Python receipts](rust-python.json) · [Other language receipts](other.json)", ""]
    row_index = {(r["algorithm"],r["language"],r["platform"]):r for r in rows}
    status_labels = {"passed": "Pass", "failed":"Fail","unavailable":"Unavailable","partial":"Partial"}
    for algorithm in sorted({r["algorithm"] for r in rows}):
        body.extend(["## " + algorithm.replace("-", " ").title(), "",
                     "| Language | Ubuntu x64 | Ubuntu Arm64 | Windows x64 | Windows Arm64 | macOS x64 | macOS Arm64 |",
                     "|---|---|---|---|---|---|---|"])
        for lang in sorted({r["language"] for r in rows if r["algorithm"] == algorithm}):
            results = [status_labels[row_index[algorithm,lang,p]["status"]] for p in LABELS]
            body.append("| " + " | ".join([NAMES[lang], *results]) + " |")
        body.append("")
    body += ["## Reproduction", "",
             "Run the following from the repository root with Python 3.11 or newer. The generator reads the ten "
             "eligibility manifests for the port inventory and verifies the pinned run IDs, attempts, revisions and "
             "receipt digests. It checks the native architecture, suite completion and completeness of all 360 cells. "
             "The matrix references the two final run attempts. Earlier attempts and separate release or performance "
             "studies have their own evidence and do not supply cells here.", "",
             "```sh", "p=sorting/exact-slot-sort/python/release/platforms",
             'python3 "$p/matrix.py" --check', "```", "",
             "Use the same command without `--check` to regenerate both tables from the pinned public receipts. "
             "[Matrix generator](matrix.py)", ""]
    return "\n".join(body).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the stored outputs byte-for-byte")
    args = parser.parse_args()
    rows = assemble()
    for name, payload in (("cells.csv",table_bytes(rows)),("matrix.md",markdown(rows))):
        path = HERE / name
        if args.check:
            demand(path.read_bytes() == payload, f"Stored {name} differs from the verified receipts")
        else:
            path.write_bytes(payload)
    print("360 unique source correctness cells:", dict(Counter(r["status"] for r in rows)))


if __name__ == "__main__":
    main()
