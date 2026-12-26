"""Horas de Malabo del calendario (orden de Sander, 26-dic-2026: «OK PROCEDE», corregir las horas del euro).
Malabo no cambia de hora (UTC+1). Fráncfort: misma hora en invierno, una más en verano. Nueva York: seis menos en invierno, cinco en verano."""
import json
import os
import re
import unittest
from datetime import datetime, timedelta, timezone

from . import engine as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _calendar(ccy, now):
    with open(os.path.join(ROOT, "config", ccy + ".json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    return getattr(E, "_calendar_" + ccy)(cfg, cfg.get("calendar", {}), now)


class MalaboHours(unittest.TestCase):
    def test_known_hours(self):
        self.assertEqual(E._fra("2026-12-29", "15:00"), "15:00 Frankfurt (15:00 WAT)")
        self.assertEqual(E._fra("2027-07-22", "14:15"), "14:15 Frankfurt (13:15 WAT)")
        self.assertEqual(E._et("2027-01-27", "14:00"), "14:00 ET (20:00 WAT)")
        self.assertEqual(E._et("2027-03-17", "14:00"), "14:00 ET (19:00 WAT)")  # New York changes two weeks before Europe

    def test_h41_window_kept(self):
        for day, text in ((datetime(2026, 12, 26, tzinfo=timezone.utc), "22:30 → 02:30 WAT"), (datetime(2027, 7, 1, tzinfo=timezone.utc), "21:30 → 01:30 WAT")):
            self.assertTrue(any(text in i["title"] for i in _calendar("usd", day)["upcoming"]))

    def test_every_row_all_year(self):
        """Fixed hour differences written here on purpose, not computed with the same tool as the code."""
        def summer(day, a, b):
            return a <= day < b
        rows = 0
        for step in range(0, 360, 15):
            now = datetime(2026, 12, 26, 8, tzinfo=timezone.utc) + timedelta(days=step)
            for ccy, a, b, winter in (("usd", "2027-03-14", "2027-11-07", 6), ("eur", "2027-03-28", "2027-10-31", 0)):
                for i in _calendar(ccy, now)["upcoming"]:
                    m = re.match(r"(\d\d):(\d\d) \w+ \((\d\d):(\d\d) WAT\)$", i["time_local"] or "")
                    if not m:
                        self.assertNotIn("WAT", i["time_local"] or "")
                        continue
                    h, mi, wh, wm = map(int, m.groups())
                    gap = winter - (1 if summer(i["date"], a, b) else 0)
                    self.assertEqual((wh, wm), ((h + gap) % 24, mi), (ccy, i["date"], i["time_local"]))
                    rows += 1
        self.assertGreater(rows, 200)

    def test_no_malabo_hour_written_by_hand(self):
        with open(os.path.join(ROOT, "ingest", "engine.py"), encoding="utf-8") as fh:
            src = fh.read()
        src = src.split('def _at(')[0] + src.split('def _et(')[1]
        self.assertEqual(re.findall(r"\d\d:\d\d WAT", src), [])

    def test_zurich_note(self):
        with open(os.path.join(ROOT, "config", "chf.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
        note = E._calendar_chf(cfg, cfg.get("calendar", {}), datetime(2026, 12, 26, tzinfo=timezone.utc), {})["wat_offset_note"]
        self.assertEqual(note, "Zurich = WAT + 1h (CEST) / + 0h (CET)")


if __name__ == "__main__":
    unittest.main()
