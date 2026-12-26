"""Lote 2 y 3 (orden de Sander, 26-dic-2026: «arregla todo lo que se necesita ser arreglado»): tabla de las ocho, motivos, intereses,
fechas del ranking, página en inglés, libra sin la web del BoE y subastas de Japón con su parte no competitiva."""
import json
import os
import re
import tempfile
import unittest
from datetime import date, timedelta

from . import g8_flows as G
from . import providers_jpy as PJ
from . import weekly_web_gbp as WW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _csv(root, ccy, name, rows):
    p = os.path.join(root, "history", ccy)
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, name + ".csv"), "w", encoding="utf-8") as fh:
        fh.write("date,v\n" + "".join("%s,%s\n" % r for r in rows))


class Windows(unittest.TestCase):
    def test_level_needs_both_ends(self):
        s = {"2026-12-09": 10.0, "2026-12-16": 7.0}
        self.assertEqual(G.level(s, "2026-12-09", "2026-12-16"), -3.0)
        self.assertIsNone(G.level(s, "2026-11-09", "2026-12-16"))

    def test_daily_refuses_a_short_series(self):
        s = {"2026-12-14": 1.0, "2026-12-15": 2.0}
        self.assertIsNone(G.daily(s, "2026-12-01", "2026-12-15"))
        self.assertEqual(G.daily(s, "2026-12-13", "2026-12-15"), 3.0)

    def test_weekly_refuses_a_missing_week(self):
        s = {"2026-12-02": 1.0, "2026-12-16": 2.0}
        self.assertIsNone(G.weekly(s, "2026-11-25", "2026-12-16"))
        self.assertEqual(G.weekly(s, "2026-12-09", "2026-12-16"), 2.0)


