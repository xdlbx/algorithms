"""Measure digit widths of otherwise recognized openings in hash-verified groups."""
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

opening = re.compile(rb'^\{"id":"([0-9]+)","type":"[^"\\\x00-\x1f]{0,64}"')


def widths(oracle_path, group_directory):
    oracle = json.loads(oracle_path.read_text())
    widths = collections.Counter()
    unrecognized = 0
    for group in oracle["groups"]:
        data = (group_directory / f'{group["group"]}.ndjson').read_bytes()
        if hashlib.sha256(data).hexdigest() != group["sha256"]:
            raise ValueError(f'{oracle["phase"]} group {group["group"]} digest mismatch')
        for line in data.split(b'\n'):
            if not line:
                continue
            result = opening.match(line)
            if result:
                widths[len(result[1])] += 1
            else:
                unrecognized += 1
    if sum(widths.values()) + unrecognized != oracle["records"]:
        raise ValueError("record count mismatch")
    return {"phase": oracle["phase"], "compressed_sha256": oracle["compressed_sha256"],
            "records_by_id_width": dict(sorted(widths.items())), "other_opening": unrecognized}


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("usage: opening_widths.py MARCH_ORACLE MARCH_GROUPS OCTOBER_ORACLE OCTOBER_GROUPS")
    paths = [Path(p) for p in sys.argv[1:]]
    print(json.dumps([widths(*paths[:2]), widths(*paths[2:])], indent=2))
