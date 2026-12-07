"""JPY t581u checks against saved primary-source inputs."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import csv
import json
from math import inf, nextafter
from datetime import date, datetime, timedelta, timezone
import tempfile
import unittest
from pathlib import Path

from . import ops_jpy as J
from . import funding_jpy as funding
from .calendar_jpy import purchase_schedules, upcoming
from .flows_jpy import portfolio_block
from .providers_jpy import BojDailyCabProvider, MofAuctionHtmlProvider, MofReceiptsProvider, xlsx_cells
from .blocks_jpy_t581u import reconcile_accounts
from .blocks_jpy_v04 import fiscal_weeks

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "ingest" / "fixtures" / "t581u"
CONFIG = json.loads((ROOT / "config" / "jpy.json").read_text())


class DailyReleaseTests(unittest.TestCase):
    def test_definitive_signs(self):
        fixture = FIX / "jd20261203.xlsx"
        parsed = J.parse_daily_file(fixture.read_bytes(), fixture.name)
        selected, missing, _ = BojDailyCabProvider.extract(xlsx_cells(fixture.read_bytes()), "H")
        self.assertEqual(parsed["date"], "2026-12-03")
        self.assertEqual(missing, [])
        for key, expected in {"banknotes": -700, "treasury": 6300, "net_change": 7800, "mbase": 5140000}.items():
            self.assertEqual(parsed["final"][key], expected)
            self.assertEqual(selected[key], expected)
        self.assertIsNone(parsed["proj"]["mbase"])
        self.assertIsNone(parsed["prov"]["mbase"])

    def test_archive_accepts_only_definitive_observations(self):
        jd = J.parse_daily_file((FIX / "jd20261203.xlsx").read_bytes(), "jd20261203.xlsx")
        old_fixtures = ROOT / "fixtures" / "jpy_hist"
        previews = [J.parse_daily_file((old_fixtures / name).read_bytes(), name)
                    for name in ("jx20260910.xlsx", "jp20260911.xlsx")]
        with tempfile.TemporaryDirectory() as tmp:
            archive = str(Path(tmp) / "archive.csv")
            J.merge_daily_archive(archive, previews)
            rows = J.merge_daily_archive(archive, [jd, *previews], final_only=True)
            self.assertEqual([(r["date"], r["version"]) for r in rows], [("2026-12-03", "final")])
            self.assertEqual(J.merge_daily_archive(archive, [jd], final_only=True), rows)

    def test_release_clock_handles_weekend_holiday_and_month_end(self):
        self.assertEqual(J.daily_release_at("2026-11-02", "jd", CONFIG), "2026-11-04T10:00:00+09:00")
        self.assertEqual(J.daily_release_at("2026-11-30", "jx", CONFIG), "2026-11-30T19:00:00+09:00")
        self.assertEqual(J.daily_release_at("2026-12-01", "jp", CONFIG), "2026-11-30T19:00:00+09:00")
        self.assertEqual(J.daily_release_at("2027-01-04", "jp", CONFIG), "2026-12-30T18:00:00+09:00")

    def test_only_live_boj_urls(self):
        source = CONFIG["sources"]["boj_daily_cab"]
        for kind in ("jd", "jx", "jp"):
            fetched = BojDailyCabProvider(source["url_final"].split("jd/")[0]).url(kind, "2026-12-03")
            self.assertTrue(fetched.startswith(source["index"].replace("index.htm", "d_release/")))
        obsolete = "www" + "3.boj.or.jp"
        code_roots = (ROOT / "ingest", ROOT / "tools", ROOT / ".github")
        for directory in code_roots:
            for path in directory.rglob("*"):
                if path.suffix in {".py", ".sh", ".js", ".yml", ".yaml"}:
                    self.assertNotIn(obsolete, path.read_text(encoding="utf-8"), str(path))
        self.assertNotIn(obsolete, json.dumps(source))


class AuctionTests(unittest.TestCase):
    def setUp(self):
        self.rows = MofAuctionHtmlProvider.parse_calendar((FIX / "cal2611e.htm").read_text())

    def test_competitive_and_non_price_auction_settle_once(self):
        auction = next(r for r in self.rows if r["date"] == "2026-11-05")
        read = lambda name: (FIX / ("eresul_eresul" + name + ".htm")).read_text()
        self.assertTrue(auction["npc2_href"].endswith("eresul20261105a.htm"))
        with self.assertRaisesRegex(ValueError, "Non-price competitive II"):
            MofAuctionHtmlProvider.parse_settlement(read("20261105"), auction)
        [record] = MofAuctionHtmlProvider.parse_settlement(read("20261105"), auction, read("20261105a"))
        self.assertEqual((record["issue"], record["maturity"]), ("2026-11-06", "2036-09-20"))
        self.assertEqual((record["accepted"], record["npc1"], record["npc2"], record["issued_total"]),
                         (19719, 6266, 2439, 28424))

    def test_bill_discount_uses_auction_price_and_face_at_maturity(self):
        auction = next(r for r in self.rows if r["date"] == "2026-11-06")
        html = (FIX / "etbill_etbillresul_eresul20261106.htm").read_text()
        [record] = MofAuctionHtmlProvider.parse_settlement(html, auction)
        self.assertEqual((record["issue_no"], record["issue"], record["maturity"]), (1417, "2026-11-09", "2027-02-15"))
        self.assertEqual((record["accepted"], record["npc1"], record["avg_price"]), (23832.9, 7167, 99.6679))
        self.assertEqual(J.tbill_cash_ledger([record, record])[1417]["issue_cash"], 30896.949)
        self.assertEqual(J.tbill_cash_ledger([record])[1417]["redemption_cash"], 30999.9)

    def test_reopening_amounts_reconcile_to_result(self):
        auction = next(r for r in self.rows if r["date"] == "2026-11-20" and r["reopening_href"])
        read = lambda name: (FIX / ("eresul_eresul" + name + ".htm")).read_text()
        self.assertTrue(auction["reopening_href"].endswith("eresul20261120a.htm"))
        rows = MofAuctionHtmlProvider.parse_settlement(read("20261120"), auction, read("20261120a"))
        self.assertEqual(len(rows), 34)
        self.assertEqual(sum(row["issued_total"] for row in rows), 6991)
        self.assertTrue(all(row["issue"] == "2026-11-24" for row in rows))

    def test_merge_uses_xls_coverage_and_withholds_unknown_settlements(self):
        archive = [dict(type_jp="2年債", issue_no=490, auction="2026-10-29", issue="2026-11-02",
                        maturity="2028-11-01", issued_total=29303, coupon=1)]
        next_issue = dict(archive[0], issue_no=491, auction="2026-11-05", issue="2026-11-06", issued_total=100)
        calendar = [dict(date="2026-10-29", settlements=[dict(archive[0], issued_total=999)]),
                    dict(date="2026-11-05", settlements=[next_issue, next_issue])]
        jgb, _, cutoff, old_cutoff, gaps = J.merge_mof_results(archive, [], calendar, "2026-11-06")
        self.assertEqual([r["issued_total"] for r in jgb], [29303, 100])
        self.assertEqual((cutoff, old_cutoff, gaps), ("2026-11-06", "2026-11-02", []))
        calendar.append(dict(date="2026-11-04", settlement_date="2026-11-05"))
        self.assertEqual(J.merge_mof_results(archive, [], calendar, "2026-11-06")[2], "2026-11-04")

    def test_weekly_sign_and_reconciliation(self):
        flows = {"net_issuance_private_daily": [("2026-11-02", 0), ("2026-11-04", -4),
                                                  ("2026-11-05", 5), ("2026-11-06", -10),
                                                  ("2026-11-09", 0)],
                 "issued_jgb": [("2026-11-04", -4)], "issued_tbill": [("2026-11-06", -10)],
                 "matured_tbill": [("2026-11-05", 5)]}
        week, partial = fiscal_weeks(flows, J.holidays(CONFIG), "2026-11-09")
        self.assertEqual((week["value"], week["sessions"], week["partial_week"]), (-9, 4, False))
        self.assertEqual(week["reconciliation"]["Unexplained residual"], 0)
        self.assertTrue(partial["partial_week"])


class FundingTests(unittest.TestCase):
    def test_prior_percentiles_thin_guard_and_discretionary_support(self):
        start = date(2024, 3, 21)
        days = [(start + timedelta(days=i)).isoformat() for i in range(180)
                if (start + timedelta(days=i)).weekday() < 5][:126]
        spread = [(day, -2.3) for day in days[:120]]
        shock = [(day, 10) for day in days[120:124]]
        series = spread + shock + [(days[124], -2.3)]
        rows = funding.replay(CONFIG, series)
        self.assertTrue(rows[118]["era_thin"])
        self.assertFalse(rows[119]["era_thin"])
        self.assertEqual(rows[120]["p97"], -2.3)
        self.assertEqual(rows[121]["level"], "FRICTION")
        with_support = funding.replay(CONFIG, series, {days[120]})
        self.assertEqual(with_support[121]["level"], "STRESS")
        self.assertEqual(with_support[124]["level"], "FRICTION")
        self.assertEqual(funding.replay(CONFIG, spread[:5] + [(days[5], 20)], {days[5]})[-1]["level"], "NORMAL")

    def test_two_sided_band_uses_offsets_with_origins(self):
        t = CONFIG["t581u"]
        width = t["funding"]["band"]["value"]["ceiling_offset_bps"]
        cuts = funding.band_cuts(CONFIG, width)
        self.assertNotIn("band_position", CONFIG["blocks"]["rates"]["thresholds"])
        self.assertEqual(funding.band_level(cuts["floor_leak_low"], cuts), "FLOOR LEAK")
        self.assertEqual(funding.band_level(nextafter(cuts["floor_leak_low"], inf), cuts), "FLOOR LEAK WATCH")
        self.assertEqual(funding.band_level(nextafter(cuts["floor_leak_watch_low"], -inf), cuts), "FLOOR LEAK WATCH")
        self.assertEqual(funding.band_level(cuts["floor_leak_watch_low"], cuts), "NORMAL")
        self.assertEqual(funding.band_level(nextafter(cuts["watch"], -inf), cuts), "NORMAL")
        self.assertEqual(funding.band_level(nextafter(cuts["stress"], -inf), cuts), "WATCH")
        self.assertEqual(funding.band_level(-2.3 / width, cuts), "NORMAL")
        self.assertEqual(funding.band_level(cuts["watch"], cuts), "WATCH")
        self.assertEqual(funding.band_level(cuts["stress"], cuts), "STRESS")
        self.assertEqual(t["funding"]["stress_abs_floor_bps"]["status"], "DECIDIDO")
        self.assertIn("https://", t["funding"]["stress_abs_floor_bps"]["origin"])
        for key in ("funding_band_upper_watch_offset_bps",
                    "funding_band_lower_watch_offset_bps", "funding_band_lower_leak_offset_bps"):
            self.assertIn("https://", t["pending"][key]["origin"])
            self.assertEqual(t["pending"][key]["status"], "PENDIENTE DE DECISIÓN DE SANDER")

    def test_band_cuts_follow_every_config_offset_and_the_effective_width(self):
        config = deepcopy(CONFIG)
        t = config["t581u"]
        t["funding"]["stress_abs_floor_bps"]["value"] = 4
        for direction, part, offset in (("upper", "watch", 2), ("lower", "watch", -5), ("lower", "leak", -7)):
            t["pending"][f"funding_band_{direction}_{part}_offset_bps"]["value"] = offset
        for width in (20, 40):
            with self.subTest(width=width):
                cuts = funding.band_cuts(config, width)
                self.assertEqual(cuts, dict(floor_leak_low=-7/width, floor_leak_watch_low=-5/width,
                                            watch=2/width, stress=4/width))
                for name, level in (("floor_leak_low", "FLOOR LEAK"), ("watch", "WATCH"), ("stress", "STRESS")):
                    self.assertEqual(funding.band_level(cuts[name], cuts), level)

    def test_published_band_counts_match_the_weighted_tona_replay(self):
        with (ROOT / "validation/jpy_funding_stress.csv").open() as stream:
            era = CONFIG["t581u"]["funding"]["era_start"]["value"]
            spread = [float(row["daily_bps"]) for row in csv.DictReader(stream) if row["date"] >= era]
        report = json.loads((ROOT / "validation/jpy_t583u_band_counts.json").read_text())
        width = report["current_width_bps"]
        cuts = funding.band_cuts(CONFIG, width)
        self.assertEqual((len(spread), min(spread), max(spread)),
                         (report["sessions"], report["min_bps"], report["max_bps"]))
        counts = Counter(funding.band_level(value / width, cuts) for value in spread)
        self.assertEqual({key: counts[key] for key in report["class_counts"]}, report["class_counts"])

    def test_only_confirmed_non_scheduled_operations_or_clf_count(self):
        ops = [
            {"date": "2026-12-02", "kind": "jgb_purch", "instrument_en": "Up to 1 year", "allotted": 100},
            {"date": "2026-12-03", "kind": "jgb_purch", "instrument_en": "Up to 1 year", "allotted": 100},
            {"date": "2026-12-04", "kind": "jgb_purch", "instrument_en": "Up to 1 year", "allotted": 0},
            {"date": "2026-09-29", "kind": "jgb_purch", "instrument_en": "Up to 1 year", "allotted": 50},
        ]
        self.assertEqual(funding.support_days(CONFIG, {"clf_new": [("2026-12-07", 5)]}, ops),
                         {"2026-12-03", "2026-12-07"})


class CalendarAndPublicationTests(unittest.TestCase):
    def test_boj_purchase_plan_dates_and_mof_schedule_exceptions(self):
        schedule = purchase_schedules(CONFIG)
        source = (FIX / "mpr261130a.txt").read_text()
        self.assertIn("12/9、16", source)
        self.assertIn("12/23", source)
        self.assertEqual(schedule["boj_purchase_1to3y"]["dates"][-2:], ["2026-12-10", "2026-12-17"])
        self.assertEqual(schedule["boj_purchase_iib"]["dates"][-1], "2026-12-24")
        events = upcoming(CONFIG, {}, datetime(2026, 12, 8, tzinfo=timezone.utc))
        decision = next(event for event in events if event["title"] == "BoJ Monetary Policy Meeting decision")
        self.assertEqual(decision["date"], "2026-12-18")
        self.assertIn("no fixed time", decision["time_local"])
        flows = [e["date"] for e in events if e["type"] == "portfolio_flows"]
        self.assertIn("2027-01-07", flows)
        self.assertIn("2027-01-15", flows)
        self.assertNotIn("2026-12-31", flows)
        self.assertTrue(all(e.get("source_url", "").startswith("https://") for e in events))

    def test_retired_deduced_intervention_is_absent_from_published_jpy(self):
        def check(value, authorized=False):
            if isinstance(value, dict):
                local = authorized or str(value.get("source_id") or value.get("source_url") or "").startswith(
                    "https://www.mof.go.jp/english/policy/international_policy/reference/feio/")
                for key, element in value.items():
                    if key in {"mof_fx_intervention_monthly", "mof_fx_intervention_quarterly"}:
                        check(element, True)
                    else:
                        check(key, local)
                        check(element, local)
            elif isinstance(value, list):
                for item in value:
                    check(item, authorized)
            elif isinstance(value, str) and "intervention" in value.lower():
                self.assertTrue(authorized or value == "Unexplained Treasury flow (residual — NOT an estimate of FX intervention)", value)
        for path in (ROOT / "data" / "jpy").glob("*.json"):
            check(json.loads(path.read_text()))

    def test_fiscal_ledger_keeps_up_with_published_settlements(self):
        fiscal = json.loads((ROOT / "data" / "jpy" / "fiscal.json").read_text())
        daily = fiscal["derived"]["net_issuance_private_daily"]
        calendar = json.loads((ROOT / "history" / "jpy" / "_auction_calendar.json").read_text())
        today = date.fromisoformat(fiscal["generated_at"][:10])
        settled = [r["settlement_date"] for r in calendar
                   if r.get("settlement_date") and r["settlement_date"] <= today.isoformat()]
        self.assertTrue(settled)
        self.assertIsNotNone(daily["date"])
        last = daily["date"]
        if any(last < day for day in settled):
            self.assertLessEqual(self._uncovered_sessions(last, today.isoformat()), 5,
                                 f"JPY net issuance ends {last}; the MoF schedule has settlements through {max(settled)}")

    @staticmethod
    def _uncovered_sessions(last_data, last_settlement):
        start = date.fromisoformat(last_data) + timedelta(days=1)
        return len(set(J.business_days(start.isoformat(), last_settlement)) - J.holidays(CONFIG))

    def test_settlement_gap_excludes_weekend_and_holiday_and_detects_sixth_session(self):
        self.assertEqual(self._uncovered_sessions("2026-11-02", "2026-11-10"), 5)
        self.assertEqual(self._uncovered_sessions("2026-11-02", "2026-11-11"), 6)


class ReferenceChecks(unittest.TestCase):
    def test_boj_operation_sums_require_observed_returns_without_unknown_allotments(self):
        closed = J.holidays(CONFIG)
        known = {"date": "2026-11-04", "kind": "jgb_purch", "start": "2026-11-05", "allotted": 100}
        unknown = {"date": "2026-11-05", "kind": "pooled", "start": "2026-11-05",
                   "end": "2026-11-06", "allotted": None}
        usd = {"date": "2026-11-06", "kind": "usd_funds", "start": "2026-11-06", "allotted": None}
        rows = [known, unknown, usd]
        dates = J.covered_operation_days(rows, closed)
        self.assertEqual(dates, ["2026-11-04"])
        self.assertEqual(J.ops_flows(rows, {}, dates, today="2026-11-06")["ops_net_daily"], [("2026-11-04", 0)])

    def test_mof_masthead_distinguishes_actual_release_from_prospect(self):
        rows = [["Ministry of Finance"], [46358.0],
                ["Receipts and Payments of the Treasury Funds with the Private Sector"],
                ["（Preliminary Figures for Nov.2026）"]]
        self.assertEqual(MofReceiptsProvider.publication_date(rows), "2026-12-02")
        rows[-1] = ["（Prospect for Dec.2026)"]
        self.assertIsNone(MofReceiptsProvider.publication_date(rows))

    def test_loans_and_banknotes_reconcile_independent_published_balances(self):
        begin, end = "2026-11-02", "2026-11-04"  # Nov 3 was a BoJ holiday.
        cb = {"series": {"boj_loans": {"date": end}, "banknotes": {"date": end}}, "derived": {}}
        inputs = {
            "ac_boj_loans": [(begin, 1000), (end, 1120)],
            "ac_banknotes": [(begin, 20000), (end, 20200)],
            "banknotes": [(end, -200)],
            "_boj_operations": [{"kind": "pooled", "date": end, "start": end,
                                  "end": "2026-11-05", "allotted": 100}],
        }
        reconcile_accounts(CONFIG, cb, inputs)
        loan_row = cb["derived"]["boj_loans_reconciliation"]["reconciliation_rows"][-1]
        self.assertEqual((loan_row["expected_balance"], loan_row["residual"]), (1100, 20))
        self.assertEqual(cb["series"]["boj_loans"]["reconciliation_state"], "CONTRADICE")
        self.assertEqual(cb["series"]["banknotes"]["reconciliation_state"], "CONFIRMA")
        inputs["_boj_operations"][0]["allotted"] = None
        reconcile_accounts(CONFIG, cb, inputs)
        self.assertEqual(cb["series"]["boj_loans"]["reconciliation_state"], "SIN DATO NUEVO")


class PortfolioTests(unittest.TestCase):
    def test_portfolio_reallocation_and_missing_release(self):
        from zoneinfo import ZoneInfo

        observed = {"portfolio_repatriation_4w": [
            ("2026-11-07", -10), ("2026-11-14", 0), ("2026-11-21", 10), ("2026-11-28", 20)]}
        tz = ZoneInfo("Asia/Tokyo")
        before = portfolio_block(CONFIG, observed, datetime(2026, 12, 10, 8, 49, tzinfo=tz))
        self.assertEqual(before["signals"]["score"], 1)
        self.assertEqual(before["series"]["portfolio_repatriation_4w"]["published"], "2026-12-03T08:50:00+09:00")
        due = portfolio_block(CONFIG, observed, datetime(2026, 12, 10, 8, 50, tzinfo=tz))
        self.assertEqual(due["signals"]["traffic_light"], "NONE")
        self.assertIsNone(due["signals"]["score"])
        self.assertEqual(CONFIG["regime"]["weights"], {"central_bank": .30, "rates": .30, "fiscal": .20,
                                                        "banking": .10, "portfolio_flows": .10})


if __name__ == "__main__":
    unittest.main()
