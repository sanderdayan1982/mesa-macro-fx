"""GBP t603u: Weekly Report publication calendar and DMO rejection log."""
import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from . import providers
from .calendar_gbp import weekly_report_freshness, weekly_report_lag, weekly_report_publication

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
ORIGIN = "Decisión de Sander del 8-dic-2026 (t603u)"


class WeeklyReportCalendar(unittest.TestCase):
    def test_editions_published_the_next_business_day(self):
        for reference, published in (("2026-11-18", "2026-11-19"), ("2026-12-02", "2026-12-03")):
            with self.subTest(reference=reference):
                self.assertEqual(weekly_report_publication(date.fromisoformat(reference), CFG).isoformat(), published)

    def test_christmas_new_year_exception_table(self):
        self.assertEqual(weekly_report_publication(date(2025, 12, 31), CFG).isoformat(), "2026-01-08")
        self.assertEqual(weekly_report_publication(date(2025, 12, 24), CFG).isoformat(), "2026-01-08")
        # an ordinary week next to the holidays follows the general rule
        self.assertEqual(weekly_report_publication(date(2025, 12, 17), CFG).isoformat(), "2025-12-18")
        clock = CFG["t597u"]["weekly_report_clock"]
        self.assertIn(ORIGIN, clock["origin"])
        self.assertIn(ORIGIN, clock["exceptions_origin"])
        for day, entry in clock["exceptions"].items():
            self.assertEqual(date.fromisoformat(day).weekday(), clock["reference_weekday"], day)
            self.assertTrue(entry["source"].startswith("https://www.bankofengland.co.uk/weekly-report/"), day)
        self.assertNotIn("2026-12-23", clock["exceptions"])
        self.assertNotIn("2026-12-30", clock["exceptions"])

    def test_england_and_wales_holidays_cover_the_weeks_used(self):
        from .calendar_gbp import uk_holidays
        closed = set(uk_holidays(CFG))
        for day in ("2025-04-18", "2026-12-25", "2026-12-28", "2027-03-26", "2027-12-27", "2027-12-28"):
            self.assertIn(day, closed)
        self.assertIn(ORIGIN, CFG["calendar"]["uk_bank_holidays_origin"])

    def test_stale_only_after_expected_date_plus_one_business_day(self):
        # last datum 2-dic: next edition (9-dic) expected 10-dic; stale after Friday 11-dic
        for today, status in (("2026-12-10", "fresh"), ("2026-12-11", "fresh"), ("2026-12-14", "stale")):
            with self.subTest(today=today):
                freshness = weekly_report_freshness(date(2026, 12, 2), date.fromisoformat(today), CFG)
                self.assertEqual(freshness["status"], status)
                self.assertEqual(freshness["next_publication"], "2026-12-10")
                lag = weekly_report_lag("2026-12-02", date.fromisoformat(today), CFG)
                self.assertEqual(lag["status"] == "LAG", status == "stale")

    def test_new_year_edition_published_on_8_january(self):
        # last datum 17-dec-2025; the 24 and 31-dec editions appear together on 8-jan-2026, grace through 9-jan
        for today, status in (("2026-01-08", "fresh"), ("2026-01-09", "fresh"), ("2026-01-12", "stale")):
            with self.subTest(today=today):
                freshness = weekly_report_freshness(date(2025, 12, 17), date.fromisoformat(today), CFG)
                self.assertEqual((freshness["status"], freshness["next_publication"]), (status, "2026-01-08"))
        # on 8-jan the 7-jan edition is published too (ordinary Thursday); 31-dec data are then inside the margin
        lag = weekly_report_lag("2025-12-31", date(2026, 1, 8), CFG)
        self.assertEqual((lag["status"], lag["reference_date"], lag["published"]), ("WITHIN_MARGIN", "2026-01-07", "2026-01-08"))
        self.assertEqual(weekly_report_lag("2026-01-07", date(2026, 1, 8), CFG)["status"], "CURRENT")
        # the edition of 31-dec itself was published on 8-jan, not before
        self.assertEqual(weekly_report_publication(date(2025, 12, 31), CFG).isoformat(), "2026-01-08")
        before = weekly_report_lag("2025-12-17", date(2026, 1, 5), CFG)
        self.assertEqual((before["status"], before["reference_date"]), ("CURRENT", "2025-12-17"))


class DmoRejectionLog(unittest.TestCase):
    TOKEN = "SYNTHETIC-TOKEN-0000"

    def test_captcha_page_is_not_stored(self):
        page = ("<head><title>ShieldSquare Captcha</title><script>var __uzdbm_1 = '%s';</script>" % self.TOKEN).encode()
        with tempfile.TemporaryDirectory() as folder:
            raw = os.path.join(folder, "logs", "gbp", "raw")
            with patch("ingest.providers_chf._http", return_value=page), \
                    patch("ingest.providers_nzd._http", return_value=page), \
                    patch("ingest.providers.time.sleep"):
                provider = providers.DmoProvider(raw_dir=raw)
                for kind in ("d21e", "d22d", "d1a", "d1c"):
                    with self.assertRaises(providers.ProviderError):
                        provider.fetch(kind) if kind != "d1c" else self.fetch_d1c(provider)
            names = [name for _, _, files in os.walk(folder) for name in files]
            self.assertFalse([name for name in names if "rejected" in name], names)
            log = Path(raw).parent / "dmo_rejections.log"
            lines = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 8)
            self.assertNotIn(self.TOKEN, "\n".join(lines))
            for line in lines:
                self.assertRegex(line, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ url=https://[^ ?#]+ http=200 bytes=%d sha256=[0-9a-f]{16} REJECTED$" % len(page))
            for blob in Path(folder).rglob("*"):
                if blob.is_file():
                    self.assertNotIn(self.TOKEN.encode(), blob.read_bytes())

    @staticmethod
    def fetch_d1c(provider):
        with patch("ingest.providers.os.path.exists", return_value=False):
            return provider.fetch("d1c")


if __name__ == "__main__":
    unittest.main()
