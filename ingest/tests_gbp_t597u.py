"""Regression checks for GBP t597u."""
import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .blocks_gbp import build_rates
from .blocks_gbp_t597u import annotate_states, price_transmission, reference_mix
from .liquidity_reporter import _build_gbp_t597u
from . import funding_gbp as F
from .calendar_gbp import apply_osf_calendar, event_schedules, sonia_freshness, upcoming, weekly_report_lag
from .fiscal_gbp import bill_cash, build_weekly
from .event_freshness import apply
from .run import fetch_gbp


CFG = json.loads((Path(__file__).resolve().parents[1] / "config" / "gbp.json").read_text())


class SoniaClockTest(unittest.TestCase):
    def test_same_reference_day_as_bank_rate(self):
        output = build_rates(CFG, {
            "IUDSOIA": [("2026-11-04", 3.73), ("2026-11-05", 3.98)],
            "IUDBEDR": [("2026-11-04", 3.75), ("2026-11-06", 4.0)],
        })
        self.assertEqual(output["series"]["overnight_rate"]["reference_date"], "2026-11-05")
        spread = output["derived"]["overnight_minus_policy_bps"]
        self.assertEqual((spread["reference_date"], spread["value"]), ("2026-11-04", -2.0))

    def test_distribution_prices_and_volume_on_reference_day(self):
        day = "2026-12-03"
        prices = {"IUDSOIA": 3.986, "IUDBEDR": 4, "IUDZLS6": 3.95, "IUDZLS7": 3.97,
                  "IUDZLS8": 3.99, "IUDZLS9": 4, "IUDZLT2": 75000}
        rates = build_rates(CFG, {code: [(day, value)] for code, value in prices.items()})
        self.assertEqual(rates["derived"]["sonia_dispersion_bps"]["value"], 5)
        self.assertEqual(rates["derived"]["sonia_p10_minus_policy_bps"]["value"], -5)
        self.assertEqual(rates["derived"]["sonia_p90_minus_policy_bps"]["value"], 0)
        self.assertEqual(rates["series"]["sonia_volume"]["unit"], "GBP millions")
        for key in ("sonia_p10", "sonia_p25", "sonia_p75", "sonia_p90", "sonia_volume"):
            self.assertEqual(rates["series"][key]["reference_date"], day)

    def test_benchmark_and_iadb_clocks_skip_uk_holidays(self):
        last = date(2026, 12, 23)
        before = sonia_freshness(last, datetime.fromisoformat("2026-12-30T09:59:59+00:00"), CFG)
        after = sonia_freshness(last, datetime.fromisoformat("2026-12-30T10:00:00+00:00"), CFG)
        self.assertEqual(before["benchmark_publication_at"], "2026-12-24T09:00:00+00:00")
        self.assertEqual(before["iadb_publication_due_at"], "2026-12-29T10:00:00+00:00")
        self.assertEqual(before["status"], "fresh")
        self.assertEqual(after["status"], "stale")

    def test_summer_uses_london_time(self):
        out = sonia_freshness(date(2026, 8, 27), datetime.fromisoformat("2026-09-01T09:00:00+00:00"), CFG)
        self.assertEqual(out["iadb_publication_due_at"], "2026-09-01T10:00:00+01:00")
        self.assertEqual(out["status"], "fresh")