class UsdIdentity(unittest.TestCase):
    """Semana al 16-dic-2026 en miniatura: el Tesoro drena por impuestos y por emisión; la suma cierra exacta."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.root = self.tmp.name
        days = [date(2026, 12, 7) + timedelta(days=i) for i in range(10)]
        days = [d.isoformat() for d in days if d.weekday() < 5]
        bal = 800000.0
        rows = {k: [] for k in ("DTS:tot_wd_tx", "DTS:tot_dep_tx", "DTS:debt_issues", "DTS:debt_redemptions", "DTS:tga_open", "DTS:tga_close")}
        for d in days:
            rows["DTS:tot_wd_tx"].append((d, 1)), rows["DTS:tot_dep_tx"].append((d, 1))
            rows["DTS:debt_issues"].append((d, 30000)), rows["DTS:debt_redemptions"].append((d, 20000))
            rows["DTS:tga_open"].append((d, bal)), rows["DTS:tga_close"].append((d, bal + 15000))
            bal += 15000
        rows["WRBWFRBL"] = [("2026-12-09", 3000000), ("2026-12-16", 2900000)]
        rows["WRESBAL"] = [("2026-12-09", 1), ("2026-12-16", 2)]  # la media semanal no puede entrar en la tabla
        rows["TREAST"] = [("2026-12-09", 100), ("2026-12-16", 4100)]
        rows["WSHOMCB"] = [("2026-12-09", 50), ("2026-12-16", 50)]
        rows["RRPONTTLD"] = [("2026-12-09", 1000), ("2026-12-16", 3000)]
        for k, v in rows.items():
            _csv(r, "usd", k, v)
        self.row = G.flows("usd", r, 30000.0)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sum_closes(self):
        w = {k: v["bn"] for k, v in self.row["week"].items()}
        self.assertEqual((self.row["from"], self.row["to"]), ("2026-12-09", "2026-12-16"))
        self.assertEqual(w["treasury"], -75.0)  # −Δ caja: 5 sesiones × 15 bn
        self.assertEqual(w["debt"], -50.0)
        self.assertEqual(w["net"], -25.0)
        self.assertEqual(w["cb"], 2.0)  # +4 de cartera − 2 de ON RRP
        self.assertEqual(w["reserves"], -100.0)
        self.assertAlmostEqual(w["net"] + w["debt"], w["treasury"], 6)
        self.assertAlmostEqual(w["treasury"] + w["cb"] + w["other"], w["reserves"], 6)

    def test_quarter_without_archive_is_not_a_zero(self):
        self.assertIsNone(self.row["quarter"]["net"])


class PublishedData(unittest.TestCase):
    def test_identities_hold_in_every_currency(self):
        for r in G.build(ROOT)["rows"]:
            w = r.get("week") or {}
            if all(w.get(k) for k in ("net", "debt", "treasury")):
                self.assertAlmostEqual(w["net"]["bn"] + w["debt"]["bn"], w["treasury"]["bn"], 2, r["ccy"])
            if all(w.get(k) for k in ("treasury", "cb", "other", "reserves")):
                self.assertAlmostEqual(w["treasury"]["bn"] + w["cb"]["bn"] + w["other"]["bn"], w["reserves"]["bn"], 2, r["ccy"])

    def test_eight_rows_eight_reasons_eight_interest_lines(self):
        o = G.build(ROOT)
        self.assertEqual([len(o["rows"]), len(o["reasons"]), len(o["interest"])], [8, 8, 8])
        self.assertFalse([r for r in o["rows"] + o["interest"] if r.get("error")])

    def test_euro_never_shows_a_fiscal_balance(self):
        r = [x for x in G.build(ROOT)["rows"] if x["ccy"] == "EUR"][0]
        self.assertIsNone(r["week"]["net"])
        self.assertIn("NOT APPLICABLE", r["why"]["net"])


class Reasons(unittest.TestCase):
    CUTS = {"injection_enter": 0.25, "injection_exit": 0.125, "drain_enter": -0.5, "drain_exit": -0.31}

    def test_neutral_says_distance(self):
        t = G.reason({"confirmed": "NEUTRAL", "cuts": self.CUTS, "state": {"effective_score": -0.38, "confirmed": "NEUTRAL"}})
        self.assertIn("0.12 above DRAIN", t)

    def test_sign_guard_is_explained(self):
        t = G.reason({"confirmed": "NEUTRAL", "cuts": self.CUTS, "state": {"effective_score": -0.6, "confirmed": "DRAIN"}})
        self.assertIn("opposite sign", t)

    def test_no_signal_gives_the_cause(self):
        self.assertIn("FR", G.reason({"confirmed": "NO SIGNAL", "coverage_note": "Auction results missing: FR"}))


class Interest(unittest.TestCase):
    def test_short_archive_does_not_pretend_a_year(self):
        with tempfile.TemporaryDirectory() as r:
            _csv(r, "cad", "bond_coupons_net_daily", [("2026-09-08", 0), ("2026-12-01", 5000)])
            row = G.interest("cad", r, 3000.0, "2026-12-26")
        self.assertEqual(row["w13"]["bn"], 5.0)
        self.assertIsNone(row["w52"])
        self.assertTrue(row["est"])

    def test_nzd_is_not_measured(self):
        self.assertEqual(G.interest("nzd", ROOT, 450.0, "2026-12-26")["status"], "NOT MEASURED")


class Sterling(unittest.TestCase):
    CFG = {"t604u": {"weekly_report_web": {"pause_seconds": {"value": 0}, "url_template": "x"}}}

    def test_unreachable_page_is_a_reason_not_a_crash(self):
        def dead(_url):
            raise ConnectionError("no route")
        old, WW.edition_url = WW.edition_url, lambda *_: "https://example.invalid"
        try:
            values, note = WW.fetch_edition(date(2026, 12, 23), self.CFG, http=dead)
        finally:
            WW.edition_url = old
        self.assertIsNone(values)
        self.assertTrue(note.startswith("UNREACHABLE"))


class JapanAuctions(unittest.TestCase):
    """Página real del MoF del 17-dic-2026 (3 meses, 1427): 2.397,77 competitivo + 702,20 no competitivo."""
    HEAD = ["Issue Number", "Auction Date", "Issue Date", "Maturity Date", "Amounts of Competitive Bids (billion yen)",
            "Amounts of Bids Accepted (billion yen)", "Lowest Accepted Price (per 100 yen)", "Yield at the Lowest Accepted Price",
            "Allotment for Bids at the Lowest Accepted Price", "Weighted Average Price (per 100 yen)", "Yield at the Average Price",
            "Amounts of Non- price -competitive Auction Ⅰ for JGB Market Special Participants (billion yen)"]
    ROW = ["1427", "12/17/2026", "12/21/2026", "3/29/2027", "10,641.60", "2,397.77", "99.6120", "1.4507%", "59.5111%", "99.6160", "1.4357%", "702.20"]
    AUCTION = {"date": "2026-12-17", "issue": "Treasury Discount Bills (3-month)(1427)", "result_href": "x"}

    def html(self):
        return "<table><tr>%s</tr><tr>%s</tr></table>" % ("".join("<th>%s</th>" % h for h in self.HEAD), "".join("<td>%s</td>" % v for v in self.ROW))

    def test_non_price_part_is_counted(self):
        r = PJ.MofAuctionHtmlProvider.parse_settlement(self.html(), self.AUCTION)[0]
        self.assertEqual((r["accepted"], r["npc1"], r["issued_total"]), (23977.7, 7022.0, 30999.7))

    def test_broken_symbol_is_an_error_never_a_silent_zero(self):
        broken = self.html().encode("utf-8").decode("iso-8859-1")
        with self.assertRaises(ValueError):
            PJ.MofAuctionHtmlProvider.parse_settlement(broken, self.AUCTION)

    def test_forty_year_page_only_has_the_second_auction(self):
        page = self.html().replace("Auction Ⅰ for", "Auction Ⅱ for")
        r = PJ.MofAuctionHtmlProvider.parse_settlement(page, self.AUCTION)[0]
        self.assertEqual((r["npc1"], r["npc2"]), (0.0, 7022.0))

    def test_pages_are_read_as_utf8(self):
        src = open(os.path.join(ROOT, "ingest", "providers_jpy.py"), encoding="utf-8").read()
        self.assertIn('return _http(url, encoding="utf-8")\n\n        for ym in months:', src)


class PageInEnglish(unittest.TestCase):
    """Todo texto de jefe.json que pinta /mesa/ tiene versión inglesa, y la página no lleva español escrito."""

    def setUp(self):
        self.page = open(os.path.join(ROOT, "mesa", "index.html"), encoding="utf-8").read()
        self.en = json.loads(re.search(r"^const EN=(\{.*\});$", self.page, re.M).group(1))
        pats = json.loads(re.search(r"^const ENP=(\[.*\])\.map", self.page, re.M).group(1))
        self.pats = [(re.compile(a), b) for a, b in pats]

    def english(self, t):
        if t in self.en:
            return self.en[t]
        for a, b in self.pats:
            t = a.sub(re.sub(r"\$(\d)", r"\\\1", b), t)
        return t

    def test_ranking_texts(self):
        J = json.load(open(os.path.join(ROOT, "data", "mesa", "jefe.json"), encoding="utf-8"))
        texts = [J.get("label"), J.get("numeraire"), J["treasury"].get("label"), J["treasury"].get("clock_note"), J["evidence"]["rule"]]
        texts += list((J.get("labels") or {}).values()) + list((J.get("labels_tercile") or {}).values()) + [r["object"] for r in J["ranking"]]
        for t in J["evidence"]["tests"]:
            texts += [t.get(k) for k in ("column", "hypothesis", "preregistered", "status")]
        for a in J["evidence"]["activations"]:
            texts += [a.get("note"), a.get("stability")]
        for c in J["completeness"].values():
            texts += [c["bc"]["truth"], c["treasury"]["truth"]]
        spanish = re.compile(r"[áéíóúñ]|\b(sin|con|que|los|las|del|para|semanas?)\b", re.I)
        left = sorted({t for t in texts if t and spanish.search(self.english(t))})
        self.assertEqual(left, [])

    def test_headings(self):
        for h in re.findall(r"<h2>(.*?)</h2>", self.page):
            self.assertIsNone(re.search(r"[áéíóúñ]|\b(de|los|las|por|y)\b", h), h)

    def test_new_tables_are_there_and_nothing_was_removed(self):
        for k in ("flows", "liq_mmt", "issues", "week", "cards", "plumb", "jefe", "interest", "equiv", "evid", "outbox"):
            self.assertIn('id="%s"' % k, self.page)


if __name__ == "__main__":
    unittest.main()
