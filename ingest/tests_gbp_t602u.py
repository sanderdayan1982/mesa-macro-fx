"""GBP own settlement cash and DMO controls from the archived 8-Dec capture."""
import copy
import json
import unittest
from decimal import Decimal
from unittest.mock import patch

from . import ops_gbp
from .fiscal_gbp import attach
from .tests_gbp_t601u import ROOT, gilt_name, pdf_page, remit_amounts, results


class FinancingControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = ROOT / "logs/gbp/raw"
        history = ROOT / "history/gbp"
        cls.cfg = json.loads((ROOT / "config/gbp.json").read_text())
        cls.rows = {
            "d21e": ops_gbp.parse_d21e_xml((raw / "dmo_d21e.xml").read_text()),
            "d22d": ops_gbp.parse_d22d_xml((raw / "dmo_d22d.xml").read_text()),
            "d1a": ops_gbp.parse_d1a_xml((raw / "dmo_d1a.xml").read_text()),
            "gilt_terms": json.loads((history / "_dmo_gilt_terms.json").read_text()),
        }
        cls.archive = ops_gbp.read_d1a_archive(history / "dmo_gilts_in_issue.csv")
        cls.names = {(row["settlement"], row["isin"]): row["name"] for row in cls.rows["d21e"]}
        cls.fiscal = cls.build_fiscal(cls.cfg)
        cls.operations = [op for op in cls.fiscal["financing_operations"]
                          if "2026-09-09" <= op["settlement_date"] <= "2026-12-04"]

    @classmethod
    def build_fiscal(cls, cfg):
        fiscal = {"as_of": "2026-12-07", "series": {}, "derived": {}}
        attach(cfg, fiscal, cls.rows, cls.archive, {}, [], [], "2026-12-08")
        return fiscal

    def test_22_auction_and_tender_controls(self):
        reports = {"auction": results("D2.1A"), "tender": results("D2.1PROF9")}
        operations = [op for op in self.operations if op["kind"] in reports]
        self.assertEqual(len(operations), 22)
        self.assertEqual(sum(Decimal(str(op["dmo_control_m"])) for op in operations), Decimal("55711.22"))
        for op in operations:
            with self.subTest(day=op["settlement_date"], isin=op["isin"]):
                name = self.names[op["settlement_date"], op["isin"]]
                official, price = reports[op["kind"]][op["trade_date"], gilt_name(name)]
                self.assertEqual(Decimal(str(op["dmo_control_m"])), official)
                self.assertEqual(Decimal(str(op["clean_price_per_100"])), price)
                self.assertAlmostEqual(op["difference_m"], op["own_clean_m"] - float(official))
                self.assertEqual(op["tolerance_m"], 1)
                self.assertLessEqual(abs(op["difference_m"]), 1)
                self.assertFalse(op["control_breach"])

    def test_two_syndication_controls(self):
        summary = pdf_page("pr061126")
        september_row = next(line for line in summary.splitlines() if line.startswith("08 September 2026 "))
        september = Decimal(september_row.split()[-1].replace(",", ""))
        self.assertEqual(september, 3979)
        august = remit_amounts("remit_2026-08-12")[1]
        december = remit_amounts("remit_2026-12-03")[1]
        expected = {"GB00BT7J0241": (september, 7.755), "GB00BT7J0134": (december - august - september, 7.204125625)}
        syndications = [op for op in self.operations if op["kind"] == "syndication"]
        self.assertEqual({op["isin"] for op in syndications}, expected.keys())
        self.assertEqual(len(syndications), 2)
        for op in syndications:
            with self.subTest(isin=op["isin"]):
                official, difference = expected[op["isin"]]
                self.assertEqual(op["dmo_control_m"], official)
                self.assertAlmostEqual(op["difference_m"], difference, places=9)
                self.assertAlmostEqual(op["tolerance_m"], op["own_clean_m"] * 0.0025)
                self.assertLessEqual(abs(op["difference_m"]) / op["own_clean_m"], 0.0025)
                self.assertEqual(op["note_es"], "probable comisión de colocación, no publicada")
                self.assertFalse(op["control_breach"])

    def test_tranche_reconciliation_and_remit_route_a(self):
        self.assertEqual(len(self.operations), 24)
        self.assertEqual(self.fiscal["financing_control_breaches"], [])
        clean = sum(op["own_clean_m"] for op in self.operations)
        accrued = sum(op["own_accrued_m"] for op in self.operations)
        settlement = sum(op["own_settlement_m"] for op in self.operations)
        published = sum(Decimal(str(op["dmo_control_m"])) for op in self.operations)
        self.assertAlmostEqual(clean, 63283.16, delta=0.01)
        self.assertAlmostEqual(accrued, 377.092628, places=6)
        self.assertAlmostEqual(settlement, clean + accrued, places=8)
        self.assertAlmostEqual(settlement, 63660.25, delta=0.01)
        self.assertEqual(published, Decimal("63268.22"))
        self.assertAlmostEqual(clean - float(published), 14.94, delta=0.01)
        syndication_difference = sum(op["difference_m"] for op in self.operations if op["kind"] == "syndication")
        self.assertAlmostEqual(syndication_difference, 14.959125625, places=8)
        self.assertAlmostEqual(clean - float(published) - syndication_difference, -0.0194740897, places=8)
        prior_days = {"2026-08-18", "2026-08-25", "2026-09-03"}
        prior = sum(cash for (day, _), (cash, _) in results("D2.1A").items() if day in prior_days)
        adjusted = remit_amounts("remit_2026-12-03")[0] - remit_amounts("remit_2026-08-12")[0] - prior
        self.assertEqual(adjusted, Decimal("63268.90"))
        self.assertLessEqual(abs(adjusted - published), Decimal("1"))

    def test_breach_warns_without_changing_settlement_cash(self):
        cfg = copy.deepcopy(self.cfg)
        day, isin = "2026-09-11", "GB00BWBR1P52"
        control = cfg["t597u"]["treasury_financing"]["dmo_controls"][day][isin]
        control["value"] = 4972.30
        self.assertEqual(self.build_fiscal(cfg)["financing_control_breaches"], [])
        control["value"] = 4972.29
        changed = self.build_fiscal(cfg)
        [breach] = changed["financing_control_breaches"]
        self.assertEqual((breach["code"], breach["date"], breach["isin"], breach["difference_m"]),
                         ("GBP_FINANCING_CONTROL_BREACH", day, isin, 1.01))
        self.assertIn("+1.01", breach["cause_en"])
        self.assertIn("+1,01", breach["cause_es"])
        self.assertEqual(changed["_financing_validation"], self.fiscal["_financing_validation"])
        self.assertEqual(changed["derived"]["net_treasury_financing_weekly"],
                         self.fiscal["derived"]["net_treasury_financing_weekly"])

    def test_clean_control_can_publish_without_accrual_or_bills(self):
        with patch("ingest.fiscal_gbp.accrued_interest", return_value=None), patch.dict(self.rows, d22d=[]):
            fiscal = self.build_fiscal(self.cfg)
        [operation] = [op for op in fiscal["financing_operations"] if op["settlement_date"] == "2026-09-09"]
        self.assertEqual(operation["dmo_control_m"], 3979)
        self.assertEqual(operation["difference_m"], 7.755)
        self.assertIsNone(operation["own_settlement_m"])
        self.assertIsNone(fiscal["derived"]["net_treasury_financing_weekly"]["value"])


