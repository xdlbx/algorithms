"""Collect and cross-check the six catalog worker records from GitHub Actions text logs."""
import argparse
import json
from pathlib import Path
import re
import sys

from check import LABELS, PORTS, SKIP_NATIVE


def require(ok, message):
    if not ok:
        raise ValueError(message)


def collect(lines, run=None, commit=None):
    found = {}
    for line in lines:
        m = re.search(r"\bCATALOG_RECEIPT (\{.*\})\s*$", line)
        if not m:
            continue
        receipt = json.loads(m[1])
        label = receipt["label"]
        arch = LABELS.get(label)
        require(label not in found and arch, "Unexpected, failed or repeated worker " + label)
        require(receipt["arch"] == receipt["python_arch"] == receipt["runner_arch"] == arch,
                "Runner/CPU/Python mismatch for " + label)
        target_cpu = "aarch64" if arch == "ARM64" else "x86_64"
        target_os = {"ubuntu": "unknown-linux-gnu", "windows": "pc-windows-msvc", "macos": "apple-darwin"}[label.split("-")[0]]
        require(receipt["target"] == target_cpu + "-" + target_os and receipt["python_probe"] and receipt["compiler"]
                and receipt["cargo"], "Incomplete native toolchain evidence in " + label)
        require(receipt["python"] == "3.13.17" and (not label.startswith("windows") or receipt["linker"]),
                "Unexpected CPython or missing Windows linker for " + label)
        require(re.fullmatch(r"[0-9a-f]{40}", receipt["commit"]) and re.fullmatch(r"[1-9]\d*", str(receipt["run"]))
                and re.fullmatch(r"[1-9]\d*", str(receipt["attempt"])), "Missing GitHub source/run identity")
        for key in ("rust_ports", "python_ports"):
            ports = receipt[key]
            require(set(ports) == set(PORTS), f"Missing or unexpected {key} in {label}")
            for port, row in ports.items():
                require(isinstance(row["passed"], int) and row["passed"] > 0 and row["version"]
                        and all(re.fullmatch(r"[0-9a-f]{64}", row[k]) for k in ("sources_sha256", "manifest_sha256")),
                        f"Invalid {key} test evidence for {port} on {label}")
                if key == "rust_ports":
                    require(row["native_test_executables"] > 0 and all(isinstance(row[k], int) and row[k] >= 0 for k in
                            ("doc_passed", "doc_ignored", "ignored")), f"Incomplete Rust results {label}/{port}")
                else:
                    expected = [SKIP_NATIVE] if port == "intervals/rank-raster-profile" else []
                    require(row["skipped"] == expected, f"Unregistered Python skip {label}/{port}")
        found[label] = receipt
    require(set(found) == set(LABELS), "Missing workers: " + ", ".join(sorted(set(LABELS) - set(found))))
    identities = {(r["commit"], str(r["run"]), str(r["attempt"])) for r in found.values()}
    require(len(identities) == 1, "Mixed workflow runs, attempts or revisions")
    revision, number, _ = next(iter(identities))
    require((not run or number == run) and (not commit or revision == commit), "Requested run or revision differs")
    for key in ("rust_ports", "python_ports"):
        for port in PORTS:
            source_ids = {tuple(r[key][port][f] for f in ("version", "manifest_sha256", "sources_sha256"))
                          for r in found.values()}
            require(len(source_ids) == 1, f"Workers tested different {key} source for {port}")
    return [found[label] for label in LABELS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", help="require this GitHub workflow run ID")
    parser.add_argument("--commit", help="require this full source revision")
    parser.add_argument("logs", nargs="*", type=Path, help="plain text log files; default is standard input")
    args = parser.parse_args()
    if args.logs:
        lines = (line for path in args.logs for line in path.read_text(encoding="utf-8-sig").splitlines())
    else:
        lines = sys.stdin
    print(json.dumps(collect(lines, args.run, args.commit), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