class FundingTest(unittest.TestCase):
    @staticmethod
    def sessions():
        day = date(2025, 12, 8)
        dates = []
        while len(dates) < 127:
            if day.weekday() < 5 and day.isoformat() not in F.uk_holidays(CFG):
                dates.append(day.isoformat())
            day += timedelta(days=1)
        return dates

    def test_stress_requires_support_prior_cuts_and_approved_floor(self):
        days = self.sessions()
        spread = list(zip(days, [-2.0] * 119 + [3.0] * 6 + [-2.0, -3.0]))
        support = {days[122]}
        live = F.replay(CFG, spread, support)
        without_support = F.replay(CFG, spread, proposed_floor=True)
        research = F.replay(CFG, spread, support, proposed_floor=True)
        self.assertTrue(research[118]["era_thin"])
        self.assertFalse(research[119]["era_thin"])
        self.assertEqual(research[119]["p97"], -2)
        self.assertFalse(any(row["level"] == "STRESS" for row in live))
        self.assertFalse(any(row["level"] == "STRESS" for row in without_support))
        self.assertEqual(research[122]["level"], "STRESS")
        self.assertEqual(research[-1]["level"], "FRICTION")

    def test_funding_window_restarts_after_missing_session(self):
        days = self.sessions()[:8]
        rows = F.replay(CFG, [(day, -1.9) for day in days if day != days[5]])
        self.assertEqual(rows[4]["mean5_bps"], -1.9)
        self.assertIsNone(rows[-1]["mean5_bps"])

    def test_band_boundaries_and_width(self):
        cuts = F.band_cuts(CFG, 15)
        old_cuts = F.band_cuts(CFG, 25)
        for key in cuts:
            self.assertAlmostEqual(cuts[key] * 15, old_cuts[key] * 25)
        self.assertEqual(cuts["watch"], CFG["t597u"]["pending"]["upper_watch_bps"]["value"] / 15)
        lower, watch, upper, stress = (cuts[key] for key in ("floor_leak_low", "floor_leak_watch_low", "watch", "stress"))
        self.assertEqual([F.band_level(x, cuts) for x in (lower, lower + 0.001, watch, upper, stress)],
                         ["FLOOR LEAK", "FLOOR LEAK WATCH", "NORMAL", "WATCH", "STRESS"])
        self.assertEqual(F.band_level(-1.99 / 15, cuts), "NORMAL")


class TransmissionTest(unittest.TestCase):
    def test_observed_prices_vote_only_by_common_reference_date(self):
        now = datetime(2026, 12, 8, 9, 30, tzinfo=timezone.utc)
        days = ["2026-12-02", "2026-12-03", "2026-12-04"]
        spread = {"date": days[1], "value": -1.0, "status": "fresh",
                  "label": "SONIA − Bank Rate", "history": {"dates": days[:2], "values": [-2, -1]}}
        gilt = {"date": days[-1], "value": 4.8, "status": "fresh", "label": "5-year gilt",
                "history": {"dates": days, "values": [4.5, 4.6, 4.8]}}
        rates = {"series": {"bond_5y": gilt}, "derived": {"overnight_minus_policy_bps": spread}}
        bank = {"as_of": days[0], "derived": {}}
        curves = {"ois_2y": list(zip(days, [3.8, 3.9, 4.0])), "ois_5y": list(zip(days, [4.0, 4.1, 4.2]))}
        price_transmission(CFG, bank, rates, curves, now)
        vote = bank["derived"]["price_transmission"]
        self.assertEqual((vote["date"], vote["value"], vote["status"]), (days[1], -1, "fresh"))


class StateLabelsTest(unittest.TestCase):
    def test_dynamic_state_twins_follow_engine_codes(self):
        obj = {"regimes": {"central_bank": {"confirmed": "INJECTION", "state": {"raw": "INJECTION"}}},
               "derived": {"funding_stress_5d": {"label_es": "Financiación", "level": "NORMAL"}}}
        annotate_states(obj)
        self.assertEqual(obj["regimes"]["central_bank"]["confirmed_es"], "INYECCIÓN")
        obj["regimes"]["central_bank"]["confirmed"] = "DRAIN"
        metric = obj["derived"]["funding_stress_5d"]
        metric["level"] = "FRICTION"
        annotate_states(obj)
        self.assertEqual(obj["regimes"]["central_bank"]["confirmed_es"], "DRENAJE")
        self.assertEqual(metric["level_es"], "FRICCIÓN")
        self.assertEqual(metric["label_es"], "Financiación")


class ReferenceMixTest(unittest.TestCase):
    def reference(self, change, now):
        item = {"date": "2026-10-31", "source_id": "HF6W", "status": "fresh", "change_abs": change}
        block = {"series": {"psnd": item}, "derived": {}, "signals": {"score": 1, "traffic_light": "GREEN", "flags": []}}
        reference_mix(CFG, "fiscal", block, datetime.fromisoformat(now))
        return block["signals"]

    def test_current_majority_and_a_direction(self):
        opposite = self.reference(20, "2026-12-08T11:00:00+00:00")
        self.assertEqual(opposite["score"], 0.7)
        self.assertEqual(opposite["mix"]["a_direction"], "INYECTA")
        self.assertEqual(opposite["b_confirmation"], "CONTRADICE")
        self.assertEqual(opposite["flags"], ["FISCAL_DIVERGENTE"])
        self.assertEqual(opposite["confidence"], "media")
        self.assertEqual(self.reference(-20, "2026-12-08T11:00:00+00:00")["b_confirmation"], "CONFIRMA")
        self.assertEqual(self.reference(0, "2026-12-08T11:00:00+00:00")["b_confirmation"], "SIN CONTRADICCIÓN")

    def test_overdue_reference_loses_its_weight(self):
        out = self.reference(20, "2026-12-22T07:00:00+00:00")
        self.assertEqual(out["score"], 1)
        self.assertEqual(out["mix"]["B"], 0)
        self.assertEqual(out["b_confirmation"], "SIN DATO NUEVO")


