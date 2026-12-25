"""Lote 1 (orden de Sander, 26-dic-2026): frozen weekly archive, two-sided euro coverage, Treasury sign, Fed vote without Treasury cash,
sterling week, freshness per series. No network."""
from __future__ import annotations

import copy
import csv
import json
import os
import tempfile
import unittest
from datetime import date, timedelta

from . import blocks_eur_v04 as V4
from . import blocks_usd as BU
from . import jefe as J
from . import ops_eur as O
from . import series_freshness as SF
from .engine import classify_regime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cfg(c):
    with open(os.path.join(ROOT, "config", c + ".json"), encoding="utf-8") as f:
        return json.load(f)


def _rows(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class WeeklyArchive(unittest.TestCase):
    def _j(self, day, z):
        return {"status": "ok", "as_of_friday": "2026-12-18", "generated_at": day + "T20:00:00+00:00",
                "ranking": [{"ccy": "USD", "rank": 1, "d13_pct": 1.0, "z": z}], "treasury": {}, "labels": {}}

    def test_friday_is_frozen_after_its_own_day(self):
        with tempfile.TemporaryDirectory() as root:
            J.archive_weekly(self._j("2026-12-18", 1.0), root)
            J.archive_weekly(self._j("2026-12-18", 1.1), root)  # same day: last write wins
            J.archive_weekly(self._j("2026-12-21", 9.9), root)  # later: only the revised file moves
            self.assertEqual([r["z_bc"] for r in _rows(os.path.join(root, J.WEEKLY_CSV))], ["1.1"])
            self.assertEqual([r["z_bc"] for r in _rows(os.path.join(root, J.WEEKLY_REVISED_CSV))], ["9.9"])

    def test_friday_without_a_run_is_written_once(self):
        with tempfile.TemporaryDirectory() as root:
            J.archive_weekly(self._j("2026-12-21", 2.0), root)
            J.archive_weekly(self._j("2026-12-22", 3.0), root)
            r = _rows(os.path.join(root, J.WEEKLY_CSV))
            self.assertEqual([(x["z_bc"], x["generated_at"][:10]) for x in r], [("2.0", "2026-12-21")])

    def test_repository_archive_holds_the_originals(self):
        r = [x for x in _rows(os.path.join(ROOT, J.WEEKLY_CSV)) if x["friday"] <= "2026-12-25"]
        self.assertEqual(len({x["friday"] for x in r}), 16)
        self.assertTrue(all(x["generated_at"][:10] == x["friday"] for x in r))


class EuroCoverage(unittest.TestCase):
    def setUp(self):
        self.days = [d.isoformat() for d in (date(2026, 1, 1) + timedelta(n) for n in range(330)) if d.weekday() < 5]
        self.recs = []
        for iss, stop in (("DE", 45), ("FR", 30)):
            for k in range(stop):
                s = (date(2026, 1, 21) + timedelta(7 * k)).isoformat()
                self.recs.append({"issuer": iss, "kind": "bill", "auction": s, "settlement": s, "nominal": 100.0, "cash": 100.0,
                                  "maturity": (date.fromisoformat(s) + timedelta(84)).isoformat()})
        self.today = "2026-11-26"

    def test_silent_issuer_is_found_by_its_own_rhythm(self):
        self.assertEqual(O.coverage_ends(self.recs, self.today), {"FR": "2026-08-12"})

    def test_silent_issuer_leaves_both_sides(self):
        ends = O.coverage_ends(self.recs, self.today)
        with_gap = dict(O.issuance_flows(self.recs, self.days, [], ends)["net_issuance_private_daily"])
        without = dict(O.issuance_flows(self.recs, self.days)["net_issuance_private_daily"])
        only_de = dict(O.issuance_flows([r for r in self.recs if r["issuer"] == "DE"], self.days)["net_issuance_private_daily"])
        after = [d for d in self.days if "2026-08-12" < d <= "2026-11-24"]
        self.assertGreater(sum(without[d] for d in after), 1000)  # maturities with no auctions: a false injection
        self.assertEqual([with_gap[d] for d in after], [only_de[d] for d in after])
        self.assertEqual([with_gap[d] for d in self.days if d <= "2026-08-12"], [without[d] for d in self.days if d <= "2026-08-12"])

    def test_core_issuer_missing_takes_the_vote_away_and_the_number_stays(self):
        b = {"signals": {"label": "X", "score": 1.0}, "derived": {"net_issuance_private_5d": {"label": "Net", "value": 5.0}}, "series": {}}
        V4.mark_coverage(b, {"FR": "2026-08-12"}, O.CORE_ISSUERS)
        self.assertEqual(b["signals"]["vote_gate"]["withheld"], ["issuance_FR"])
        self.assertEqual(b["derived"]["net_issuance_private_5d"]["value"], 5.0)
        self.assertIn("EST: without FR since 2026-08-12", b["derived"]["net_issuance_private_5d"]["label"])
        b2 = {"signals": {}, "derived": {}, "series": {}}
        V4.mark_coverage(b2, {"ESM": "2026-08-12"}, O.CORE_ISSUERS)
        self.assertNotIn("vote_gate", b2["signals"])

    def test_spanish_listing_old_and_new_links(self):
        html = ('<a href="/x/resultado-ultimas-subastas/a?nid=11">Letras</a> 06/10/2026 '
                '<a href="https://www.tesoro.es/x?p=1&amp;entryId=305295&amp;q=2"><b>Bonos</b></a> 10/12/2026 '
                '<a href="https://www.tesoro.es/l?a=1&amp;w_cur=2">2</a>')
        got = O.es_parse_listing(html)
        self.assertEqual([(g["nid"], g["date"]) for g in got], [("11", "2026-10-06"), ("305295", "2026-12-10")])
        self.assertEqual(got[1]["href"], "https://www.tesoro.es/x?p=1&entryId=305295&q=2")
        self.assertEqual(O.es_page_url(html, 1), "https://www.tesoro.es/l?a=1&w_cur=2")


class DollarTreasurySign(unittest.TestCase):
    def _run(self, score, ntf):
        cfg = _cfg("usd")
        blk = {"signals": {"score": score, "label": "x", "traffic_light": "RED"}, "as_of": "2026-12-23", "series": {},
               "derived": {"ntf_60d": {"value": ntf, "date": "2026-12-23", "unit": "USD millions"}}}
        prev = {"regimes": {"fiscal": {"state": {"confirmed": "DRAIN", "recent": [["2026-12-22", score]]}}}}
        return classify_regime(cfg, {"fiscal": blk}, prev)["regimes"]["fiscal"]

    def test_slow_injection_is_not_a_drain(self):
        r = self._run(0.4, 648024.0)
        self.assertEqual((r["regime"], r["confirmed"], r["relative_pace"]["side"]), ("NEUTRAL", "NEUTRAL", "DRAIN"))
        self.assertEqual(r["state"]["confirmed"], "DRAIN")

    def test_real_drain_stays_a_drain(self):
        r = self._run(0.4, -20000.0)
        self.assertEqual(r["regime"], "DRAIN")
        self.assertNotIn("relative_pace", r)


class FedVote(unittest.TestCase):
    def _cb(self, tga):
        wed = [(date(2022, 6, 1) + timedelta(7 * k)).isoformat() for k in range(230)]
        D = {"WALCL": [(d, 6800000.0 + (k % 5) * 900) for k, d in enumerate(wed)], "RRPONTTLD": [(d, 5000.0 + (k % 3) * 300) for k, d in enumerate(wed)],
             "WRESBAL": [(d, 3100000.0) for d in wed], "WDTGAL": [(d, tga(k)) for k, d in enumerate(wed)], "WTREGEN": [(d, tga(k)) for k, d in enumerate(wed)],
             "WLCFLPCL": [(d, 5000.0) for d in wed], "TREAST": [(d, 4500000.0) for d in wed], "WSHOMCB": [(d, 1900000.0) for d in wed]}
        return BU.build_central_bank(_cfg("usd"), D, None)

    def test_treasury_cash_does_not_move_the_fed_vote(self):
        quiet = self._cb(lambda k: 800000.0 + (k % 4) * 1000)
        heavy = self._cb(lambda k: 800000.0 + (k % 4) * 1000 if k < 229 else 1100000.0)
        self.assertEqual(quiet["signals"]["score"], heavy["signals"]["score"])
        self.assertEqual(set(heavy["signals"]["components"]["flow"]) & {"tga_status", "net_liquidity_band"}, set())
        self.assertEqual(heavy["derived"]["tga_status"]["badge"], "HEAVY DRAIN")  # still published


class SeriesFreshness(unittest.TestCase):
    CFG = {"limits_days": {"daily": 7, "monthly": 80}, "events": {"xxx": ["auction"]}}

    def test_each_series_on_its_own_rhythm(self):
        e = lambda d, f="daily", **k: dict({"value": 1.0, "date": d, "frequency": f, "label": "L"}, **k)
        b = {"fiscal": {"series": {"ok": e("2026-12-24"), "old": e("2026-10-01"), "auction": e("2026-10-01"), "month": e("2026-10-01", "monthly"),
                                   "wait": e("2026-12-01", next_publication="2027-01-04"), "empty": {"value": None, "date": None, "frequency": "daily"}},
                        "coverage_gap": {"issuers": {"FR": "2026-10-21"}, "votes": False}}}
        m = SF.measure("XXX", b, [{"block": "rates", "key": "y", "date": "2026-12-17", "status": "stale", "label": "Y"}], date(2026, 12, 26), self.CFG)
        self.assertEqual((m["on_time"], m["events"], m["waiting_official"], m["late"], m["total"]), (2, 1, 1, 3, 7))
        self.assertEqual([x["key"] for x in m["late_series"]], ["old", "issuance_FR", "y"])


if __name__ == "__main__":
    unittest.main()
