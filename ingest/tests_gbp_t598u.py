"""GBP t598u checks for the approved boundaries, source clocks and settlement cash."""
import csv
import math
import re
import unittest
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import funding_gbp as F
from . import publish_clean as PC
from .blocks_gbp_t597u import price_transmission
from .calendar_gbp import event_schedules, market_yield_clock
from .engine import _rule_hit
from .event_freshness import apply
from .fiscal_gbp import accrued_interest, gilt_cash
from . import tests_gbp_t597u as previous

ROOT = Path(__file__).resolve().parents[1]
CFG = previous.CFG


class FundingBoundaries(unittest.TestCase):
    def test_exact_band_edges(self):
        cuts = F.band_cuts(CFG, CFG["t597u"]["operating_framework"]["osf_offsets"]["current_bps"])
        levels = {
            "floor_leak_low": ("FLOOR LEAK", "FLOOR LEAK", "FLOOR LEAK WATCH"),
            "floor_leak_watch_low": ("FLOOR LEAK WATCH", "NORMAL", "NORMAL"),
            "watch": ("NORMAL", "WATCH", "WATCH"),
            "stress": ("WATCH", "STRESS", "STRESS"),
        }
        for name, expected in levels.items():
            with self.subTest(name=name):
                edge = cuts[name]
                points = (math.nextafter(edge, -math.inf), edge, math.nextafter(edge, math.inf))
                self.assertEqual(tuple(F.band_level(value, cuts) for value in points), expected)
        self.assertEqual(len(CFG["t597u"]["pending"]), 6)
        for rule in CFG["t597u"]["pending"].values():
            self.assertEqual((rule["status"], rule["origin"]),
                             ("aprobado", "Decisión de Sander del 8-dic-2026 (t598u)"))

    def test_live_stress_absolute_floor_and_support(self):
        days = previous.FundingTest.sessions()
        for print_bps, level in ((-.0001, "FRICTION"), (0, "STRESS"), (.0001, "STRESS")):
            with self.subTest(print_bps=print_bps):
                spread = list(zip(days, [-2.0] * 119 + [4.0] * 4 + [print_bps]))
                # Support is dated only to the last day, so the previous state cannot be STRESS.
                result = F.replay(CFG, spread, {days[123]}, use_approved_floor=True)
                self.assertEqual(result[-1]["level"], level)
                self.assertEqual(F.replay(CFG, spread, use_approved_floor=True)[-1]["level"], "FRICTION")
        exact = list(zip(days[:120], [-2.0] * 115 + [0.0] * 5))
        self.assertEqual(F.replay(CFG, exact, {days[119]}, use_approved_floor=True)[-1]["level"], "STRESS")

    def test_approved_era_control_counts(self):
        with (ROOT / "validation" / "gbp_funding_stress.csv").open() as source:
            spreads = [(r["date"], float(r["daily_bps"])) for r in csv.DictReader(source)]
        self.assertEqual(len(spreads), 251)
        cuts = F.band_cuts(CFG, 15)
        freeze = CFG["t597u"]["pending"]["stress_abs_floor_bps"]["value"]
        counts = Counter(row["level"] for row in F.replay(CFG, spreads, use_approved_floor=True))
        bands = Counter(F.band_level(value / 15, cuts) for _, value in spreads)
        self.assertEqual(sum(value >= freeze for _, value in spreads), 0)
        for label in ("STRESS", "FRICTION"):
            self.assertEqual(counts[label], 0)
        for label in ("WATCH", "FLOOR LEAK WATCH", "FLOOR LEAK"):
            self.assertEqual(bands[label], 0)