class PanelTransparency(unittest.TestCase):
    """Chromium: own-calculation label, official control and difference on the GBP panel (t602u v2)."""

    def test_financing_labels_and_controls(self):
        from functools import partial
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        from threading import Thread
        from playwright.sync_api import sync_playwright
        from .tests_nzd_t557u_panel import RAW

        handler = partial(SimpleHTTPRequestHandler, directory=ROOT)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = driver.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 950})

                def reply(route):
                    suffix = route.request.url.split("/main/", 1)[1].split("?", 1)[0]
                    path = ROOT / suffix
                    if path.is_file():
                        route.fulfill(path=path, headers={"content-type": "application/json", "access-control-allow-origin": "*"})
                    else:
                        route.fulfill(status=404)

                page.route(RAW + "**", reply)
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/gbp/index.html")
                page.wait_for_function("() => document.getElementById('regimePill').textContent !== 'LOADING'")
                page.locator('[data-tab="command"]').click()
                method = "own calculation · DMO method (GBP_21)"
                financing = page.locator('[data-metric="fiscal.net_treasury_financing_weekly"]')
                self.assertIn(method, financing.inner_text())
                operations = page.locator(".card", has=page.get_by_text("Gilt settlement cash (£ million)", exact=True))
                self.assertIn(method, operations.inner_text())
                headers = operations.locator("th").all_text_contents()
                control = headers.index("official control")
                difference = headers.index("Difference (own clean cash minus DMO)")
                gilt_rows = operations.locator("tbody tr")
                first_auction = gilt_rows.filter(has_text="2026-09-11").locator("td").all_text_contents()
                self.assertEqual((first_auction[control], first_auction[difference]), ("4,973.3", "0"))
                first_syndication = gilt_rows.filter(has_text="2026-09-09").locator("td").all_text_contents()
                self.assertEqual((first_syndication[control], first_syndication[difference]), ("3,979", "+7.755"))
                self.assertIn("systematic difference ~0.2 %, probable placement commission (not published)",
                              operations.inner_text())
                self.assertEqual(page.locator("#gbp-financing-glossary a").get_attribute("href"),
                                 "https://www.dmo.gov.uk/media/gxraurqc/yldeqns_v1.pdf")
                browser.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
