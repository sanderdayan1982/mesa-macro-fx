"""t670u (orden de Sander 13-dic-2026): a pre-result MoF calendar row («30-year», no results) must not be read as a settlement gap
once the same auction carries its numbered row with results («30-year(92)»). Fixed fixture: the cached calendar rows of
2026-12-03..11 as stored in history/jpy/_auction_calendar.json on 13-dic-2026 (t634u: logic tests read a fixture, never live data)."""
import json
import unittest
from pathlib import Path

from . import ops_jpy as J

FX = Path(__file__).resolve().parent / "fixtures" / "t670u" / "auction_calendar_2026-12-03_11.json"


class Calendar(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(FX.read_text(encoding="utf-8"))
        # the XLS workbook ends before the window: one JGB record (10-year 385 settled 2026-12-04) sets the cutoff
        self.jgb = [dict(r) for row in self.rows if row["issue"] == "10-year(385)" for r in row["settlements"]]

    def test_fixture_has_the_two_superseded_rows(self):
        bare = [r["issue"] for r in self.rows if not r.get("settlements") and not r.get("result_href")]
        # 30-year and 5-year: superseded by their numbered rows; T-Bill 1425 (auction 2026-12-11): results not yet cached, a real gap
        self.assertEqual(sorted(bare), ["30-year", "5-year", "Treasury Discount Bills (3-month)(1425)"])

    def test_issue_base(self):
        self.assertEqual(J.issue_base("30-year(92)"), "30-year")
        self.assertEqual(J.issue_base("Treasury Discount Bills (3-month)(1425)"), "treasury discount bills (3-month)")
        self.assertEqual(J.issue_base("Treasury Discount Bills (3-month)"), "treasury discount bills (3-month)")

    def test_dedupe_drops_only_superseded_rows(self):
        kept = J.dedupe_calendar(self.rows)
        self.assertEqual(len(kept), len(self.rows) - 2)
        self.assertEqual(sorted(r["issue"] for r in self.rows if r not in kept), ["30-year", "5-year"])

    def test_dedupe_keeps_a_pending_auction(self):
        pending = {"date": "2026-12-15", "issue": "20-year", "settlement_date": "2026-12-16", "settlements": [], "result_href": None}
        self.assertIn(pending, J.dedupe_calendar(self.rows + [pending]))

    def test_no_gap_from_superseded_rows(self):
        _, _, covered, _, gaps = J.merge_mof_results(self.jgb, [], self.rows, "2026-12-13")
        # before t670u: ["2026-12-09", "2026-12-11", "2026-12-14"] and coverage stuck at 2026-12-08
        self.assertEqual(gaps, ["2026-12-14"])
        self.assertEqual(covered, "2026-12-11")

    def test_real_gap_still_reported(self):
        pending = {"date": "2026-12-12", "issue": "20-year", "settlement_date": "2026-12-12", "settlements": [], "result_href": None}
        _, _, covered, _, gaps = J.merge_mof_results(self.jgb, [], self.rows + [pending], "2026-12-13")
        self.assertEqual(gaps, ["2026-12-12", "2026-12-14"])
        self.assertEqual(covered, "2026-12-11")


if __name__ == "__main__":
    unittest.main()
