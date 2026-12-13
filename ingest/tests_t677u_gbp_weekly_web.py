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

import re

from .weekly_web_gbp import _cells, _head_date, alert_lines, edition_url, merge_and_control, parse_edition

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "gbp.json").read_text(encoding="utf-8"))
FIXT = ROOT / "ingest" / "fixtures" / "t680u"
PAGE = (FIXT / "weekly_report_2026_9-december-2026.html").read_text(encoding="utf-8")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
# Cifras de la página oficial del 9-dic-2026 (£mn), leídas el 13-dic-2026
EXPECTED = {"RPWB56A": 663200.0, "RPWB55A": 102066.0, "RPWB67A": 154230.0, "RPWB69A": 97131.0,
            "RPWZOQ4": 31863.0, "RPWZ4TL": 12583.0, "RPWZ4TM": 488149.0,
            "RPWZ4TN": 26686.0, "RPWB59A": 28154.0}  # t680u: también desde la web


class WeeklyReportNewHeader(unittest.TestCase):
    def test_head_formats(self):
        self.assertEqual(_head_date("09-12-2026"), date(2026, 12, 9))
        self.assertEqual(_head_date("2 December 2026"), date(2026, 12, 2))
        self.assertEqual(_head_date("02 December 2026"), date(2026, 12, 2))
        self.assertEqual(_head_date("12 08 2026"), date(2026, 8, 12))
        self.assertEqual(_head_date("03 December 2025"), date(2025, 12, 3))
        self.assertEqual(_head_date("09-09-2026"), date(2026, 9, 9))
        for bad in ("31-02-2026", "Dec 9 2026", "", "2026-12-09", "12/08/2026"):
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


class T680uAllFormats(unittest.TestCase):
    """t680u (orden de Sander 13-dic-2026): una fixture fija por formato de cabecera ya usado por la BoE; la fecha leída debe ser la de
    la URL de la edición (la URL es la referencia). Fixtures leídas de bankofengland.co.uk el 13-dic-2026."""
    FORMATS = {"weekly_report_2025_3-december-2025.html": "03 December 2025", "weekly_report_2026_2-december-2026.html": "2 December 2026",
               "weekly_report_2026_9-september-2026.html": "09-09-2026", "weekly_report_2026_9-december-2026.html": "09-12-2026",
               "weekly_report_2026_12-august-2026.html": "12 08 2026"}

    def test_header_date_equals_url_date(self):
        for fn, head_txt in self.FORMATS.items():
            year, slug = re.match(r"weekly_report_(\d{4})_(.+)\.html", fn).groups()
            d, mon, y = re.match(r"(\d+)-([a-z]+)-(\d{4})", slug).groups()
            ref = date(int(y), MONTHS.index(mon) + 1, int(d))
            page = (FIXT / fn).read_text(encoding="utf-8")
            table = re.findall(r"<table.*?</table>", page, re.S)[0]
            head = next(r for r in (_cells(x) for x in re.findall(r"<tr.*?</tr>", table, re.S)) if len(r) >= 3 and r[1])
            with self.subTest(fixture=fn):
                self.assertEqual(head[1], head_txt)
                self.assertEqual(_head_date(head[1]), ref)
                self.assertTrue(edition_url(ref, CFG).endswith("/%s/%s" % (year, slug)))
                self.assertGreaterEqual(len(parse_edition(page, ref, CFG)), 7)

    def test_unreadable_header_is_loud(self):
        page = PAGE.replace("09-12-2026", "2026/12/09", 1)
        with self.assertRaises(ValueError) as cm:
            parse_edition(page, date(2026, 12, 9), CFG)
        self.assertTrue(str(cm.exception).startswith("UNREADABLE_HEADER"))
        iadb = {"RPWB56A": [("2026-12-02", 1.0)]}
        with tempfile.TemporaryDirectory() as hist:
            control = merge_and_control(CFG, iadb, {k: list(v) for k, v in iadb.items()}, hist, date(2026, 12, 13),
                                        fetch=lambda ref, cfg: (None, "UNREADABLE_HEADER test"))
        self.assertEqual([b["code"] for b in control["breaches"]], ["GBP_WEEKLY_HEADER_UNREADABLE"])
        self.assertTrue(alert_lines(control) and "GBP_WEEKLY_HEADER_UNREADABLE" in alert_lines(control)[0])

    def test_iadb_wins_on_common_date_and_difference_alerts(self):
        web = dict(EXPECTED, RPWZ4TN=26687.0)
        iadb = {code: [("2026-12-09", v)] for code, v in EXPECTED.items()}
        merged = {k: list(v) for k, v in iadb.items()}
        with tempfile.TemporaryDirectory() as hist:
            control = merge_and_control(CFG, iadb, merged, hist, date(2026, 12, 13), fetch=lambda ref, cfg: (web, "ok"))
        self.assertEqual(dict(merged["RPWZ4TN"])["2026-12-09"], 26686.0)  # manda el IADB
        self.assertEqual([(b["code"], b["series"]) for b in control["breaches"]], [("GBP_WEEKLY_CONTROL_BREACH", "RPWZ4TN")])
        self.assertEqual(len(alert_lines(control)), 1)

    def test_dash_is_never_zero(self):
        web = parse_edition(PAGE, date(2026, 12, 9), CFG)
        self.assertNotIn("RPWZ4TK", web)


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(WeeklyReportNewHeader))
    r2 = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(T680uAllFormats))
    if not r2.wasSuccessful():
        return 1
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
