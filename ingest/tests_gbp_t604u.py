"""GBP t604u: coupons out of net issuance; BoE Weekly Report web page as source with IADB as control."""
import csv
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from . import ops_gbp
from .blocks_gbp_v04 import coupons_card, net_issuance_card
from .weekly_web_gbp import annotate, edition_url, merge_and_control, parse_edition

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
FIX = ROOT / "ingest/fixtures/t604u"
# t680u (OWNER 13-dic-2026): RPWZ4TN y RPWB59A también desde la web del BoE
WEB_CODES = ("RPWB56A", "RPWB55A", "RPWB67A", "RPWB69A", "RPWZOQ4", "RPWZ4TL", "RPWZ4TM", "RPWZ4TN", "RPWB59A")
ORIGIN = "Decisión de Sander del 8-dic-2026 (t604u)"


def iadb_fixture():
    with (FIX / "iadb_weekly_2026-12-08.csv").open(encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    head = rows[0]
    out = {code: [] for code in head[1:]}
    for row in rows[1:]:
        day = datetime.strptime(row[0], "%d %b %Y").date().isoformat()
        for code, cell in zip(head[1:], row[1:]):
            if cell:
                out[code].append((day, float(cell)))
    return out


class Coupons(unittest.TestCase):
    def test_net_issuance_has_no_coupons(self):
        days = ["2026-12-01", "2026-12-02"]
        net = ops_gbp.net_issuance_private([("2026-12-01", 100.0)], [("2026-12-02", 40.0)], [("2026-12-02", 10.0)],
                                           [("2026-12-01", 5.0)], days)
        self.assertEqual(net, [("2026-12-01", -95.0), ("2026-12-02", 30.0)])

    def test_coupon_series_own_label_sign_and_window(self):
        sessions = [("2026-12-0%d" % d, 0.0) for d in (1, 2, 3, 4, 7)]
        card = coupons_card(CFG, [("2026-12-03", 120.5), ("2026-11-20", 999.0)], sessions)
        self.assertEqual(card["label_es"], "Cupones de gilts al sector privado (pieza 1, gasto en intereses; + = inyección)")
        self.assertEqual((card["value"], card["date"]), (120.5, "2026-12-07"))
        self.assertEqual(card["sign"], "+ = injection")
        self.assertTrue(card["display_only"])
        self.assertEqual(CFG["t604u"]["coupons"]["origin"], ORIGIN)
        self.assertNotIn("coupons", net_issuance_card(CFG, sessions)["equivalence_note"].split(";")[0])

    def test_f4_cites_coupons_apart(self):
        from . import narrative
        blocks, regime, prev, calendar, alerts = narrative.load("gbp", str(ROOT))
        fiscal = blocks["fiscal"]["derived"]
        issuance = fiscal["net_issuance"]
        fiscal["gilt_coupons_private_5d"] = dict(issuance, value=1234.0, label_en=CFG["t604u"]["coupons"]["label_en"],
                                                 label_es=CFG["t604u"]["coupons"]["label_es"])
        for lang, word in (("es", "Cupones de gilts al sector privado"), ("en", "Gilt coupons to the private sector")):
            f4 = narrative.build("gbp", blocks, regime, prev, None, calendar, alerts, lang=lang)["daily_log"]["F4"]
            self.assertIn(word, f4)
            self.assertIn("1" + ("," if lang == "es" else ".") + "2 bn", f4)
        fiscal["gilt_coupons_private_5d"]["value"] = 0.0
        f4 = narrative.build("gbp", blocks, regime, prev, None, calendar, alerts, lang="en")["daily_log"]["F4"]
        self.assertNotIn("Gilt coupons", f4)


class WeeklyReportWeb(unittest.TestCase):
    PAGE = (FIX / "weekly_report_2-december-2026.html").read_text(encoding="utf-8")

    def test_url_and_config(self):
        self.assertEqual(edition_url(date(2026, 12, 2), CFG), "https://www.bankofengland.co.uk/weekly-report/2026/2-december-2026")
        spec = CFG["t604u"]["weekly_report_web"]
        self.assertEqual(spec["tolerance_m"]["value"], 0)
        self.assertIn(ORIGIN, spec["tolerance_m"]["origin"])
        self.assertEqual(tuple(spec["rows"]), WEB_CODES)

    def test_2_december_web_equals_iadb(self):
        web = parse_edition(self.PAGE, date(2026, 12, 2), CFG)
        self.assertEqual(set(web), set(WEB_CODES))
        iadb = iadb_fixture()
        for code in WEB_CODES:
            self.assertEqual(dict(iadb[code])["2026-12-02"], web[code], code)
        self.assertEqual(dict(iadb["RPWZ4TJ"])["2026-12-02"], web["RPWB69A"])
        self.assertEqual(web["RPWB56A"], 656074.0)

    def test_wrong_edition_is_refused(self):
        with self.assertRaises(ValueError):
            parse_edition(self.PAGE, date(2026, 11, 25), CFG)

    def run_merge(self, iadb_raw, web_values, today=date(2026, 12, 4)):
        merged = {code: list(rows) for code, rows in iadb_raw.items()}
        with tempfile.TemporaryDirectory() as hist:
            control = merge_and_control(CFG, iadb_raw, merged, hist, today, fetch=lambda ref, cfg: (web_values, "ok"))
        return merged, control

    def test_web_fills_before_iadb_and_iadb_controls(self):
        web = parse_edition(self.PAGE, date(2026, 12, 2), CFG)
        iadb = iadb_fixture()
        lagging = {code: [row for row in rows if row[0] < "2026-12-02"] for code, rows in iadb.items()}
        merged, control = self.run_merge(lagging, web)
        self.assertEqual(dict(merged["RPWB56A"])["2026-12-02"], 656074.0)
        self.assertEqual(dict(merged["RPWZ4TJ"])["2026-12-02"], web["RPWB69A"])
        self.assertNotIn("2026-12-02", dict(merged["RPWB72A"]))  # Ways and Means is not on the page: no estimate
        self.assertEqual(control["web_dates"]["RPWB56A"], "2026-12-02")
        self.assertTrue(all(row["iadb_control_m"] is None for row in control["rows"]))
        self.assertEqual(control["breaches"], [])
        merged, control = self.run_merge(iadb, web)
        self.assertEqual(control["web_dates"], {})
        self.assertTrue(all(row["difference_m"] == 0 for row in control["rows"]))
        self.assertEqual(control["breaches"], [])

    def test_any_difference_raises_the_breach(self):
        web = dict(parse_edition(self.PAGE, date(2026, 12, 2), CFG), RPWB56A=656073.0)
        merged, control = self.run_merge(iadb_fixture(), web)
        [breach] = control["breaches"]
        self.assertEqual((breach["code"], breach["series"], breach["difference_m"]), ("GBP_WEEKLY_CONTROL_BREACH", "RPWB56A", 1.0))

    def test_card_labels(self):
        web = parse_edition(self.PAGE, date(2026, 12, 2), CFG)
        merged, control = self.run_merge(iadb_fixture(), web)
        block = {"series": {"reserves": {"source_id": "RPWB56A", "date": "2026-12-02"}}}
        annotate(block, CFG, control)
        card = block["series"]["reserves"]
        self.assertEqual((card["source_label_en"], card["iadb_control_m"], card["control_difference_m"]),
                         ("source: BoE Weekly Report (web)", 656074.0, 0))
        self.assertIn("IADB control", card["method_en"])
        self.assertEqual(block["weekly_report_web"]["control_label_es"], "control IADB")


if __name__ == "__main__":
    unittest.main()
