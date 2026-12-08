"""GBP F4 traceability and the Exchequer Weekly Report grace period."""
import csv
import json
import re
import unittest
from copy import deepcopy
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import narrative, publish_clean
from .blocks_gbp_t597u import fiscal_flow

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
RESIDUAL_KEYS = ("exchequer_residual_weekly", "exchequer_residual_4w")


class Bulletin(unittest.TestCase):
    def test_f4_matches_the_archived_five_session_series_in_both_languages(self):
        blocks, regime, prev, calendar, alerts = narrative.load("gbp", str(ROOT))
        card = blocks["fiscal"]["derived"]["net_issuance"]
        with (ROOT / "history/gbp/net_issuance_private_daily.csv").open(encoding="utf-8", newline="") as archive:
            window = list(csv.reader(archive))[-5:]
        exact_m = sum(Decimal(value) for _, value in window).quantize(Decimal("0.0001"))
        self.assertEqual(card["date"], window[-1][0])
        self.assertEqual(Decimal(str(card["value"])), exact_m)
        expected_bn = (exact_m / 1000).quantize(Decimal("0.1"))

        for lang, label, decimal_mark in (
            ("es", "Emisión neta al sector privado en cinco sesiones", ","),
            ("en", "Net issuance to the private sector, five sessions", "."),
        ):
            with self.subTest(lang=lang):
                bulletin = narrative.build("gbp", blocks, regime, prev, None, calendar, alerts, lang=lang)
                f4 = bulletin["daily_log"]["F4"]
                self.assertTrue(f4.startswith(f"F4. {label}"), f4)
                self.assertIn(f"({card['date']})", f4)
                amount = re.search(r"£([−+]?\d+" + re.escape(decimal_mark) + r"\d) bn", f4)
                self.assertIsNotNone(amount, f4)
                self.assertEqual(Decimal(amount[1].replace("−", "-").replace(decimal_mark, ".")), expected_bn)
                traced = [token for token in bulletin["numbers"] if token["field"] == "fiscal.derived.net_issuance.value"]
                self.assertEqual([token["value"] for token in traced], [card["value"] / 1000])


class ExchequerFreshness(unittest.TestCase):
    @staticmethod
    def block(last):
        # Start both cards stale to exercise the override of generic age-based freshness.
        return {"derived": {key: {"date": last, "value": -210, "status": "stale", "calendar_status": "stale"}
                            for key in RESIDUAL_KEYS}, "signals": {}}

    def check_status(self, last, today, expected, published, grace, cfg=CFG):
        block = self.block(last)
        fiscal_flow(cfg, block, date.fromisoformat(today))
        for key in RESIDUAL_KEYS:
            card = block["derived"][key]
            self.assertEqual((card["status"], card["calendar_status"]), (expected, expected))
            self.assertEqual(card["next_publication"], published)
            self.assertEqual(card["iadb_grace_through"], grace)
        withheld = publish_clean.clean_block("fiscal", block)
        self.assertEqual([item["key"] for item in withheld], list(RESIDUAL_KEYS) if expected == "stale" else [])

    def test_from_publication_through_grace_is_fresh(self):
        for today in ("2026-12-10", "2026-12-11"):
            with self.subTest(today=today):
                self.check_status("2026-12-02", today, "fresh", "2026-12-10", "2026-12-11")

    def test_missed_edition_stays_stale_through_the_next_publication(self):
        for today in ("2026-12-14", "2026-12-17"):
            with self.subTest(today=today):
                self.check_status("2026-12-02", today, "stale", "2026-12-10", "2026-12-11")
        self.check_status("2026-12-09", "2026-12-14", "fresh", "2026-12-17", "2026-12-18")

    def test_christmas_and_boxing_day_move_the_grace_to_tuesday(self):
        self.check_status("2026-12-16", "2026-12-29", "fresh", "2026-12-24", "2026-12-29")
        self.check_status("2026-12-16", "2026-12-30", "stale", "2026-12-24", "2026-12-29")

    def test_release_offset_comes_from_config(self):
        cfg = deepcopy(CFG)
        cfg["t597u"]["weekly_report_clock"]["release_business_days"] = 2
        self.check_status("2026-12-02", "2026-12-14", "fresh", "2026-12-11", "2026-12-14", cfg)

    def test_four_week_residual_with_a_different_reference_is_untouched(self):
        block = self.block("2026-12-02")
        four_week = block["derived"]["exchequer_residual_4w"]
        four_week["date"] = "2026-11-25"
        before = four_week.copy()
        fiscal_flow(CFG, block, date(2026, 12, 10))
        self.assertEqual(four_week, before)


if __name__ == "__main__":
    unittest.main()
