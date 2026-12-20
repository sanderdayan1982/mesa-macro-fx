"""GBP t605u: the fiscal vote breakdown. residual = piece 2 (net Treasury financing) + piece 1 (fiscal flow ex financing); no new vote."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from .blocks_gbp_t597u import _exact_decimals, _sign_text, fiscal_breakdown

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
FISCAL = json.loads((ROOT / "data/gbp/fiscal.json").read_text(encoding="utf-8"))


def history(card):
    return dict(zip(card["history"]["dates"], card["history"]["values"]))


class Breakdown(unittest.TestCase):
    def test_identity_zero_tolerance_over_the_whole_common_history(self):
        derived = FISCAL["derived"]
        residual, financing, ex = (history(derived[k]) for k in ("exchequer_residual_weekly", "net_treasury_financing_weekly", "fiscal_flow_ex_financing_weekly"))
        common = sorted(set(residual) & set(financing))
        self.assertGreaterEqual(len(common), 12)
        self.assertEqual(sorted(ex), common)
        for day in common:
            self.assertEqual(Decimal(str(financing[day])) + Decimal(str(ex[day])), Decimal(str(residual[day])), day)

    def test_sign_and_2_december_values(self):
        derived = FISCAL["derived"]
        ex = history(derived["fiscal_flow_ex_financing_weekly"])
        self.assertEqual(ex["2026-12-02"], 4441.971841)  # −210 − (−4,651.971841): injection is +, drain is −
        self.assertEqual(history(derived["exchequer_residual_weekly"])["2026-12-02"], -210.0)
        self.assertLess(history(derived["net_treasury_financing_weekly"])["2026-12-02"], 0)
        br = FISCAL["vote_breakdown"]
        latest = br["weeks"][-1]
        self.assertIn("2026-12-02", [w["date"] for w in br["weeks"]])
        self.assertEqual(latest["residual"], history(derived["exchequer_residual_weekly"])[latest["date"]])
        self.assertAlmostEqual(latest["net_financing"] + latest["fiscal_flow_ex_financing"], latest["residual"], places=6)
        self.assertIn("residuo del Exchequer", br["text_es"])
        self.assertIn("financiación neta del Tesoro", br["text_es"])
        self.assertIn("flujo fiscal sin financiación", br["text_es"])
        self.assertEqual(br["date"], latest["date"])

    def test_neither_piece_is_a_vote_input_and_no_method_tag(self):
        inputs = CFG["publish_rule"]["vote_inputs"]["fiscal"]
        self.assertEqual(inputs, ["exchequer_residual_weekly"])
        for key in ("fiscal_flow_ex_financing_weekly", "net_treasury_financing_weekly"):
            self.assertNotIn(key, inputs)
            self.assertTrue(FISCAL["derived"][key]["display_only"])
        self.assertEqual(FISCAL["signals"]["method_tag"], "gbp_t599u_exchequer_weekly")
        self.assertNotIn("method_tag", FISCAL["derived"]["fiscal_flow_ex_financing_weekly"])

    def build(self, residual, financing, sales=None, last="2026-12-02"):
        dates = ["2026-11-18", "2026-11-25", last]
        card = lambda values: {"date": last, "value": values[-1], "history": {"dates": dates, "values": values}}
        fiscal = {"derived": {"exchequer_residual_weekly": card(residual), "net_treasury_financing_weekly": card(financing)}}
        bank = {"series": {"apf_sales_weekly": card(sales if sales is not None else [0.0, 0.0, 0.0])}}
        fiscal_breakdown(CFG, fiscal, bank, __import__("datetime").date(2026, 12, 3))
        return fiscal

    def test_text_adds_up_exactly_at_the_published_decimals(self):
        fiscal = self.build([1.0, 2.0, 100.0], [10.4, 20.4, 30.4])  # pieces 30.4 and 69.6 round to 30 + 70 = 100
        self.assertEqual(fiscal["vote_breakdown"]["decimals"], 0)
        fiscal = self.build([1.0, 2.0, 100.0], [10.0, 20.0, 30.5])  # 30.5 → 31 and 69.5 → 70: 101 ≠ 100, so one decimal
        self.assertEqual(fiscal["vote_breakdown"]["decimals"], 1)
        self.assertIn("+30.5", fiscal["vote_breakdown"]["text_en"])
        self.assertIn("+69.5", fiscal["vote_breakdown"]["text_en"])
        self.assertIn("+30,5", fiscal["vote_breakdown"]["text_es"])
        self.assertEqual(_exact_decimals(-210.0, -4651.971841, 4441.971841), 0)
        self.assertEqual(_sign_text(-4651.971841, 0, "es"), "−4.652")
        self.assertEqual(_sign_text(4441.971841, 0, "en"), "+4,442")

    def test_piece_3_only_when_it_moves(self):
        quiet = self.build([1.0, 2.0, 3.0], [1.0, 1.0, 1.0])["vote_breakdown"]
        self.assertIn("0 (ventas APF en pausa)", quiet["piece3_es"])
        self.assertIn("0 (APF sales paused)", quiet["piece3_en"])
        moving = self.build([1.0, 2.0, 3.0], [1.0, 1.0, 1.0], sales=[0.0, 0.0, 724.902])["vote_breakdown"]
        self.assertEqual(moving["piece3"], -724.902)
        self.assertIn("−724,902 M£", moving["piece3_es"])
        self.assertIn("−724.902 £mn", moving["piece3_en"])
        self.assertEqual(moving["text_es"], quiet["text_es"])  # the vote line does not change

    def test_missing_financing_week_is_not_imputed(self):
        fiscal = {"derived": {"exchequer_residual_weekly": {"date": "2026-12-09", "history": {"dates": ["2026-12-02", "2026-12-09"], "values": [-210.0, 5.0]}},
                              "net_treasury_financing_weekly": {"date": "2026-12-02", "history": {"dates": ["2026-12-02"], "values": [-4651.971841]}}}}
        fiscal_breakdown(CFG, fiscal, {}, __import__("datetime").date(2026, 12, 10))
        self.assertIn("no se imputa", fiscal["vote_breakdown"]["text_es"])
        self.assertEqual([w["date"] for w in fiscal["vote_breakdown"]["weeks"]], ["2026-12-02"])
        self.assertNotIn("piece1", fiscal["vote_breakdown"])


if __name__ == "__main__":
    unittest.main()
