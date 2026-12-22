"""GBP t606u: provisional Exchequer residual (no vote) and its measured error."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from .provisional_gbp import KEY, aggregates, attach, measured_history, provisional_card, reconstruct

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
FISCAL = json.loads((ROOT / "data/gbp/fiscal.json").read_text(encoding="utf-8"))
QUALITY = json.loads((ROOT / "data/gbp/quality.json").read_text(encoding="utf-8"))
FLOW = "fiscal_flow_ex_financing_weekly"


def withheld_row(quality, key, block="fiscal"):
    for row in quality.get("withheld") or []:
        if isinstance(row, dict) and row.get("block") == block and row.get("key") == key:
            return row
    return None


def published_or_withheld(derived, key, quality):
    """Live JSON: the card, or None only when quality.withheld declares it with cause and date."""
    card = derived.get(key)
    if card is not None:
        return card
    row = withheld_row(quality, key)
    if not row or not row.get("cause") or not row.get("date"):
        raise AssertionError("%s missing from published fiscal JSON and not declared in quality.withheld with cause and date" % key)
    return None


def provisional_published_or_absent(fiscal, quality):
    """The provisional card, or None only when piece 1 is withheld on a week before the official residual."""
    card = (fiscal.get("derived") or {}).get(KEY)
    if card is not None:
        return card
    row = withheld_row(quality, FLOW)
    residual_date = ((fiscal.get("derived") or {}).get("exchequer_residual_weekly") or {}).get("date")
    if not row or not row.get("cause") or not row.get("date") or not residual_date or not (row["date"] < residual_date):
        raise AssertionError(
            "%s missing from published fiscal JSON without piece 1 withheld on an earlier week than the official residual" % KEY)
    return None


def history(card):
    return dict(zip(card["history"]["dates"], card["history"]["values"]))


def weeks(n, start="2026-11-04"):
    first = date.fromisoformat(start)
    return [(first + timedelta(weeks=i)).isoformat() for i in range(n)]


class Provisional(unittest.TestCase):
    def test_not_a_vote_input_and_no_method_tag(self):
        self.assertEqual(CFG["publish_rule"]["vote_inputs"]["fiscal"], ["exchequer_residual_weekly"])
        self.assertEqual(FISCAL["signals"]["method_tag"], "gbp_t599u_exchequer_weekly")
        card = provisional_published_or_absent(FISCAL, QUALITY)
        if card is None:
            return
        self.assertTrue(card["display_only"])
        self.assertFalse(card["votes"])
        self.assertNotIn("method_tag", card)
        self.assertEqual(card["label_es"], "estimación provisional · no vota")
        self.assertEqual(card["label_en"], "provisional estimate · not voting")

    def test_fixture_card_is_display_only_and_does_not_vote(self):
        card = self.card(3)
        self.assertTrue(card["display_only"])
        self.assertFalse(card["votes"])
        self.assertNotIn("method_tag", card)
        self.assertEqual(card["label_es"], "estimación provisional · no vota")
        self.assertEqual(card["label_en"], "provisional estimate · not voting")

    def window(self, close, covered, expected=5, net=None):
        cash = {"2026-12-0%d" % (3 + i): -100.0 * (i + 1) for i in range(covered)}
        return {"date": close, "expected_sessions": expected, "session_cash": cash,
                "net_financing_cash": net if covered == expected else None}

    def card(self, covered, net=None):
        fiscal = {"_financing_validation": [], "_open_weeks": [self.window("2026-12-09", covered, net=net)]}
        residual = {"date": "2026-12-02"}
        flow = {"date": "2026-12-02", "value": 4441.971841}
        return provisional_card(CFG, fiscal, residual, {}, flow)

    def test_partial_week_sums_only_settled_sessions(self):
        card = self.card(3)
        self.assertEqual(card["piece2"], -600.0)  # −100 − 200 − 300
        self.assertEqual(card["value"], round(-600.0 + 4441.971841, 6))
        self.assertEqual((card["sessions_es"], card["sessions_en"]), ("3 de 5", "3 of 5"))
        self.assertEqual(card["piece1_week"], "2026-12-02")
        self.assertEqual(card["line_es"], "estimación provisional · no vota: +3.842 M£ (3 de 5 sesiones; pieza 1 = semana al 2-dic)")
        self.assertEqual(card["line_en"], "provisional estimate · not voting: +3,842 £mn (3 of 5 sessions; piece 1 = week to 2 Dec)")

    def test_five_sessions_piece_2_is_the_weekly_net_financing(self):
        card = self.card(5, net=-1500.123456)
        self.assertEqual(card["piece2"], -1500.123456)
        self.assertEqual(card["sessions_en"], "5 of 5")

    def test_no_piece_1_no_estimate(self):
        fiscal = {"_financing_validation": [], "_open_weeks": [self.window("2026-12-09", 3)]}
        self.assertIsNone(provisional_card(CFG, fiscal, {"date": "2026-12-02"}, {}, {"date": "2026-11-25", "value": 1.0}))

    def test_error_is_official_minus_estimate_and_sign(self):
        days = weeks(3)
        residual = {days[0]: 10.0, days[1]: -50.0, days[2]: 300.0}
        financing = {days[0]: -100.0, days[1]: -200.0, days[2]: -400.0}
        flow = {days[0]: 110.0, days[1]: 150.0, days[2]: 700.0}
        rows, skipped = reconstruct(residual, financing, flow)
        self.assertEqual(skipped, [days[0]])
        first = rows[0]
        self.assertEqual(first["estimate_m"], -200.0 + 110.0)  # financing of the week + piece 1 of the previous week
        self.assertEqual(first["error_m"], -50.0 - (-90.0))
        self.assertEqual(first["sign_hit"], 1)
        self.assertEqual(rows[1]["error_m"], 300.0 - (-400.0 + 150.0))
        self.assertEqual(rows[1]["sign_hit"], 0)
        agg = aggregates(rows)
        self.assertEqual((agg["weeks_measured"], agg["max_abs_error_m"], agg["sign_hit_pct"]), (2, 550.0, 50.0))
        self.assertEqual(agg["mean_abs_error_m"], (40.0 + 550.0) / 2)

    def test_reconstruction_never_uses_the_weeks_own_piece_1(self):
        days = weeks(3)
        residual = {d: 1.0 for d in days}
        financing = {d: -10.0 for d in days}
        base = {days[0]: 5.0, days[1]: 6.0, days[2]: 7.0}
        before, _ = reconstruct(residual, financing, base)
        changed = dict(base, **{days[1]: 9999.0})  # the piece 1 of week 1 must only move the estimate of week 2
        after, _ = reconstruct(residual, financing, changed)
        self.assertEqual(before[0], after[0])
        self.assertNotEqual(before[1]["estimate_m"], after[1]["estimate_m"])
        self.assertEqual(before[0]["piece1_week"], days[0])
        self.assertEqual(before[1]["piece1_week"], days[1])

    def test_published_history_reconstruction_matches_the_pieces(self):
        derived = FISCAL["derived"]
        flow_card = published_or_withheld(derived, FLOW, QUALITY)
        residual, financing = (history(derived[k]) for k in ("exchequer_residual_weekly", "net_treasury_financing_weekly"))
        table = FISCAL["provisional_error"]
        self.assertEqual(table["unmeasurable_weeks"], ["2026-09-16"])
        self.assertGreaterEqual(table["weeks_measured"], 8)
        if flow_card is None:
            return
        flow = history(flow_card)
        for row in table["weeks"]:
            previous = row["piece1_week"]
            self.assertLess(previous, row["week"])
            self.assertEqual(row["estimate_m"], round(financing[row["week"]] + flow[previous], 6))
            self.assertEqual(row["error_m"], round(residual[row["week"]] - row["estimate_m"], 6))

    def test_recorded_weeks_are_kept(self):
        days = weeks(3, "2026-12-09")  # after the first calculation: measured live, not reconstructed
        rows, _ = reconstruct({d: 1.0 for d in days}, {d: -10.0 for d in days}, {d: 5.0 for d in days})
        spec = CFG["t606u"]["provisional"]
        with tempfile.TemporaryDirectory() as hist:
            first = measured_history(spec, rows, hist)
            altered = [dict(rows[0], estimate_m=123.0, error_m=-122.0)]
            again = measured_history(spec, altered, hist)
        self.assertEqual(first[0]["estimate_m"], again[0]["estimate_m"])
        self.assertEqual(len(again), len(first))
        self.assertEqual({r["origin"] for r in first}, {"medida"})



class T607u(unittest.TestCase):
    def test_sessions_field_holds_the_covered_sessions(self):
        card = provisional_published_or_absent(FISCAL, QUALITY)
        if card is None:
            return
        self.assertEqual(card["sessions"], "%d de %d" % (card["sessions_covered"], card["sessions_expected"]))
        self.assertEqual(card["sessions_en"], "%d of %d" % (card["sessions_covered"], card["sessions_expected"]))

    def test_fixture_sessions_field_holds_the_covered_sessions(self):
        fiscal = {"_financing_validation": [], "_open_weeks": [
            {"date": "2026-12-09", "expected_sessions": 5,
             "session_cash": {"2026-12-03": -100.0, "2026-12-04": -200.0, "2026-12-05": -300.0},
             "net_financing_cash": None}]}
        card = provisional_card(CFG, fiscal, {"date": "2026-12-02"}, {}, {"date": "2026-12-02", "value": 4441.971841})
        self.assertEqual(card["sessions"], "%d de %d" % (card["sessions_covered"], card["sessions_expected"]))
        self.assertEqual(card["sessions_en"], "%d of %d" % (card["sessions_covered"], card["sessions_expected"]))

    def test_provisional_absent_when_piece_1_withheld_on_an_earlier_week(self):
        fiscal = {"derived": {"exchequer_residual_weekly": {"date": "2026-12-16"}}}
        quality = {"withheld": [{"block": "fiscal", "key": FLOW,
                                 "cause": "la fuente no ha publicado según su calendario real (último dato 2026-12-09)",
                                 "date": "2026-12-09"}]}
        self.assertIsNone(provisional_published_or_absent(fiscal, quality))

    def test_provisional_absent_without_piece_1_withheld_fails(self):
        fiscal = {"derived": {"exchequer_residual_weekly": {"date": "2026-12-16"}}}
        with self.assertRaises(AssertionError):
            provisional_published_or_absent(fiscal, {"withheld": []})
        with self.assertRaises(AssertionError):
            provisional_published_or_absent(fiscal, {"withheld": [{"block": "fiscal", "key": FLOW, "date": "2026-12-09"}]})

    def test_provisional_absent_when_piece_1_is_the_same_week_fails(self):
        fiscal = {"derived": {"exchequer_residual_weekly": {"date": "2026-12-16"}}}
        quality = {"withheld": [{"block": "fiscal", "key": FLOW,
                                 "cause": "la fuente no ha publicado según su calendario real (último dato 2026-12-16)",
                                 "date": "2026-12-16"}]}
        with self.assertRaises(AssertionError):
            provisional_published_or_absent(fiscal, quality)

    def test_published_series_present_keeps_the_card(self):
        card = {"display_only": True, "votes": False, "sessions": "3 de 5", "sessions_covered": 3, "sessions_expected": 5}
        got = published_or_withheld({KEY: card}, KEY, {"withheld": []})
        self.assertIs(got, card)

    def test_published_series_absent_only_if_withheld_with_cause_and_date(self):
        quality = {"withheld": [{"block": "fiscal", "key": KEY, "cause": "la fuente no ha publicado según su calendario real (último dato 2026-12-09)", "date": "2026-12-09"}]}
        self.assertIsNone(published_or_withheld({}, KEY, quality))
        quality_flow = {"withheld": [{"block": "fiscal", "key": FLOW, "cause": "la fuente no ha publicado según su calendario real (último dato 2026-12-09)", "date": "2026-12-09"}]}
        self.assertIsNone(published_or_withheld({}, FLOW, quality_flow))

    def test_published_series_absent_without_withheld_declaration_fails(self):
        with self.assertRaises(AssertionError):
            published_or_withheld({}, KEY, {"withheld": []})
        with self.assertRaises(AssertionError):
            published_or_withheld({}, FLOW, {"withheld": [{"block": "fiscal", "key": FLOW, "date": "2026-12-09"}]})
        with self.assertRaises(AssertionError):
            published_or_withheld({}, KEY, {"withheld": [{"block": "fiscal", "key": KEY, "cause": "retenida"}]})

    def test_unmeasurable_week_is_shown_with_its_reason_and_not_filled(self):
        table = FISCAL["provisional_error"]
        rows = {r["week"]: r for r in table["rows"]}
        for week in table["unmeasurable_weeks"]:
            row = rows[week]
            self.assertEqual(row["status"], "no_medible")
            self.assertIsNone(row["estimate_m"])
            self.assertIsNone(row["error_m"])
            self.assertEqual(row["reason_es"], CFG["t606u"]["provisional"]["unmeasurable_reason_es"])
            self.assertEqual(row["reason_en"], CFG["t606u"]["provisional"]["unmeasurable_reason_en"])
        self.assertEqual(len(table["rows"]), table["weeks_measured"] + len(table["unmeasurable_weeks"]))
        self.assertGreaterEqual(table["weeks_measured"], 8)

    def test_error_summary_numbers(self):
        table = FISCAL["provisional_error"]
        measured = [r for r in table["weeks"] if r.get("error_m") is not None]
        agg = aggregates(measured)
        self.assertEqual(table["weeks_measured"], agg["weeks_measured"])
        self.assertEqual(table["sign_hit_pct"], agg["sign_hit_pct"])
        self.assertEqual(table["mean_abs_error_pct_of_official"], agg["mean_abs_error_pct_of_official"])
        self.assertEqual(table["max_abs_error_week"], agg["max_abs_error_week"])
        self.assertEqual(round(table["max_abs_error_m"]), round(agg["max_abs_error_m"]))


if __name__ == "__main__":
    unittest.main()
