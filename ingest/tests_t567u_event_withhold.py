"""Scheduled observations, withholding and honest handling of unavailable calendars."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import event_freshness as events
from . import publish_clean as publication


ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 7)


class EventWithholdTests(unittest.TestCase):
    def test_series(self):
        synthetic = {"publish_rule": {"vote_inputs": {"fiscal": ["synthetic"]}}, "event_freshness": {
            "margin": {"business_days": 1, "origin": "synthetic"}, "series": {
                "fiscal.derived.synthetic": {"schedule": "synthetic"},
            },
        }}
        samples = [
            (synthetic, "fiscal.derived.synthetic", "synthetic"),
            (self.config("aud"), "fiscal.derived.tib_settled", "tib_settled"),
            (self.config("nzd"), "fiscal.series.bond_tender_volume", "bond_tender"),
            (self.config("cad"), "central_bank.derived.term_repo_matured", "term_matured"),
        ]
        for cfg, path, schedule in samples:
            block, section, key = path.split(".")
            reading = {"status": "stale", "calendar_status": "stale", "date": "2026-11-30",
                       "value": 42, "label": "Scheduled operation", "label_en": "Scheduled operation"}
            for day, stale, unknown in (("2026-12-14", False, False), ("2026-12-04", True, False),
                                        ("2026-12-07", False, False), (None, False, True)):
                with self.subTest(path=path, day=day):
                    blocks = {block: {"signals": {}, section: {
                        key: deepcopy(reading), "regular": deepcopy(reading),
                    }}}
                    calendars = {schedule: events.schedule([{"date": day}], "date")}
                    notices = events.apply(cfg, blocks, calendars, TODAY)
                    self.assertEqual(path in notices, unknown)
                    row = blocks[block][section][key]
                    self.assertEqual(row.get("calendar_unknown", False), unknown)
                    if unknown:
                        self.assertTrue(row["calendar_unknown_en"])
                    quality = {"generated_at": TODAY.isoformat(), "event_calendars": notices}
                    gated = publication.vote_gate(cfg, blocks)
                    if cfg is synthetic:
                        self.assertEqual(bool(gated), stale)
                    with TemporaryDirectory() as root:
                        publication.publish(cfg, blocks, quality, root, "test", gated)
                    self.assertEqual(key not in blocks[block][section], stale)
                    self.assertNotIn("regular", blocks[block][section])
                    if stale:
                        record = next(r for r in quality["retenidas"] if r["clave"] == key)
                        self.assertIn(day, record["causa"])
                        self.assertIn("the source has not published", record["causa_en"])

    def test_announced_operation_survives_calendar_rollover(self):
        with TemporaryDirectory() as root:
            archive = str(Path(root) / "operations.json")
            first = {"bond": events.schedule([{"date": "2026-12-04"}], "date")}
            new = {"bond": events.schedule([{"date": "2026-12-14"}], "date")}
            events.keep_announcements(archive, first, date(2026, 12, 1))
            schedules = events.keep_announcements(archive, new, TODAY)
            self.assertEqual(schedules["bond"]["dates"], ["2026-12-04", "2026-12-14"])

    def test_aofm_tender_and_settlement_are_distinct(self):
        notice = """
        <h2>Treasury Indexed Bonds</h2><table>
          <tr><th>Tender Date</th><td>Thursday, 10 December 2026</td></tr>
          <tr><th>Settlement Date</th><td>Monday, 14 December 2026</td></tr>
        </table>
        """
        rows = events.australian_notices(notice)["tib"]
        self.assertEqual(events.schedule(rows, "held")["dates"], ["2026-12-10"])
        self.assertEqual(events.schedule(rows, "settled")["dates"], ["2026-12-14"])

    @staticmethod
    def config(currency):
        return json.loads((ROOT / "config" / f"{currency}.json").read_text())


if __name__ == "__main__":
    unittest.main()
