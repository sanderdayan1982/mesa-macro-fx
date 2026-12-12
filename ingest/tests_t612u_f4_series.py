"""t612u (órdenes de Sander t619u/t620u/t621u, 8/9-dic-2026): the F4 number equals the panel series, common to the 8 currencies.

One net, one sign (− = drain). The F4 of USD, EUR, AUD and NZD cites the series (never «gross − maturities»); JPY, CHF, CAD and GBP
already did. The AUD bulletin cites the same series (it said «sin dato» while fiscal.json carried it). No vote reads any of this."""
import json
import re
import unittest
from pathlib import Path

from . import liquidity_reporter as LR
from . import narrative

ROOT = Path(__file__).resolve().parents[1]
NUM = r"([+−-]?\d+(?:\.\d{3})*(?:,\d+)?)"
UNITS = {"mm": 1000.0, "mn": 1.0, "tn": 10000.0, "bn JPY": 10.0, "£bn": 1000.0, "£m": 1.0}
# ccy → (series path, text before the number, regex of the unit after it)
CASES = {
    "usd": (("fiscal", "derived", "net_issuance_cash_5d"),
            "Emisión neta de deuda en efectivo, 5 sesiones (DTS Table IIIB, total: no separa sector privado; − = drenaje) ", r" (mm|mn) USD"),
    "eur": (("fiscal", "derived", "net_issuance_private_5d"), "emisión neta en cinco sesiones (− = drenaje; incluye cupones) ", r" (mm|mn) EUR"),
    "aud": (("fiscal", "derived", "net_issuance_private_5d"), "emisión neta al sector privado en cinco sesiones (− = drenaje) ", r" (mm|mn) AUD"),
    "nzd": (("fiscal", "derived", "net_issuance_private_5d"), "emisión neta al sector privado en cinco sesiones (− = drenaje) ", r" (mm|mn) NZD"),
    "gbp": (("fiscal", "derived", "net_issuance"), "Emisión neta al sector privado en cinco sesiones (− = drenaje) £", r" ?(bn|m)\b"),
    "jpy": (("fiscal", "derived", "net_issuance_private_5d"), "neta ", r" (tn JPY|bn JPY)"),
    "chf": (("fiscal", "derived", "net_issuance_private_5d"), "neta ", r" (mm|mn) CHF"),
    "cad": (("fiscal", "derived", "net_issuance_principal_5d"), "emisión neta de principal en cinco sesiones ", r" (mm|mn) CAD"),
}


def _num(tok: str) -> float:
    return float(tok.replace("−", "-").replace(".", "").replace(",", "."))


def _decimals(tok: str) -> int:
    return len(tok.split(",")[1]) if "," in tok else 0


def _mult(ccy: str, unit: str) -> float:
    if ccy == "gbp":
        return UNITS["£" + unit]
    return UNITS["bn JPY"] if unit == "bn JPY" else UNITS[unit.split(" ")[0]]


def _usd_from_sparklines(blocks: dict) -> float:
    """the same five sessions the old F4 summed: −(Σ5 issues − Σ5 redemptions)"""
    s = blocks["fiscal"]["series"]
    return round(sum(s["debt_redemptions"]["sparkline"][-5:]) - sum(s["debt_issues"]["sparkline"][-5:]), 4)


def load(ccy: str):
    blocks, regime, prev, calendar, alerts = narrative.load(ccy, str(ROOT))
    if ccy == "usd":
        d = blocks["fiscal"]["derived"]
        if "net_issuance_cash_5d" not in d:  # before the first refresh with t612u: the series the refresh will publish, same sessions
            d["net_issuance_cash_5d"] = {"value": _usd_from_sparklines(blocks), "date": blocks["fiscal"]["series"]["debt_issues"]["date"]}
    return blocks, regime, prev, calendar, alerts


def f4(ccy: str, blocks=None, lang: str = "es") -> str:
    b, regime, prev, calendar, alerts = load(ccy)
    return narrative.build(ccy, blocks or b, regime, prev, None, calendar, alerts, lang=lang)["daily_log"]["F4"]


def series(blocks: dict, path) -> dict:
    b, sec, key = path
    return ((blocks.get(b) or {}).get(sec) or {}).get(key) or {}


