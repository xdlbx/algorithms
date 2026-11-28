"""The six-hour worker performs at most one routine check per Chicago calendar date."""
import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from housekeeping import AREAS, TIMEZONE, inspect


def ledger(*records):
    return {"schema": 1, "timezone": TIMEZONE, "checks": [
        {"date": day, "area": area, "result": "checked", "evidence": ["README.md"]} for day, area in records]}


class DailyHousekeeping(unittest.TestCase):
    def test_first_run_skipped_days_and_rotation(self):
        today = date(2026, 11, 28)
        self.assertEqual(inspect(ledger(), today), ("DUE", AREAS[0]))
        self.assertEqual(inspect(ledger(("2026-11-26", AREAS[0])), today), ("DUE", AREAS[1]))
        self.assertEqual(inspect(ledger(("2026-11-28", AREAS[0])), today), ("DONE", AREAS[0]))

    def test_repeated_hour_and_utc_midnight_share_the_chicago_date(self):
        history = ledger(("2026-11-01", AREAS[0]))
        for hour in (6, 7):
            now = datetime(2026, 11, 1, hour, 30, tzinfo=timezone.utc)
            self.assertEqual(inspect(history, now.astimezone(ZoneInfo(TIMEZONE)).date())[0], "DONE")
        monday_utc = datetime(2026, 11, 2, 2, tzinfo=timezone.utc)
        self.assertEqual(inspect(history, monday_utc.astimezone(ZoneInfo(TIMEZONE)).date())[0], "DONE")

    def test_no_duplicate_or_future_receipt(self):
        today = date(2026, 11, 28)
        for data in (ledger(("2026-11-28", AREAS[0]), ("2026-11-28", AREAS[1])),
                     ledger(("2026-11-29", AREAS[0])), ledger(("2026-11-28", AREAS[2]))):
            with self.subTest(data=data), self.assertRaises(ValueError):
                inspect(data, today)


if __name__ == "__main__":
    unittest.main()