class TreasuryCashTest(unittest.TestCase):
    def test_bulletin_keeps_the_cash_sign(self):
        fiscal = {"derived": {"net_treasury_financing_weekly": {
            "date": "2026-12-02", "value": -800, "unit": "GBP millions", "status": "fresh",
            "frequency": "weekly", "label_en": "Net Treasury financing"
        }}}
        reg = {"regimes": {"fiscal": {"confirmed": "DRAIN"}}}
        bulletin = _build_gbp_t597u({}, fiscal, {}, {}, reg, en=True)
        self.assertEqual(bulletin["latest"]["fiscal"]["value"], -800)
        self.assertIn("Treasury drains", bulletin["treasury_message"])
        self.assertIn("−0.8 bn GBP", bulletin["treasury_message"])

    def test_discount_and_redemption_sign(self):
        rows = [{"issue_date": "2026-12-03", "maturity_date": "2026-12-09",
                 "size_m": "100", "average_price_gbp": "99.5"}]
        issue, maturity, missing = bill_cash(rows, "2026-12-09")
        self.assertEqual((issue["2026-12-03"], maturity["2026-12-09"], missing), (-99.5, 100, set()))
        archive = {f"2026-12-{d:02d}": {} for d in (3, 4, 7, 8, 9)}
        sources = {"d22d": rows + [{"issue_date": "2026-12-10", "maturity_date": "2027-01-10", "size_m": "10"}],
                   "d21e": [{"settlement": "2026-12-10", "type": "Cancellation"}]}
        full = build_weekly(CFG, sources, archive, [], "2026-12-09")[-1]
        self.assertEqual(full["net_financing_cash"], 0.5)
        self.assertFalse(full["partial_week"])
        self.assertEqual(full["sessions"], 5)
        sources["d21e"].append({"settlement": "2026-12-04", "type": "Outright", "clean_price": "99"})
        unpriced = build_weekly(CFG, sources, archive, [], "2026-12-09")[-1]
        self.assertTrue(unpriced["partial_week"])
        self.assertIsNone(unpriced["net_financing_cash"])


class EventCalendarTest(unittest.TestCase):
    @staticmethod
    def metric(day):
        return {"date": day, "value": 12, "status": "stale", "calendar_status": "stale"}

    def test_apf_pause_and_future_maturity(self):
        sale = self.metric("2026-09-15")
        redemption = self.metric("2026-10-22")
        blocks = {"central_bank": {"derived": {"apf_sales_daily": sale}},
                  "fiscal": {"derived": {"gilt_redeemed_apf": redemption}}}
        schedules = event_schedules(CFG, {"apf_redemptions_ahead": [("2027-01-06", 100)]}, "2026-12-08")
        notices = apply(CFG, blocks, schedules, date(2026, 12, 8))
        self.assertEqual(notices, {})
        self.assertEqual(sale["status"], "fresh")
        # cambio autorizado t611u (orden t618u): gilt_redeemed_apf es serie de evento, con el próximo vencimiento oficial
        self.assertEqual((redemption["status"], redemption["event_series"], redemption["next_event_date"]), ("reference", True, "2027-01-06"))
        apply(CFG, blocks, schedules, date(2027, 1, 7))
        self.assertEqual((redemption["status"], redemption["next_event_date"]), ("reference", "2027-01-06"))  # cambio autorizado t611u
        apply(CFG, blocks, schedules, date(2027, 1, 8))
        self.assertEqual(redemption["status"], "stale")
        self.assertEqual(redemption["next_publication"], "2027-01-06")

    def test_december_operations_against_saved_official_calendar(self):
        document = (Path(__file__).parent / "fixtures" / "t597u" / "boe_operations_december_2026.txt").read_text()
        self.assertRegex(document, r"22 +Tue +STR \(Matures\s+07/01/2027")
        now = datetime(2026, 12, 8, 9, tzinfo=timezone.utc)
        events, notes = upcoming(CFG, {}, now)
        self.assertIn("paused", notes["apf"]["label_en"])
        str_dates = {e["date"] for e in events if e["title"] == "Short-Term Repo" and not e["tentative"]}
        self.assertEqual(str_dates, {"2026-12-10", "2026-12-17", "2026-12-22"})
        self.assertEqual(max(e["date"] for e in events), "2027-01-29")
        mpc = next(e for e in events if e["title"].startswith("MPC decision"))
        self.assertEqual((mpc["date"], mpc["time_wat"], mpc["tentative"]), ("2026-12-17", "13:00 WAT", True))
        self.assertTrue(all(e["source_url"].startswith("https://") for e in events))

    def test_osf_release_uses_following_maintenance_period(self):
        entry = self.metric("2026-09-17")
        apply_osf_calendar(CFG, entry, date(2026, 12, 8))
        self.assertEqual(entry["status"], "reference")
        self.assertEqual(entry["calendar_status"], "fresh")
        self.assertEqual(entry["published"], "2026-11-25")
        self.assertEqual(entry["next_publication"], "2027-01-06")


