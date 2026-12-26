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
from . import liquidity_reporter as LR
from . import notify as NT
from . import ops_eur as O
from . import series_freshness as SF
from .blocks_gbp_t597u import fiscal_flow, weekly_report_freshness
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
            self.assertEqual(r[0]["capture"], "LATE_CAPTURE")
            t = J.live_tracking(root)
            self.assertEqual((t["fridays_archived"], t["fridays_late_capture"]), (0, 1))  # not known that Friday: out of the strict sample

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

    def test_bulletin_says_who_is_missing(self):
        fi = {"derived": {"net_issuance_private_5d": {"value": 5000.0, "date": "2026-12-24"}}, "series": {}, "coverage_gap": {"issuers": {"FR": "2026-10-21"}}}
        self.assertIn("EST, sin subastas de FR desde 2026-10-21", LR._build_eur({}, fi, {})["treasury_message"])
        self.assertNotIn("EST", LR._build_eur({}, dict(fi, coverage_gap={}), {})["treasury_message"])

    def test_spanish_weekend_settlement_keeps_the_printed_date(self):
        page = "<table>" + "".join("<tr><td>%s</td><td>%s</td></tr>" % x for x in (
            ("Fecha subasta", "09/12/2026"), ("Fecha de liquidación", "12/12/2026"), ("Fecha vencimiento", "05/03/2027"), ("Nominal adjudicado", "872,76"), ("Efectivo adjudicado", "867,24"))) + "</table>"
        r = O.es_parse_auction_page(page, "Subasta de Letras a 3 meses", "1")[0]
        self.assertEqual((r["settlement_printed"], r["settlement"], r["settlement_basis"]), ("2026-12-12", "2026-12-11", "BOE-A-2026-26764"))
        r = O.es_parse_auction_page(page.replace("09/12/2026", "02/12/2026").replace("12/12/2026", "05/12/2026"), "Subasta de Letras a 3 meses", "1")[0]
        self.assertEqual((r["settlement"], r["settlement_basis"][:3]), ("2026-12-04", "EST"))

    def test_spanish_listing_old_and_new_links(self):
        html = ('<a href="/x/resultado-ultimas-subastas/a?nid=11">Letras</a> 06/10/2026 '
                '<a href="https://www.tesoro.es/x?p=1&amp;entryId=305295&amp;q=2"><b>Bonos</b></a> 10/12/2026 '
                '<a href="https://www.tesoro.es/l?a=1&amp;w_cur=2">2</a>')
        got = O.es_parse_listing(html)
        self.assertEqual([(g["nid"], g["date"]) for g in got], [("11", "2026-10-06"), ("305295", "2026-12-10")])
        self.assertEqual(got[1]["href"], "https://www.tesoro.es/x?p=1&entryId=305295&q=2")
        self.assertEqual(O.es_page_url(html, 1), "https://www.tesoro.es/l?a=1&w_cur=2")


