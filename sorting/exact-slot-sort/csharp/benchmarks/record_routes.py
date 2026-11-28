"""Predict the candidate's prefix/index path independently from each raw record stream."""
import argparse
import csv
import io
from pathlib import Path

from design import HERE, rows
from fixtures.common import slot_route


def evidence(root):
    output = io.StringIO()
    table = csv.writer(output, lineterminator="\n")
    table.writerow(("id", "index_bits", "route", "first_collision_zero_based"))
    for r in rows("records.csv"):
        raw = (root / r["input"]).read_bytes()
        n = int(r["n"])
        if len(raw) != 100 * n:
            raise ValueError(f"Truncated record fixture {r['id']}")
        bits = (n - 1).bit_length()
        prefix_mask = ~((1 << bits) - 1)
        keys = [(int.from_bytes(raw[i*100:i*100+8], "big") & prefix_mask) | i for i in range(n)]
        route, collision = slot_route(keys)
        table.writerow((r["id"], bits, route, "" if collision is None else collision))
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    actual = evidence(args.fixtures)
    if args.verify:
        if actual != (HERE / "fixtures/record-routes.csv").read_text():
            raise SystemExit("Record route certificate differs")
        print("Verified all four prefix/index routes.")
    else:
        print(actual, end="")
