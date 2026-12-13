"""t677u punto 2 · orden de Sander 13-dic-2026: GBP Bank Return parado desde el 02-12 con 31 series retenidas.

Causa (nuestra): la BoE cambió la cabecera de la columna de referencia del Weekly Report de «2 December 2026» a «09-12-2026» en la edición
del 9-dic-2026 (https://www.bankofengland.co.uk/weekly-report/2026/9-december-2026, publicada el 10-dic, leída el 13-dic-2026) y
parse_edition la rechazaba («first column is '09-12-2026', expected '9 December 2026'»). Arreglo permanente: se aceptan los dos formatos
y se compara la fecha; otra edición sigue rechazada. Fixture fija: ingest/fixtures/t677u/weekly_report_9-december-2026.html (t634u)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from .weekly_web_gbp import _head_date, merge_and_control, parse_edition

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "gbp.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "ingest" / "fixtures" / "t677u" / "weekly_report_9-december-2026.html").read_text(encoding="utf-8")
# Cifras de la página oficial del 9-dic-2026 (£mn), leídas el 13-dic-2026
EXPECTED = {"RPWB56A": 663200.0, "RPWB55A": 102066.0, "RPWB67A": 154230.0, "RPWB69A": 97131.0,
            "RPWZOQ4": 31863.0, "RPWZ4TL": 12583.0, "RPWZ4TM": 488149.0}


class WeeklyReportNewHeader(unittest.TestCase):
    def test_head_formats(self):
        self.assertEqual(_head_date("09-12-2026"), date(2026, 12, 9))
        self.assertEqual(_head_date("2 December 2026"), date(2026, 12, 2))
        self.assertEqual(_head_date("02 December 2026"), date(2026, 12, 2))
        for bad in ("31-02-2026", "Dec 9 2026", "", "2026-12-09"):
            self.assertIsNone(_head_date(bad), bad)

    def test_9_december_edition_parses(self):
        self.assertEqual(parse_edition(PAGE, date(2026, 12, 9), CFG), EXPECTED)

    def test_other_edition_still_refused(self):
        for ref in (date(2026, 12, 2), date(2026, 12, 16)):
            with self.assertRaises(ValueError):
                parse_edition(PAGE, ref, CFG)

    def test_merge_fills_9_december_with_its_real_date(self):
        iadb = {code: [("2026-12-02", 1.0)] for code in list(EXPECTED) + ["RPWZ4TJ", "RPWB72A"]}
        merged = {code: list(rows) for code, rows in iadb.items()}
        with tempfile.TemporaryDirectory() as hist:
            control = merge_and_control(CFG, iadb, merged, hist, date(2026, 12, 13),
                                        fetch=lambda ref, cfg: (parse_edition(PAGE, ref, cfg), "ok"))
        self.assertEqual(control["reference"], "2026-12-09")
        for code, value in EXPECTED.items():
            self.assertEqual(dict(merged[code])["2026-12-09"], value, code)
        self.assertEqual(dict(merged["RPWZ4TJ"])["2026-12-09"], EXPECTED["RPWB69A"])  # misma línea ILTR
        self.assertNotIn("2026-12-09", dict(merged["RPWB72A"]))  # Ways and Means no está en la página: sin estimar


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(WeeklyReportNewHeader))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
