"""t587u (orden de Sander 7-dic-2026): JPY bulletin — every figure carries the newest date of its JSON series,
amounts ≥ ¥1.000 bn are written in tn with 2 decimals, the expected Treasury flow comes from the BoJ projection
(予想) of the daily file, and only the published loans y/y is shown."""
import json
import re
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import liquidity_reporter as L
from . import ops_jpy as J

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    return json.loads((ROOT / "data" / "jpy" / ("%s.json" % name)).read_text(encoding="utf-8"))


def _newest(entry):
    hist = entry.get("history") or {}
    dates = [d for d in (hist.get("dates") or []) if d] if isinstance(hist, dict) else []
    return max(dates + [entry["date"]]) if entry.get("date") else None


class BulletinFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.cb, self.fi = _load("central_bank"), _load("fiscal")
        self.out = L._build_jpy(self.cb, self.fi, {})

    def test_each_figure_date_is_the_newest_of_its_json(self):
        cbm, tm = self.out["cb_message"], self.out["treasury_message"]
        used = [("cb", "series", "jgb_purchases_daily", cbm), ("cb", "derived", "ops_net_5d", cbm), ("cb", "series", "cab_daily", cbm),
                ("fi", "derived", "treasury_realized_daily", tm), ("fi", "derived", "treasury_realized_5d", tm),
                ("fi", "derived", "net_issuance_private_5d", tm), ("fi", "series", "government_account", tm)]
        used += [("cb", "derived", k, cbm) for k, _ in L.JPY_PURCHASE_BUCKETS]
        for blk, sec, key, msg in used:
            e = ((self.cb if blk == "cb" else self.fi).get(sec) or {}).get(key) or {}
            if e.get("value") is None or not e.get("date"):
                continue
            with self.subTest(key=key):
                self.assertEqual(e["date"], _newest(e), "%s: the entry date is not the newest of its history" % key)
                self.assertIn(e["date"], msg, "%s: the bulletin does not carry the newest date %s" % (key, e["date"]))
        proj = self.fi["series"].get("treasury_funds_projection") or {}
        if proj.get("value") is not None and proj.get("status") in ("fresh", "reference"):
            self.assertIn("BoJ projection para el %s" % proj["date"], tm)
        sur = self.fi["derived"].get("treasury_surprise_daily") or {}
        if sur.get("value") is not None:
            self.assertIn("Treasury surprise del %s" % sur["date"], tm)

    def test_amounts_from_one_thousand_bn_are_written_in_tn(self):
        for key in ("cb_message", "treasury_message"):
            msg = self.out[key]
            self.assertIsNone(re.search(r"\d{1,3}(?:\.\d{3})+,\d+ bn", msg), msg)
            for m in re.finditer(r"¥[+−]?([\d.]+,\d+) bn", msg):
                self.assertLess(float(m.group(1).replace(".", "").replace(",", ".")), 1000.0, msg)

    def test_settlement_keeps_its_own_date(self):
        cb = {"series": {"jgb_purchases_daily": {"value": 1800.0, "date": "2026-12-03"},
                         "cab_daily": {"value": 3910300.0, "date": "2026-12-04", "sparkline": [4082100.0, 1, 1, 1, 1, 3910300.0]}},
              "derived": {"jgb_purch_iib": {"value": 300.0, "date": "2026-11-27"}, "ops_net_5d": {"value": 3672.0, "date": "2026-12-02"}}}
        fi = {"derived": {"treasury_realized_daily": {"value": -37400.0, "date": "2026-12-04"},
                          "treasury_provisional_daily": {"value": 4300.0, "date": "2026-12-07"},
                          "treasury_surprise_daily": {"value": -2100.0, "date": "2026-12-07"}},
              "series": {"treasury_funds_projection": {"value": 6400.0, "date": "2026-12-07", "status": "fresh"}}}
        out = L._build_jpy(cb, fi, {})
        self.assertIn("última liquidación ¥+180,0 bn el 2026-12-03", out["cb_message"])
        self.assertIn("IIB) ¥30,0 bn (2026-11-27)", out["cb_message"])
        self.assertIn("¥391,03 tn (2026-12-04, drenaje de ¥17,18 tn en 5 sesiones)", out["cb_message"])
        self.assertIn("depósito neto en su cuenta del BoJ de ¥3,74 tn", out["treasury_message"])
        self.assertIn("BoJ projection para el 2026-12-07: inyección de ¥640,0 bn", out["treasury_message"])
        self.assertIn("provisional del 2026-12-07: inyección de ¥430,0 bn", out["treasury_message"])
        self.assertIn("Treasury surprise del 2026-12-07 (provisional − BoJ projection, contexto sin voto): ¥−210,0 bn", out["treasury_message"])
        self.assertNotIn("intervention", out["treasury_message"].lower())

    def test_previews_follow_the_18h_tokyo_release(self):
        cfg = json.loads((ROOT / "config" / "jpy.json").read_text(encoding="utf-8"))
        tz = ZoneInfo("Asia/Tokyo")
        ask = lambda *a: tuple(d.isoformat() for d in J.preview_days(datetime(*a, tzinfo=tz), cfg))
        self.assertEqual(ask(2026, 12, 8, 5, 56), ("2026-12-07", "2026-12-08"))
        self.assertEqual(ask(2026, 12, 7, 10, 0), ("2026-12-04", "2026-12-07"))
        self.assertEqual(ask(2026, 12, 7, 18, 30), ("2026-12-07", "2026-12-08"))
        self.assertEqual(ask(2026, 12, 6, 12, 0), ("2026-12-04", "2026-12-07"))


