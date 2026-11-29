"""Verify a GH Archive hour and emit eight local groups plus aggregate metadata."""
import argparse
import gzip
import hashlib
import json
import platform
import time
from pathlib import Path

HOURS = {
    "march": ("16e616ba0db597012a879d045eb047b39d2fc319677545c2746aad5668e0e78a", None),
    "october": ("9c55dfa3c2c7c1bee06296759332490faf0636feb96b518193f69ecf803a3eb4", None),
    "discovery": ("e986bc5d4cedadba20f6d64f8e8fb3b3ff5c17fbaecb5d2a67b7c649bd8a8dbe", [200,227,260,327,309,249,248,331]),
    "confirmation": ("87f1c17a56a04f4b6bd8b2f41a342474d71a3a8b94e9db596575da33dc1f249d", [274,273,284,337,307,326,355,349]),
}
class ObjectPairs(list):
    pass

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=HOURS)
    p.add_argument("archive", type=Path)
    p.add_argument("groups", type=Path)
    args = p.parse_args()
    sha, expected = HOURS[args.phase]
    with args.archive.open("rb") as f:
        hasher = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            hasher.update(chunk)
        digest = hasher.hexdigest()
    if digest != sha:
        raise ValueError("compressed hash mismatch")
    args.groups.mkdir(parents=True, exist_ok=True)
    # Fresh gzip stream; OS page cache is warm after hashing the compressed file.
    t = time.perf_counter_ns()
    with gzip.open(args.archive, "rb") as f:
        records = [f.readline() for _ in range(8 * 4096)]
    elapsed = time.perf_counter_ns() - t
    groups = []
    for group in range(8):
        lines = records[group * 4096 : (group+1) * 4096]
        hits = 0
        layouts = 0
        import re
        pattern = re.compile(rb'^\{"id":"[0-9]{11}","type":"[^"\\\x00-\x1f]{0,64}"')
        for line in lines:
            obj = json.loads(line.decode("utf-8"), object_pairs_hook=ObjectPairs)
            if not isinstance(obj, ObjectPairs):
                raise ValueError("expected an object")
            vals = [v for k,v in obj if k == "type"]
            if len(vals) > 1:
                raise ValueError("duplicate decoded top-level type")
            hits += vals == ["PullRequestEvent"]
            layouts += bool(pattern.match(line))
        if expected is not None and hits != expected[group]:
            raise ValueError(f"group {group} did not match oracle")
        data = b"".join(lines)
        (args.groups / f"{group}.ndjson").write_bytes(data)
        groups.append(dict(group=group, count=hits, bytes=len(data), recognized=layouts,
                           sha256=hashlib.sha256(data).hexdigest()))
    print(json.dumps(dict(phase=args.phase, compressed_sha256=sha, records=len(records),
                          python=platform.python_version(), fresh_gzip_prefix_ns=elapsed,
                          os_page_cache="warm after hashing", groups=groups), indent=2))
if __name__ == "__main__":
    main()