class StandingFacilitiesTest(unittest.TestCase):
    def test_historical_step_and_reserve_remuneration(self):
        cfg = {**CFG, "charts": {"history_len": {"daily": 10}}}
        days = ["2025-12-05", "2025-12-08", "2025-12-18"]
        rows = list(zip(days, [4.0, 4.0, 3.75]))
        rates = build_rates(cfg, {"IUDBEDR": rows, "IUDSOIA": list(zip(days, [3.97, 3.98, 3.73]))})
        series = rates["series"]
        self.assertEqual(series["deposit_rate"]["history"]["values"], [4, 4, 3.75])
        self.assertEqual(series["osf_ceiling"]["history"]["values"], [4.25, 4.15, 3.90])
        self.assertEqual(series["osf_floor"]["history"]["values"], [3.75, 3.85, 3.60])
        self.assertEqual(rates["derived"]["overnight_minus_osf_bps"]["history"]["values"], [-28, -17, -17])
        for key in ("deposit_rate", "osf_ceiling", "osf_floor"):
            self.assertNotEqual(series[key]["status"], "proxy")
            self.assertTrue(series[key]["origin"].startswith("https://www.bankofengland.co.uk/"))


class WeeklyReportTest(unittest.TestCase):
    def test_published_edition_and_iadb_margin(self):
        old = "2026-11-25"
        report = weekly_report_lag(old, date(2026, 12, 4), CFG)
        self.assertEqual(report["reference_date"], "2026-12-02")
        self.assertEqual(report["published"], "2026-12-03")
        self.assertEqual(report["status"], "WITHIN_MARGIN")
        self.assertEqual(weekly_report_lag(old, date(2026, 12, 7), CFG)["status"], "LAG")
        self.assertEqual(weekly_report_lag("2026-12-02", date(2026, 12, 8), CFG)["status"], "CURRENT")

    def test_christmas_and_new_year_do_not_consume_the_margin(self):
        self.assertEqual(weekly_report_lag("2026-12-16", date(2026, 12, 29), CFG)["iadb_grace_through"], "2026-12-29")
        self.assertEqual(weekly_report_lag("2026-12-23", date(2027, 1, 4), CFG)["iadb_grace_through"], "2027-01-04")

    def test_daily_refreshes_weekly_report_once(self):
        def observations(codes, *_args):
            return {"RPWB56A": [("2026-12-02", 656074)]} if "RPWB56A" in codes else {}

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("ingest.run.IadbProvider.fetch", side_effect=observations) as batch,
            patch("ingest.run._gbp_v04"),
        ):
            args = SimpleNamespace(lane="daily", fixtures=directory, backfill=False)
            blocks = fetch_gbp(CFG, args, {}, directory, str(Path(directory) / "oplog.json"), [])
        self.assertEqual([call.args[0][0] for call in batch.call_args_list], ["IUDBEDR", "RPWB56A"])
        self.assertEqual(blocks["central_bank"]["series"]["reserves"]["date"], "2026-12-02")
        daily, weekly = (call.args[0] for call in batch.call_args_list)
        self.assertTrue({"IUDZLS6", "IUDZLS7", "IUDZLS8", "IUDZLS9", "IUDZLT2"} <= set(daily))
        self.assertTrue({"YWWB9T9", "YWWZOG2"} <= set(weekly))


if __name__ == "__main__":
    unittest.main()
