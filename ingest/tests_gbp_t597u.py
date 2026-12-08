"""Regression checks for GBP t597u."""
import json
import unittest
from datetime import date, datetime
from pathlib import Path

from .blocks_gbp import build_rates
from .calendar_gbp import sonia_freshness


CFG = json.loads((Path(__file__).resolve().parents[1] / "config" / "gbp.json").read_text())


class SoniaClockTest(unittest.TestCase):
    def test_same_reference_day_as_bank_rate(self):
        output = build_rates(CFG, {
            "IUDSOIA": [("2026-11-04", 3.73), ("2026-11-05", 3.98)],
            "IUDBEDR": [("2026-11-04", 3.75), ("2026-11-06", 4.0)],
        })
        self.assertEqual(output["series"]["overnight_rate"]["reference_date"], "2026-11-05")
        spread = output["derived"]["overnight_minus_policy_bps"]
        self.assertEqual((spread["reference_date"], spread["value"]), ("2026-11-04", -2.0))

    def test_benchmark_and_iadb_clocks_skip_uk_holidays(self):
        last = date(2026, 12, 23)
        before = sonia_freshness(last, datetime.fromisoformat("2026-12-30T09:59:59+00:00"), CFG)
        after = sonia_freshness(last, datetime.fromisoformat("2026-12-30T10:00:00+00:00"), CFG)
        self.assertEqual(before["benchmark_publication_at"], "2026-12-24T09:00:00+00:00")
        self.assertEqual(before["iadb_publication_due_at"], "2026-12-29T10:00:00+00:00")
        self.assertEqual(before["status"], "fresh")
        self.assertEqual(after["status"], "stale")

    def test_summer_uses_london_time(self):
        out = sonia_freshness(date(2026, 8, 27), datetime.fromisoformat("2026-09-01T09:00:00+00:00"), CFG)
        self.assertEqual(out["iadb_publication_due_at"], "2026-09-01T10:00:00+01:00")
        self.assertEqual(out["status"], "fresh")


if __name__ == "__main__":
    unittest.main()
