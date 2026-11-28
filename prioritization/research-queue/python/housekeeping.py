"""Report whether the public repository's daily ten-minute housekeeping check is due."""
import argparse
from datetime import date, datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parents[1]
LEDGER = HERE / "housekeeping.json"
TIMEZONE = "America/Chicago"
AREAS = ("guides-and-comparators", "releases-and-installation",
         "tests-and-reproduction", "queue-and-contributor-usability")


def inspect(ledger, today):
    if ledger.get("timezone") != TIMEZONE or ledger.get("schema") != 1:
        raise ValueError("Expected schema 1 with Chicago calendar dates")
    history = ledger["checks"]
    if not isinstance(history, list):
        raise ValueError("Expected an ordered list of completed checks")
    previous = None
    for index, item in enumerate(history):
        checked = date.fromisoformat(item["date"])
        if (previous and checked <= previous) or checked > today:
            raise ValueError("Dates must increase, with one receipt per local day and no future receipts")
        if item["area"] != AREAS[index % len(AREAS)]:
            raise ValueError(f"Wrong rotation for {checked}")
        if not isinstance(item.get("result"), str) or not item["result"].strip():
            raise ValueError(f"Missing outcome for {checked}")
        if not isinstance(item.get("evidence"), list) or not item["evidence"] or not all(
            isinstance(e, str) and e.strip() for e in item["evidence"]
        ):
            raise ValueError(f"Missing evidence for {checked}")
        previous = checked
    if previous == today:
        return "DONE", history[-1]["area"]
    return "DUE", AREAS[len(history) % len(AREAS)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--due", action="store_true", help="report today's status and rotating focus")
    mode.add_argument("--check", action="store_true", help="validate the dated audit history")
    args = parser.parse_args()
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    ledger = json.loads(LEDGER.read_text())
    status, area = inspect(ledger, today)
    if args.check:
        print(f"Verified {len(ledger['checks'])} dated housekeeping receipts.")
    else:
        print(f"{status}\t{today.isoformat()}\t{area}")


if __name__ == "__main__":
    main()
