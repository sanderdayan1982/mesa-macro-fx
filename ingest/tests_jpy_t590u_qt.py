"""t590u (decisión de Sander 7-dic-2026): QT del BoJ como dos series de contexto sin voto, su conciliación FY2025 con el BoJ
(1,33 tn por fecha de valor, 0,09 tn por el JGBi n.º 21, resto 0,007 tn por redondeo, nunca imputado) y los festivos de Japón
2024–2027 contra la lista oficial del Cabinet Office."""
import json
import unittest
from pathlib import Path

from . import qt_jpy as Q

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "jpy.json").read_text(encoding="utf-8"))


def _load(name):
    return json.loads((ROOT / "data" / "jpy" / ("%s.json" % name)).read_text(encoding="utf-8"))


class Reconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snaps = Q.mei_snapshots(str(ROOT))
        cls.rows = Q.build_rows(CFG, str(ROOT), snaps=cls.snaps)
        cls.no_iib = Q.build_rows(CFG, str(ROOT), snaps=cls.snaps, iib={})
        # regla t587u: festivos de config solo 2026–2027 (faltaban 2024–2025)
        old = {d for y in (2026, 2027) for d in CFG["calendar"]["jp_holidays_%d" % y]}
        cls.weekday = Q.build_rows(CFG, str(ROOT), snaps=cls.snaps, value_date="calendar", closed=old)
        ref = CFG["t590u"]["qt_context"]["fy_reference"]
        cls.fy = lambda self, rows: Q.fy_sum(rows, "boj_held_jgb_redemptions", ref["start"], ref["end"])

    def test_mei_archive_since_2024(self):
        self.assertLessEqual(min(self.snaps), "2024-01-31")

    def test_identities(self):
        for r in self.rows:
            self.assertAlmostEqual(r["treasury_ex_boj_redemptions"], r["treasury_funds"] + r["boj_held_jgb_redemptions"], places=1)
            self.assertAlmostEqual(r["boj_jgb_runoff"], r["jgb_purchases"] - r["boj_held_jgb_redemptions"], places=1)

    def test_value_date_effect_is_1_33_tn(self):
        # 1-nov-2025 (sábado) → el MoF paga el 4-nov; la regla antigua lo dejaba en el 3-nov, festivo y fuera del factor
        diff = self.fy(self.rows) - self.fy(self.weekday)
        self.assertAlmostEqual(diff / 10000.0, 1.33, delta=0.005)
        self.assertNotIn("2025-11-03", {r["date"] for r in self.rows})
        self.assertGreater(next(r for r in self.rows if r["date"] == "2025-11-04")["boj_held_jgb_redemptions"], 13000)

    def test_jgbi_21_indexation_is_0_09_tn(self):
        diff = self.fy(self.rows) - self.fy(self.no_iib)
        self.assertAlmostEqual(diff / 10000.0, 0.09, delta=0.005)

    def test_residual_is_rounding_and_not_imputed(self):
        rec = Q.reconcile_fy(self.rows, CFG)
        self.assertAlmostEqual(rec["unexplained"] / 10000.0, 0.007, delta=0.001)
        self.assertLess(abs(rec["unexplained"]), 1000.0)  # dentro del redondeo a un decimal de las cifras del BoJ (±0,1 tn)
        self.assertFalse(rec["imputed"])
        self.assertAlmostEqual(rec["treasury_funds_sum"] / 10000.0, -89.77, delta=0.005)


class ContextSeries(unittest.TestCase):
    def test_two_context_series_without_vote(self):
        from .blocks import entry
        cb, fi, reg = _load("central_bank"), _load("fiscal"), _load("regime")
        built = {"central_bank": {"derived": {}}, "fiscal": {"derived": {}}}
        Q.attach(CFG, built, entry)
        for block, live, key, label in (
            (built["central_bank"], cb, "boj_jgb_runoff_daily", "BoJ JGB runoff (purchases − redemptions of BoJ-held JGBs)"),
            (built["fiscal"], fi, "treasury_ex_boj_redemptions_daily", "Treasury funds ex BoJ JGB redemptions"),
        ):
            e = block["derived"][key]
            published = live["derived"][key]
            with self.subTest(key=key):
                self.assertEqual(e["label_en"], label)
                self.assertTrue(e.get("label_es"))
                if key == "boj_jgb_runoff_daily":
                    self.assertIn("purchases − redemptions", e["label_en"])
                    self.assertIn("compras − amortizaciones", e["label_es"])
                    self.assertNotIn("redemptions of BoJ-held JGBs − purchases", e["label_en"])
                self.assertTrue(e["display_only"] and e["context_only"])
                self.assertFalse(e["votes"])
                self.assertIn(published["status"], ("fresh", "reference"))
                self.assertNotIn(key, json.dumps(live["signals"].get("vote_inputs", [])))
                self.assertNotIn(key, json.dumps(live["signals"].get("components", {})))
                self.assertNotIn(key, json.dumps(reg))
        self.assertEqual(fi["signals"]["vote_inputs"], ["net_issuance_private_weekly"])

    def test_bulletin_carries_gross_and_ex_effect(self):
        from . import liquidity_reporter as L
        out = L._build_jpy(_load("central_bank"), _load("fiscal"), {})
        self.assertIn("en bruto y", out["treasury_message"])
        self.assertIn("sin los vencimientos de JGB del BoJ", out["treasury_message"])
        self.assertIn("runoff de JGB del BoJ en 5 sesiones", out["cb_message"])


class Holidays(unittest.TestCase):
    def test_config_matches_cabinet_office_2024_2027(self):
        official = {}
        lines = (ROOT / "fixtures" / "jpy_hist" / "cao_syukujitsu_2024_2027.csv").read_text(encoding="utf-8").splitlines()[1:]
        for line in lines:
            y, m, d = (int(x) for x in line.split(",")[0].split("/"))
            official.setdefault(y, set()).add("%04d-%02d-%02d" % (y, m, d))
        for y in (2024, 2025, 2026, 2027):
            with self.subTest(year=y):
                boj = {"%d-01-02" % y, "%d-01-03" % y, "%d-12-31" % y}
                self.assertEqual(set(CFG["calendar"]["jp_holidays_%d" % y]), official[y] | boj)
        self.assertIn("2025-11-03", CFG["calendar"]["jp_holidays_2025"])


if __name__ == "__main__":
    unittest.main()
