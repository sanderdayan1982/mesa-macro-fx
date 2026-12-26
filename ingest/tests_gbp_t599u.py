"""GBP fiscal vote and D1A weekly materiality."""
import json
import unittest
from datetime import date, timedelta
from pathlib import Path

from .blocks_gbp_t597u import fiscal_bands, fiscal_flow
from .calendar_gbp import weekly_report_freshness
from .engine import classify_regime
from .fiscal_gbp import build_weekly
from .ops_gbp import exchequer_residual_weekly

CFG = json.loads((Path(__file__).resolve().parents[1] / "config/gbp.json").read_text())


class FiscalVote(unittest.TestCase):
    def setUp(self):
        self.weeks = [(date(2025, 12, 10) + timedelta(weeks=i)).isoformat() for i in range(23)]
        self.prior = list(zip(self.weeks, range(-10, 10)))

    def block(self, rows):
        days, values = zip(*rows)
        card = {"date": days[-1], "value": values[-1], "status": "fresh", "history": {"dates": days, "values": values}}
        return {"as_of": "2026-12-07", "signals": {}, "derived": {"exchequer_residual_weekly": card}}

    def test_bands_only_use_prior_complete_weeks_in_the_era(self):
        rows = self.prior + [(self.weeks[20], -500), (self.weeks[21], 5000)]
        bands = list(fiscal_bands(CFG, [("2025-12-03", 10000)] + rows))
        self.assertIsNone(bands[19]["p20"])
        self.assertIsNone(bands[19]["score"])
        self.assertEqual((bands[20]["p20"], bands[20]["p80"], bands[20]["prior_weeks"]), (-7, 5, 20))
        self.assertEqual(bands[:-1], list(fiscal_bands(CFG, rows[:-1])))

    def test_sign_and_neutral_band(self):
        for flow, expected in [(-10, -1), (-7, -1), (-5, 0), (4, 0), (5, 1), (10, 1)]:
            with self.subTest(flow=flow):
                rows = self.prior + [(self.weeks[20], flow)]
                self.assertEqual(list(fiscal_bands(CFG, rows))[-1]["score"], expected)

    def test_identity_adjusts_for_notes_and_rejects_missing_legs_or_boundaries(self):
        wed = self.weeks[19:22]
        levels = {key: list(zip(wed, [100, 100, 100]))
                  for key in ("reserves", "str", "ltr", "apf", "tfsme", "wm", "notes")}
        levels["reserves"] = list(zip(wed, [100, 95, 95]))
        levels["notes"] = list(zip(wed, [100, 102, 102]))
        levels["tfsme"].pop()
        levels["wm"].append(("2026-05-07", 100))
        result = exchequer_residual_weekly(levels, fixed_weeks=True)
        self.assertEqual(result["exchequer_residual_weekly"], [(wed[1], -3)])
        levels["tfsme"] = [(wed[0], 100), (wed[2], 100)]
        self.assertEqual(exchequer_residual_weekly(levels, fixed_weeks=True)["exchequer_residual_weekly"], [])

    def test_incomplete_week_leaves_vote(self):
        # orden expresa de Sander, 26-dic-2026: «Sí, publica» (lote 1 y corregir las cuatro pruebas antiguas).
        # Until lote 1 the week stopped voting on the publication day itself; now it votes until the t603u margin ends.
        prior_close = self.weeks[20]
        grace = date.fromisoformat(weekly_report_freshness(date.fromisoformat(prior_close), date.fromisoformat(prior_close), CFG)["iadb_grace_through"])
        block = self.block(self.prior + [(prior_close, -10)])
        fiscal_flow(CFG, block, grace)
        self.assertEqual(block["signals"]["score"], -1)
        block = self.block(self.prior + [(prior_close, -10)])
        fiscal_flow(CFG, block, grace + timedelta(days=1))
        self.assertIsNone(block["signals"]["score"])
        self.assertEqual(block["signals"]["label_en"], "NO NEW DATA")
        self.assertTrue(block["derived"]["exchequer_residual_weekly"]["partial_week"])

    def test_new_method_restarts_engine_clock_on_the_weekly_print_date(self):
        close = self.weeks[20]
        block = self.block(self.prior + [(close, -10)])
        fiscal_flow(CFG, block, date.fromisoformat(close) + timedelta(days=1))
        previous = {"regimes": {"fiscal": {"state": {
            "method_tag": "gbp_t598u_financing_context",
            "confirmed": "NEUTRAL", "recent": [(self.weeks[19], 1)], "candidate_since": self.weeks[19],
        }}}}
        result = classify_regime(CFG, {"fiscal": block}, previous)["regimes"]["fiscal"]
        self.assertEqual(block["method_tag"], "gbp_t599u_exchequer_weekly")
        self.assertEqual(result["state"]["method_tag"], block["method_tag"])
        self.assertEqual(result["state"]["recent"], [(close, -1)])
        self.assertEqual(result["as_of"], close)
        self.assertEqual(result["regime"], "DRAIN")


class D1AMateriality(unittest.TestCase):
    def test_per_gilt_weekly_cap_and_cash_is_unchanged(self):
        dates = ["2026-10-14", "2026-10-15", "2026-10-16", "2026-10-19", "2026-10-20", "2026-10-21"]
        isin = "GB00BSQNRC93"
        rows = {"d21e": [{"settlement": dates[-1], "isin": "ISSUE", "clean_price": "100", "nominal_m": "50"}],
                "gilt_terms": {"ISSUE": {"name": "1% Treasury Gilt", "dividend_dates": "21 Apr/Oct"}},
                "d22d": [{"issue_date": dates[-1], "size_m": "10", "average_price_gbp": "90"}]}
        for levels, partial, expected_note in (
            ([100, 100, 100, 100, 100, 99.904], False,
             "unexplained −0,096 M£ in D1A amount in issue (GB00BSQNRC93), immaterial"),
            ([100, 100, 100, 100, 100, 99], False,
             "unexplained −1 M£ in D1A amount in issue (GB00BSQNRC93), immaterial"),
            ([100, 100, 100, 100, 99.4, 100], True,
             "unexplained +0,6 M£ in D1A amount in issue (GB00BSQNRC93), material"),
        ):
            with self.subTest(levels=levels):
                archive = {day: {isin: nominal} for day, nominal in zip(dates, levels)}
                week = build_weekly(CFG, rows, archive, [], dates[-1])[-1]
                self.assertEqual(week["partial_week"], partial)
                self.assertEqual(week["net_financing_cash"], None if partial else -59)
                self.assertIn(expected_note, week["cash_issues" if partial else "d1a_notes"][dates[-1]])


if __name__ == "__main__":
    unittest.main()
