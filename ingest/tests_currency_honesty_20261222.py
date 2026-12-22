"""Targeted checks for the 2026-12-22 currency honesty fixes.

Each case is a fixture: no live download, no invented market print, no v0.4 vote change.
"""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from . import desglose as D
from . import dmo_auctions_gbp as DMO
from . import engine
from . import narrative as N
from . import qt_jpy as Q
from .blocks import entry
from .fiscal_gbp import build_weekly
from .run import _cad_fiscal_residual, _read_hist

ROOT = Path(__file__).resolve().parents[1]


def _cfg(ccy):
    return json.loads((ROOT / "config" / ("%s.json" % ccy)).read_text(encoding="utf-8"))


class GbpSettlementHiatus(unittest.TestCase):
    def test_zero_auction_week_is_complete_when_d1a_covers_and_d21e_is_clean(self):
        cfg = _cfg("gbp")
        sessions = ["2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
        archive = {day: {"GB00TEST": 100.0} for day in sessions + ["2026-12-17", "2026-12-18", "2026-12-21"]}
        rows = {
            "d21e": [{"settlement": "2026-12-11", "type": "Cancellation", "isin": "GB00TEST"}],
            "d22d": [
                {"issue_date": "2026-12-11", "maturity_date": "2027-03-11", "size_m": "10", "average_price_gbp": "99.5"},
                {"issue_date": "2026-12-21", "maturity_date": "2027-03-21", "size_m": "10", "average_price_gbp": "99.5"},
            ],
            "gilt_terms": {"GB00TEST": {"name": "1% Treasury Gilt", "dividend_dates": "21 Apr/Oct", "type": "Conventional"}},
        }
        week = next(w for w in build_weekly(cfg, rows, archive, [], "2026-12-21") if w["date"] == "2026-12-16")
        self.assertEqual(week["settlement_reports_through"], "2026-12-21")
        self.assertFalse(week["partial_week"])
        self.assertIsNotNone(week["net_financing_cash"])
        self.assertEqual(week["sessions"], 5)

    def test_unpriced_gilt_change_after_last_auction_still_caps(self):
        cfg = _cfg("gbp")
        sessions = ["2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
        archive = {day: {"GB00TEST": 100.0} for day in sessions}
        archive["2026-12-16"] = {"GB00TEST": 90.0}
        rows = {
            "d21e": [{"settlement": "2026-12-11", "type": "Cancellation", "isin": "GB00TEST"}],
            "d22d": [{"issue_date": "2026-12-21", "maturity_date": "2027-03-21", "size_m": "10", "average_price_gbp": "99.5"}],
            "gilt_terms": {"GB00TEST": {"name": "1% Treasury Gilt", "dividend_dates": "21 Apr/Oct", "type": "Conventional",
                                        "redemption_date": "2030-01-01"}},
        }
        week = next(w for w in build_weekly(cfg, rows, archive, [], "2026-12-16") if w["date"] == "2026-12-16")
        self.assertTrue(week["partial_week"])
        self.assertIsNone(week["net_financing_cash"])


class GbpDmoAuctionPause(unittest.TestCase):
    def test_official_fetch_during_pause_keeps_last_auction_and_is_not_stale(self):
        cfg = _cfg("gbp")
        rows = DMO.parse_pdf_text(
            "     10-Dec-2026 4 5/8% Treasury Gilt 2030   4,750.00   1,187.50   5,937.50  5,895.08 3.24     99.286  4.852 0.3\n"
        )
        with tempfile.TemporaryDirectory() as hist:
            DMO._write_hist(hist, rows)
            orig = DMO.load
            DMO.load = lambda hist_dir, offline=False: {"rows": DMO._read_hist(hist), "route": "xls", "note": None}
            try:
                blocks = {"fiscal": {"series": {"dmo_gilt_auction": {"label": "DMO gilt auctions (bid-to-cover and tail)",
                                                                    "status": "unavailable", "value": None, "date": None}}}}
                DMO.apply(cfg, blocks, hist, today="2026-12-22")
            finally:
                DMO.load = orig
        e = blocks["fiscal"]["series"]["dmo_gilt_auction"]
        self.assertEqual(e["date"], "2026-12-10")
        self.assertEqual(e["value"], 5895.08)
        self.assertNotEqual(e["status"], "stale")
        self.assertNotEqual(e.get("calendar_status"), "stale")
        self.assertEqual(e.get("next_publication"), "2027-01-07")

    def test_last_good_copy_stays_stale(self):
        cfg = _cfg("gbp")
        rows = DMO.parse_pdf_text(
            "     10-Dec-2026 4 5/8% Treasury Gilt 2030   4,750.00   1,187.50   5,937.50  5,895.08 3.24     99.286  4.852 0.3\n"
        )
        with tempfile.TemporaryDirectory() as hist:
            DMO._write_hist(hist, rows)
            orig = DMO.load
            DMO.load = lambda hist_dir, offline=False: {"rows": DMO._read_hist(hist), "route": "last_good_copy", "note": "cached"}
            try:
                blocks = {"fiscal": {"series": {}}}
                DMO.apply(cfg, blocks, hist, today="2026-12-22")
            finally:
                DMO.load = orig
        self.assertEqual(blocks["fiscal"]["series"]["dmo_gilt_auction"]["status"], "stale")
        self.assertEqual(blocks["fiscal"]["series"]["dmo_gilt_auction"]["date"], "2026-12-10")


class EurV04Label(unittest.TestCase):
    def test_v04_label_and_traffic_light_follow_confirmed_regime(self):
        cfg = _cfg("eur")
        blocks = {name: json.loads((ROOT / "data" / "eur" / ("%s.json" % name)).read_text(encoding="utf-8"))
                  for name in ("central_bank", "fiscal", "rates", "banking")}
        prev = json.loads((ROOT / "data" / "eur" / "regime.json").read_text(encoding="utf-8"))
        out = engine.classify_regime(cfg, blocks, prev, hist_dir=str(ROOT / "history" / "eur"))
        fiscal = out["regimes"]["fiscal"]
        self.assertEqual(fiscal["engine"], "0.4")
        # Lote 1 (26-dic-2026): the official state is confirmed/regime with canonical_traffic_light.
        # label / traffic_light stay the block's instant heuristic and are not the official state.
        self.assertEqual(fiscal["canonical_traffic_light"], {"INJECTION": "GREEN", "DRAIN": "RED", "NEUTRAL": "YELLOW"}.get(fiscal["regime"], "NONE"))
        self.assertEqual(fiscal["confirmed"], fiscal["regime"])
        self.assertEqual(fiscal["v03_shadow"]["regime"], prev["regimes"]["fiscal"]["v03_shadow"]["regime"])


class AudF5Narrative(unittest.TestCase):
    def test_injection_neutral_does_not_attribute_the_move_only_to_the_cb(self):
        spec = N.SPEC["aud"]
        regime = {"regime": "NEUTRAL", "regimes": {
            "general": {"regime": "NEUTRAL", "price_gate": False, "era_weeks": 88},
            "central_bank": {"regime": "INJECTION", "as_of": "2026-12-21"},
            "fiscal": {"regime": "NEUTRAL", "as_of": "2026-12-16"},
        }}
        blocks = {
            "central_bank": {"as_of": "2026-12-21", "series": {"es_balances_daily": {"date": "2026-12-21", "value": 168140.0}},
                             "derived": {"omo_net_5d": {"value": 2640.0, "date": "2026-12-16"}}},
            "fiscal": {"as_of": "2026-12-16", "derived": {"net_issuance_private_5d": {"value": 6054.77, "date": "2026-12-22"}}},
        }
        text, _ = N.f5_regime("aud", regime, 49, N.Ledger(), spec, blocks)
        self.assertNotIn("la inyección viene del BC", text)
        self.assertIn("el bloque BC vota", text)
        self.assertIn("NEUTRAL", text)
        self.assertIn("2026-12-16", text)
        self.assertIn("no se atribuye solo al BC", text)
        self.assertRegex(text, r"\+6,1 mm AUD|\+6,0 mm AUD")


class CadResidualStatus(unittest.TestCase):
    def test_residual_inherits_rg_closing_balance_reference_status(self):
        cfg = _cfg("cad")
        fi = {"series": {"rg_closing_balance": {
            "status": "reference", "calendar_status": "reference", "date": "2026-12-01",
            "next_publication": "2027-01-04", "calendar": "pspc_sqt_dcb",
        }}, "derived": {}}
        hist = str(ROOT / "history" / "cad")
        v2 = _read_hist(hist, "net_issuance_private_v2_daily")
        coupons = _read_hist(hist, "bond_coupons_net_daily")
        from .cad_fiscal_split import split
        principal, coupons_split = split(v2, coupons)
        nethist = {"net_issuance_principal_daily": principal, "bond_coupons_net_daily": coupons_split}
        _cad_fiscal_residual(cfg, fi, nethist, hist, None)
        e = fi["derived"]["fiscal_flow_ex_financing_daily"]
        self.assertEqual(e["date"], "2026-12-01")
        self.assertEqual(e["status"], "reference")
        self.assertEqual(e["calendar_status"], "reference")
        self.assertNotEqual(e["status"], "fresh")


class JpyQtLabels(unittest.TestCase):
    def test_runoff_labels_match_purchases_minus_redemptions(self):
        cfg = _cfg("jpy")
        blocks = {"central_bank": {"derived": {}}, "fiscal": {"derived": {}}}
        Q.attach(cfg, blocks, entry)
        e = blocks["central_bank"]["derived"]["boj_jgb_runoff_daily"]
        self.assertEqual(e["label_en"], "BoJ JGB runoff (purchases − redemptions of BoJ-held JGBs)")
        self.assertIn("compras − amortizaciones", e["label_es"])
        rows = Q.build_rows(cfg, str(ROOT))
        last = rows[-1]
        self.assertAlmostEqual(last["boj_jgb_runoff"], round(last["jgb_purchases"] - last["boj_held_jgb_redemptions"], 1), places=1)
        line_es = D._piece3("jpy", {}, {"derived": {"boj_jgb_runoff_daily": e}}, "es")
        line_en = D._piece3("jpy", {}, {"derived": {"boj_jgb_runoff_daily": e}}, "en")
        self.assertIn("compras − amortizaciones", line_es)
        self.assertIn("purchases − redemptions", line_en)
        self.assertNotIn("amortizaciones de JGB del BoJ − compras", line_es)
        self.assertNotIn("redemptions − purchases", line_en)


class NzdCalendar(unittest.TestCase):
    def test_holiday_blackout_uses_official_nzdm_dates_and_splits_rbnz_omo(self):
        cfg = _cfg("nzd")
        now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        cal = engine._calendar_nzd(cfg, cfg["calendar"], now)
        upcoming = cal["upcoming"]
        dates_titles = [(i["date"], i.get("title_en") or i["title"]) for i in upcoming]
        self.assertFalse(any(d in ("2026-12-24", "2026-12-29") and ("NZDM bond tender" in t or "Treasury bill tender" in t) for d, t in dates_titles))
        self.assertFalse(any(d and "2026-12-11" <= d <= "2027-01-18" and ("NZDM bond tender" in t or "Treasury bill tender" in t) for d, t in dates_titles))
        self.assertTrue(any(d == "2027-01-19" and "Treasury bill tender" in t for d, t in dates_titles))
        self.assertTrue(any(d == "2027-01-21" and "NZDM bond tender" in t for d, t in dates_titles))
        omo = next(i for i in upcoming if "RBNZ weekly reverse-repo" in (i.get("title_en") or ""))
        self.assertNotIn("NZDM bond tender", omo.get("title_en") or "")
        self.assertEqual(omo["date"], "2026-12-24")

    def test_7_dec_still_lists_the_official_10_dec_bond_tender(self):
        cfg = _cfg("nzd")
        now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        cal = engine._calendar_nzd(cfg, cfg["calendar"], now)
        tender = next(i for i in cal["upcoming"] if "NZDM bond tender" in (i.get("title_en") or ""))
        self.assertEqual(tender["date"], "2026-12-10")
        self.assertIn("14:00–14:30 NZT, results ~14:35", tender["title_en"])
        self.assertIn("14:00–14:30 NZT, resultados ~14:35", tender["title"])


if __name__ == "__main__":
    unittest.main()