class PublicationClocks(unittest.TestCase):
    @staticmethod
    def prices(now, *, falling=False):
        days = ["2026-12-03", "2026-12-04"]
        def card(label, readings):
            return dict(label=label, label_en=label, status="fresh", date=days[-1], value=readings[-1],
                        history={"dates": days, "values": readings})
        gilt = card("5-year gilt", [4.6, 4.5] if falling else [4.5, 4.6])
        gilt.update(market_yield_clock(CFG, gilt["date"], now, iadb=True))
        spread = card("SONIA − Bank Rate", [-1.4, -1.5])
        rates = {"series": {"bond_5y": gilt}, "derived": {"overnight_minus_policy_bps": spread}}
        bank = {"as_of": days[-1], "series": {}, "derived": {}, "signals": {}}
        values = {"ois_2y": [3.8, 3.9], "ois_5y": [4.0, 4.2]}
        curves = {key: list(zip(days, reversed(levels) if falling else levels)) for key, levels in values.items()}
        price_transmission(CFG, bank, rates, curves, now)
        return rates, bank

    def test_daily_cron_allows_normal_publication_lag(self):
        workflow = (ROOT / ".github" / "workflows" / "refresh-gbp.yml").read_text()
        cron = re.search(r'cron: "(\d+) (\d+) \* \* 1-5"', workflow)
        minute, hour = map(int, cron.groups())
        normal = datetime(2026, 12, 8, hour, minute, tzinfo=timezone.utc)
        rates, bank = self.prices(normal)
        self.assertEqual(rates["series"]["bond_5y"]["status"], "fresh")
        self.assertEqual(bank["derived"]["price_transmission"]["date"], "2026-12-04")
        self.assertEqual(bank["derived"]["price_transmission"]["status"], "fresh")
        alert = next(rule for rule in CFG["alerts"]["rules"] if rule["id"] == "transmission_break")
        self.assertTrue(_rule_hit(alert, {"banking": bank}, {}))
        _, falling = self.prices(normal, falling=True)
        self.assertEqual(falling["derived"]["price_transmission"]["value"], 1)
        self.assertFalse(_rule_hit(alert, {"banking": falling}, {}))
        self.assertEqual(PC.clean_block("rates", rates) + PC.clean_block("banking", bank), [])

        late = normal + timedelta(days=1)
        rates, bank = self.prices(late)
        self.assertEqual(rates["series"]["bond_5y"]["next_publication_at"], "2026-12-08T10:00:00+00:00")
        self.assertEqual(rates["series"]["bond_5y"]["grace_through_at"], "2026-12-09T10:00:00+00:00")
        held = PC.clean_block("rates", rates) + PC.clean_block("banking", bank)
        self.assertTrue({"bond_5y", "price_transmission"} <= {row["key"] for row in held})

    def test_apf_observation_must_match_actual_maturity_date(self):
        upcoming = "2027-07-22"
        schedules = event_schedules(CFG, {"apf_maturity_dates": [upcoming], "apf_profile_verified": True}, upcoming)
        card = {"date": "2027-07-21", "value": 120, "status": "fresh"}
        blocks = {"fiscal": {"derived": {"gilt_redeemed_apf": card}}}
        apply(CFG, blocks, schedules, date(2027, 7, 23))
        # cambio autorizado t611u (orden t618u): serie de evento con el próximo vencimiento oficial (22-jul-2027)
        self.assertEqual((card["status"], card["event_series"], card["next_event_date"]), ("reference", True, upcoming))
        apply(CFG, blocks, schedules, date(2027, 7, 26))
        self.assertEqual((card["status"], card["next_publication"]), ("stale", upcoming))
        card.update(date=upcoming)
        apply(CFG, blocks, schedules, date(2027, 7, 26))
        self.assertEqual(card["status"], "reference")  # cambio autorizado t611u


class TreasuryFinancing(unittest.TestCase):
    def test_actual_actual_coupon_ex_dividend(self):
        gilt = {"name": "4% Treasury Gilt", "dividend_dates": "22 Mar/Sep"}
        self.assertAlmostEqual(accrued_interest(gilt, "2026-04-22", [], 7), 2 * 31 / 184)
        self.assertGreater(accrued_interest(gilt, "2026-09-10", [], 7), 0)
        # referencia: GBP_22, columnas 26-May-99, 17-May-99 y 11-May-98 (Ex-Dividend = No en la fecha marcada)
        self.assertAlmostEqual(accrued_interest(gilt, "2026-09-11", [], 7), 2 * 173 / 184)
        self.assertLess(accrued_interest(gilt, "2026-09-14", [], 7), 0)
        self.assertEqual(accrued_interest(gilt, "2026-09-22", [], 7), 0)
        self.assertIsNone(accrued_interest({"name": gilt["name"]}, "2026-09-22", [], 7))

    def test_indexed_cash_requires_same_day_ratio(self):
        isin = "GB00BT7HZZ68"
        rows = {"d1a": [{"isin": isin, "name": "1 1/8% Index-linked Treasury Gilt 2035", "dividend_dates": "22 Mar/Sep"}],
                "d21e": [{"isin": isin, "settlement": "2026-10-07", "type": "Outright",
                          "nominal_m": "100", "clean_price": "93.96"}]}
        issued, _, missing = gilt_cash(CFG, rows, {"2026-10-06": {isin: 100}}, "2026-10-07")
        self.assertAlmostEqual(issued["2026-10-07"], -(93.96 + .5625 * 15 / 181) * 1.07343)
        self.assertFalse(missing)
        rows["d21e"][0]["settlement"] = "2026-10-08"
        issued, _, missing = gilt_cash(CFG, rows, {"2026-10-06": {isin: 100}}, "2026-10-08")
        self.assertFalse(issued)
        self.assertIn("index ratio unavailable", missing["2026-10-08"][0])

    def test_indexed_redemption_at_official_ratio(self):
        isin = "GB00BT7HZZ68"
        terms = {"isin": isin, "type": "Index-linked 3 months", "redemption_date": "2026-10-07"}
        snapshots = {"2026-10-06": {isin: 100}, "2026-10-07": {}}
        rows = {"d1a": [terms], "d21e": []}
        _, redemptions, missing = gilt_cash(CFG, rows, snapshots, "2026-10-07")
        self.assertAlmostEqual(redemptions["2026-10-07"], 107.343)
        self.assertFalse(missing)


if __name__ == "__main__":
    unittest.main()