class DollarTreasurySign(unittest.TestCase):
    def _run(self, score, ntf, confirmed="DRAIN", day="2026-12-23", today="2026-12-26"):
        cfg = _cfg("usd")
        blk = {"signals": {"score": score, "label": "x", "traffic_light": "RED"}, "as_of": "2026-12-23", "series": {},
               "derived": {"ntf_60d": {"value": ntf, "date": day, "unit": "USD millions"}}}
        prev = {"regimes": {"fiscal": {"state": {"confirmed": confirmed, "recent": [["2026-12-22", score]]}}}}
        return classify_regime(cfg, {"fiscal": blk}, prev, today=today)["regimes"]["fiscal"]

    def test_injection_with_a_low_score_is_not_a_drain(self):
        r = self._run(0.4, 648024.0)
        self.assertEqual((r["regime"], r["confirmed"], r["composite_relative"]["band"]), ("NEUTRAL", "NEUTRAL", "BELOW_BAND"))
        self.assertEqual((r["state"]["confirmed"], r["canonical_traffic_light"]), ("DRAIN", "YELLOW"))
        self.assertNotIn("SLOWER", r["composite_relative"]["label"])  # the score is low, the 60-session flow is above its average

    def test_real_drain_stays_a_drain(self):
        r = self._run(0.4, -20000.0)
        self.assertEqual((r["regime"], r["canonical_traffic_light"]), ("DRAIN", "RED"))
        self.assertNotIn("composite_relative", r)

    def test_injection_needs_a_flow_above_zero(self):
        self.assertEqual(self._run(1.9, 5.0, "INJECTION")["regime"], "INJECTION")
        self.assertEqual(self._run(1.9, -5.0, "INJECTION")["regime"], "NEUTRAL")

    def test_zero_is_neutral_on_both_sides(self):
        self.assertEqual(self._run(0.4, 0.0)["regime"], "NEUTRAL")
        self.assertEqual(self._run(1.9, 0.0, "INJECTION")["regime"], "NEUTRAL")

    def test_missing_unreadable_or_old_flow_gives_no_signal(self):
        for ntf in (None, float("nan"), float("inf"), "n/a"):
            self.assertEqual(self._run(0.4, ntf)["regime"], "NO SIGNAL")
        self.assertEqual(self._run(0.4, 648024.0, today="2026-12-30")["regime"], "NEUTRAL")
        r = self._run(0.4, 648024.0, today="2026-12-31")
        self.assertEqual((r["regime"], r["confirmed"], r["score"], r["canonical_traffic_light"]), ("NO SIGNAL", "NO SIGNAL", None, "NONE"))
        self.assertEqual(self._run(0.4, 648024.0, day=None)["regime"], "NO SIGNAL")

    def test_horizons_show_a_short_drain_inside_a_long_injection(self):
        days = [(date(2025, 6, 2) + timedelta(n)).isoformat() for n in range(400)]
        ntf = [(d, 100.0 if k < 393 else -50.0) for k, d in enumerate(days)]
        iss, red = [(d, 80.0) for d in days], [(d, 20.0) for d in days]
        level, tga = 1000.0, [("2025-06-01", 1000.0)]
        for d, v in ntf:
            level += 60.0 - v
            tga.append((d, level))
        r = {x["sessions"]: x for x in BU.treasury_horizons(ntf, iss, red, tga, "USD millions")["rows"]}
        self.assertEqual((r[7]["net_flow"], r[7]["direction"], r[60]["direction"], r[60]["against_average"]), (-350.0, "DRAIN", "INJECTION", "BELOW"))
        for x in r.values():
            self.assertAlmostEqual(x["net_flow"] + x["debt_operations"], x["reserve_effect"])


class MethodChange(unittest.TestCase):
    def _ev(self, prev_method):
        base = {"as_of": "2026-12-23", "central_bank": "NEUTRAL", "blocks": {}, "blocks_asof": {}, "blocks_cadence": {}, "gate": True, "gate_failures": [], "errors": [],
                "flags": [], "streaks": {}, "blocks_meta": {}, "liquidity_bulletin": {}, "auto_repair_actions": [], "lane": "daily"}
        cur = dict(base, method_version="m2", general="NEUTRAL", fiscal="NEUTRAL")
        prev = dict(base, method_version=prev_method, general="LIQUIDITY_DRAIN", fiscal="DRAIN")
        return NT.events_for("usd", cur, prev, {}, None, {})

    def test_new_method_is_one_technical_notice(self):
        got = self._ev(None)
        self.assertEqual(len(got), 1)
        self.assertIn("CAMBIO DE MÉTODO", got[0])
        self.assertNotIn("RÉGIMEN GENERAL", got[0])

    def test_same_method_is_a_normal_alert(self):
        got = self._ev("m2")
        self.assertEqual(len(got), 2)
        self.assertIn("RÉGIMEN GENERAL", got[0])


class SterlingWeek(unittest.TestCase):
    def test_week_votes_until_the_margin_ends(self):
        cfg = _cfg("gbp")
        weeks = [(date(2025, 12, 10) + timedelta(weeks=i)).isoformat() for i in range(21)]
        fr = weekly_report_freshness(date.fromisoformat(weeks[-1]), date.fromisoformat(weeks[-1]), cfg)
        grace = date.fromisoformat(fr["iadb_grace_through"])

        def score(day):
            card = {"date": weeks[-1], "value": -10, "status": "fresh", "history": {"dates": weeks, "values": list(range(-10, 10)) + [-10]}}
            b = {"as_of": weeks[-1], "signals": {}, "derived": {"exchequer_residual_weekly": card}}
            fiscal_flow(cfg, b, day)
            return b["signals"]["score"]
        publication = date.fromisoformat(fr["next_publication"])
        self.assertLessEqual(publication, grace)
        self.assertEqual((score(publication), score(grace), score(grace + timedelta(days=1))), (-1, -1, None))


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