class F4EqualsSeries(unittest.TestCase):
    def test_eight_currencies(self):
        for ccy, (path, before, unit_rx) in CASES.items():
            with self.subTest(ccy=ccy):
                blocks = load(ccy)[0]
                value = series(blocks, path).get("value")
                self.assertIsNotNone(value, "%s: %s missing in fiscal.json" % (ccy, ".".join(path)))
                text = f4(ccy, blocks)
                # the narrative glossary expands an acronym at its first use in the text (DTS → «DTS (Daily Treasury Statement)»)
                lead = re.escape(before).replace("DTS", r"DTS(?: \(Daily Treasury Statement\))?")
                m = re.search(lead + NUM + unit_rx, text)
                self.assertIsNotNone(m, "%s: the F4 does not cite %s: %s" % (ccy, ".".join(path), text))
                tok, mult = m.group(1), _mult(ccy, m.group(2))
                shown = _num(tok) * mult
                tol = 0.5 * mult * 10 ** -_decimals(tok) + 1e-6
                self.assertLessEqual(abs(shown - value), tol, "%s: F4 %s vs series %s" % (ccy, tok, value))
                if abs(value) > tol:
                    self.assertEqual(shown > 0, value > 0, "%s: sign (− = drain)" % ccy)

    def test_four_no_gross_minus_maturities(self):
        for ccy in ("usd", "eur", "aud", "nzd"):
            with self.subTest(ccy=ccy):
                text = f4(ccy)
                self.assertNotIn("vencimientos", text)
                self.assertNotIn(", neta ", text)

    def test_usd_series_same_sessions(self):
        blocks = narrative.load("usd", str(ROOT))[0]
        e = blocks["fiscal"]["derived"].get("net_issuance_cash_5d")
        if e:  # published by the refresh: equal to the five sessions of Table IIIB
            self.assertAlmostEqual(e["value"], _usd_from_sparklines(blocks), places=3)
            self.assertEqual(e["label_es"], CASES["usd"][1].strip())
            self.assertTrue(e["label_en"])
            self.assertFalse(e["votes"])
        from .blocks_usd import net_issuance_cash_card
        cfg = json.loads((ROOT / "config/usd.json").read_text(encoding="utf-8"))
        days = ["2026-12-0%d" % d for d in (1, 2, 3, 4, 7, 8)]
        card = net_issuance_cash_card(cfg, [(d, 100.0) for d in days], [(d, 110.0) for d in days])
        self.assertEqual((card["value"], card["date"]), (50.0, "2026-12-08"))  # maturities > issues: injects (+)
        self.assertEqual(card["sign"], "− = drain")
        self.assertNotIn("sector privado", card["label_es"].split("(")[0])

    def test_eur_coupons_of_which(self):
        from .blocks_eur_v04 import coupons_in_window
        net = [("2026-12-0%d" % d, 1.0) for d in (1, 2, 3, 4, 7, 8)]
        self.assertEqual(coupons_in_window(net, [("2026-12-01", 9.0), ("2026-12-03", 2.5), ("2026-12-07", 1.0), ("2026-12-06", 7.0)]), 3.5)
        blocks = load("eur")[0]
        ent = blocks["fiscal"]["derived"]["net_issuance_private_5d"]
        ent.setdefault("coupons_5d", 3760.4)
        text = f4("eur", blocks)
        m = re.search(r"incluye cupones\) " + NUM + r" mm EUR, de los cuales cupones " + NUM + r" mm EUR \(pieza 1, gasto en intereses\)", text)
        self.assertIsNotNone(m, text)
        self.assertLessEqual(abs(_num(m.group(2)) * 1000 - ent["coupons_5d"]), 50.0 + 1e-6)

    def test_nzd_coupons_apart(self):
        from . import ops_nzd
        from .blocks_nzd_v04 import coupons_market_card
        days = ["2026-11-1%d" % d for d in (0, 1, 2, 3, 6)]
        net = ops_nzd.net_issuance_private_ex_coupons([("2026-11-10", 300.0)], [("2026-11-11", 100.0)], days, [("2026-11-12", 50.0)], [("2026-11-13", 20.0)])
        self.assertEqual(sum(v for _, v in net), -130.0)  # coupons never enter the net
        cfg = json.loads((ROOT / "config/nzd.json").read_text(encoding="utf-8"))
        card = coupons_market_card(cfg, [("2026-11-16", 2224.4), ("2026-11-01", 999.0)], net)
        self.assertEqual((card["value"], card["date"]), (2224.4, "2026-11-16"))
        self.assertFalse(card["votes"])
        self.assertTrue(card["label_en"] and card["label_es"])
        blocks = load("nzd")[0]
        blocks["fiscal"]["derived"]["coupons_market_5d"] = dict(card, value=1234.0)
        text = f4("nzd", blocks)
        self.assertIn("cupones al tenedor de mercado en cinco sesiones (pieza 1, gasto en intereses; + = inyección) +1,2 mm NZD", text)
        blocks["fiscal"]["derived"]["coupons_market_5d"]["value"] = 0.0
        self.assertNotIn("cupones al tenedor", f4("nzd", blocks))


class BulletinEqualsSeries(unittest.TestCase):
    def test_aud_bulletin_cites_the_series(self):
        fi = json.loads((ROOT / "data/aud/fiscal.json").read_text(encoding="utf-8"))
        value = fi["derived"]["net_issuance_private_5d"]["value"]
        msg = LR.build_for_ccy("aud", root=ROOT, write_agent=False)["treasury_message"]
        m = re.search(r"emisión neta de bonos AGS y Treasury Notes en 5 sesiones: A\$" + NUM + " mm", msg)
        self.assertIsNotNone(m, msg)
        self.assertNotIn("en 5 sesiones: sin dato", msg)
        self.assertLessEqual(abs(_num(m.group(1)) * 1000 - value), 5.0 + 1e-6)
        en = LR.build_en_for_ccy("aud", root=ROOT)["treasury_message"]
        m = re.search(r"over 5 sessions: A\$([+−-]?\d+(?:,\d{3})*(?:\.\d+)?) bn", en)
        self.assertIsNotNone(m, en)
        self.assertLessEqual(abs(float(m.group(1).replace("−", "-").replace(",", "")) * 1000 - value), 5.0 + 1e-6)

    def test_nzd_bulletin_cites_the_series(self):
        fi = json.loads((ROOT / "data/nzd/fiscal.json").read_text(encoding="utf-8"))
        value = fi["derived"]["net_issuance_private_5d"]["value"]
        msg = LR.build_for_ccy("nzd", root=ROOT, write_agent=False)["treasury_message"]
        m = re.search(r"al sector privado en 5 sesiones NZ\$" + NUM + " m", msg)
        self.assertIsNotNone(m, msg)
        self.assertLessEqual(abs(_num(m.group(1)) - value), 0.05 + 1e-6)


if __name__ == "__main__":
    unittest.main()
