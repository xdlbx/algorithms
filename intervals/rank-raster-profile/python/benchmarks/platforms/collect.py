"""Read 'gh run view --log' from stdin and emit six validated job receipts."""
import json
import re
import sys

from check import PINS

EXPECTED = {"ubuntu-24.04": "X64", "ubuntu-24.04-arm": "ARM64", "windows-2025": "X64",
            "windows-11-arm": "ARM64", "macos-15-intel": "X64", "macos-15": "ARM64"}


def collect(lines):
    docs = {}
    for line in lines:
        match = re.search(r"\bPLATFORM_RECEIPT (\{.*\})\s*$", line)
        if not match:
            continue
        r = json.loads(match[1])
        label = r["label"]
        arch = EXPECTED[label]
        if label in docs or r["status"] != "passed" or r["runner_arch"] != arch or r["arch"] != arch:
            raise ValueError("duplicate receipt or incorrect runner identity: " + label)
        for lang, (outer, _, inner) in PINS.items():
            result, pkg = r["consumers"][lang], r["releases"][lang]
            if (result["compiled_target_arch"], result["binary_arch"], result["profiles_checked"],
                pkg["archive_sha256"], pkg["package_sha256"]) != (arch, arch, 127, outer, inner):
                raise ValueError(f"{lang} verification failed in {label}")
        docs[label] = r
    if set(docs) != set(EXPECTED):
        raise ValueError("missing native platform receipts: " + ", ".join(sorted(EXPECTED.keys() - docs.keys())))
    if len({(r["run"], r["attempt"], r["commit"]) for r in docs.values()}) != 1:
        raise ValueError("mixed run IDs, attempts or revisions")
    return [docs[k] for k in EXPECTED]


if __name__ == "__main__":
    print(json.dumps(collect(sys.stdin), sort_keys=True, indent=2))