class FormatRuleTests(unittest.TestCase):
    """t588u: the same rule in the bulletin and in the panel, both branches (bn below ¥1.000 bn, tn from ¥1.000 bn)."""
    CASES = ((1800.0, "180,0", "bn", "180.0"), (-9999.0, "−999,9", "bn", "-999.9"), (10000.0, "1,00", "tn", "1.00"),
             (171800.0, "17,18", "tn", "17.18"), (-37400.0, "−3,74", "tn", "-3.74"))

    def test_bulletin_both_branches(self):
        for v, es, unit, _ in self.CASES:
            with self.subTest(v=v):
                self.assertEqual(L._jpy_yen(v), "¥%s %s" % (es.replace("−", "−"), unit))

    def test_panel_both_branches(self):
        import shutil, subprocess
        node = shutil.which("node")
        self.assertIsNotNone(node, "node is required to check the panel format rule")
        js = (ROOT / "tools" / "panel_src" / "jpy_layers.js").read_text(encoding="utf-8")
        start = js.index("const fYen=")
        end = js.index("const format=", start)
        code = js[start:end] + "const fR=x=>x,fBps=x=>x,fN=x=>String(x);" + js[end:js.index("\n", end)] + "\n"
        code += "console.log(JSON.stringify([%s]));" % ",".join("format(%r,'JPY 100m (display: tn = 10^12)')" % v for v, *_ in self.CASES)
        code += "console.log(JSON.stringify([format(180,'JPY billion'),format(1718,'JPY billion')]));"
        out = subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual(json.loads(out[0]), ["¥%s %s" % (en, unit) for _, _, unit, en in self.CASES])
        self.assertEqual(json.loads(out[1]), ["¥180.0 bn", "¥1.72 tn"])

    def test_surprise_is_context_without_the_word_intervention(self):
        fi = _load("fiscal")
        sur = fi["derived"].get("treasury_surprise_daily")
        prov = fi["derived"].get("treasury_provisional_daily") or {}
        if sur:
            self.assertTrue(sur.get("display_only") and sur.get("context_only"))
            self.assertEqual(sur["value"], sur["provisional"] - sur["boj_projection"])
            self.assertEqual(sur["date"], prov.get("date"))
            self.assertNotIn("intervention", json.dumps(sur).lower())
        self.assertNotIn("treasury_surprise_daily", fi.get("signals", {}).get("vote_inputs", []))
        self.assertIn("BoJ projection", (fi["series"].get("treasury_funds_projection") or {}).get("label", "BoJ projection"))


class CreditTests(unittest.TestCase):
    def test_only_the_published_loans_yoy_is_shown(self):
        bank = _load("banking")
        self.assertNotIn("loans_yoy_pct_calc", bank.get("derived", {}))
        self.assertNotIn("loans_yoy_pct_calc", bank.get("series", {}))
        label = bank["series"]["loans_yoy_pct"]["label"]
        self.assertIn("grandes + regionales", label)
        agent = json.dumps(_load("agent"), ensure_ascii=False)
        self.assertNotIn("loans_yoy_pct_calc", agent)


if __name__ == "__main__":
    unittest.main()
