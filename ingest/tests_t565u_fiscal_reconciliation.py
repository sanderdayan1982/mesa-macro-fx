"""Reconcile both production residuals on NZ settlement sessions 26-Nov to 3-Dec."""
import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

from . import blocks_nzd as B, blocks_nzd_t557u as T, ops_nzd_t557u as O

ROOT = Path(O.ROOT)
HIST = ROOT / "history" / "nzd"
RAW = ROOT / "logs" / "nzd" / "raw"
CFG = json.loads((ROOT / "config/nzd.json").read_text())
START, END = "2026-11-26", "2026-12-03"


def main():
    side = json.loads((HIST / "_side.json").read_text())
    decisions = CFG["t557u"]["decisions_t559u"]
    opts = {k: decisions[k]["value"] for k in ("bond_maturities_subtract_lsap", "bonds_issued_include_non_market")}
    live = O.live(str(RAW), str(HIST), side["tender_rows"], opts, CFG)
    raw = O.Raw(str(RAW))
    days = [d for d in raw.bdays() if d <= END]
    window = [d for d in days if START <= d]
    assert window == ["2026-11-26", "2026-11-27", "2026-11-30", "2026-12-01", "2026-12-02", END]
    previous = days[days.index(START) - 1]
    data = {key: sorted((d, v) for d, v in O.hist_csv(key).items() if d <= END) for key in (
        "D12:settlement_cash", "D12:fx_swaps", "D12:overnight_reverse_repo", "D3:rr_omo_outstanding")}
    bank = B.build_central_bank(CFG, data)
    daily = bank["derived"]["residual_flow_daily"]
    bank_residual = sum(dict(zip(bank["history"]["dates"], bank["history"]["rows"]["residual_flow_daily"]))[d] for d in window)
    fiscal_daily = dict(live["residual_daily"])
    fiscal_residual = sum(fiscal_daily[d] for d in window)

    def flow(key, dates=window):
        values = dict(live[key])
        return sum(values.get(d, 0) for d in dates)

    def delta(points):
        values = dict(points)
        return values[END] - values[previous]

    # Use each debt leg separately and the same boundary observations for both stock changes.
    grid = set(raw.bdays())
    bill_maturities = sum(v for d, v in live["tbills_maturing"]
                          if d <= END and O._pay_day(raw, d, grid) in window)
    bond_maturities = sum(row["amount"] for row in live["bond_maturities"] if row["pay"] in window)
    parts = [
        ("Emisión de bonos (reversión del drenaje)", flow("bonds_issued_daily")),
        ("Emisión de letras (reversión del drenaje)", flow("tbills_issued_daily")),
        ("Vencimientos de bonos de mercado", -bond_maturities),
        ("Vencimientos de letras", -bill_maturities),
        ("Recompras del RBNZ liquidadas", -flow("repurchases_daily")),
        ("Ventas LGFA del RBNZ (reversión del drenaje)", -flow("lgfa_sales_daily")),
        ("Δ swaps FX", delta(data["D12:fx_swaps"])),
        ("Δ ORRF", delta(data["D12:overnight_reverse_repo"])),
        ("Δ OMO vivas − Δ libro OMO", delta(data["D3:rr_omo_outstanding"]) - delta(live["omo_book"])),
    ]
    difference = fiscal_residual - bank_residual
    unexplained = difference - sum(val for _, val in parts)
    print("Conciliación t565u · 26-nov a 3-dic-2026 · 6 sesiones NZ")
    print(f"{'Partida':54} {'NZ$ m':>12}")
    for label, value in [("Residual fiscal", fiscal_residual), ("Residual BC", bank_residual),
                         ("Diferencia fiscal − BC", difference), *parts,
                         ("Total explicado", sum(val for _, val in parts)), ("Residuo no explicado", unexplained)]:
        print(f"{label:54} {value:12.3f}")
    print("Tolerancia: ≤ 1 m por redondeo de las series publicadas.")
    assert abs(unexplained) <= CFG["t565u"]["reconciliation"]["tolerance_m"]
    assert daily["date"] == END

    partial_days = [d for d in window if d >= "2026-11-30"]
    assert flow("repurchases_daily", partial_days) == 355
    for d, amount in (("2026-11-30", 255), ("2026-12-02", 100)):
        p = days[days.index(d) - 1]
        cash, book = dict(data["D12:settlement_cash"]), dict(live["omo_book"])
        uncorrected = cash[d] - cash[p] - (book[d] - book[p]) - flow("debt_daily", [d]) - flow("lgfa_sales_daily", [d])
        assert abs(uncorrected - fiscal_daily[d] - amount) <= 0.001

    live["last_day"] = END
    weeks = O.fiscal_weeks({d: v for d, v in fiscal_daily.items() if d <= END}, days, CFG)
    live["residual_weeks"] = weeks
    live["residual_weekly"] = [(w["date"], w["value"]) for w in weeks]
    live["residual_voting_weeks"] = [(w["date"], w["value"]) for w in weeks if w["votes"]]
    fi = {"series": {}, "derived": {}, "signals": {}}
    with patch.object(T, "_today", return_value=date(2026, 12, 7)):
        T.fiscal(CFG, fi, {}, live, CFG["units"]["balance_sheet"], side["upcoming"], str(HIST))
    week = fi["derived"]["govt_cash_influence_residual"]
    assert (week["date"], week["partial_week"], week["sessions"], week["sessions_expected"], week["votes"]) == (END, True, 4, 5, False)
    assert abs(week["value"] - 1901.541) < 0.001
    roll = fi["derived"]["govt_cash_influence_residual_4w"]
    voting = live["residual_voting_weeks"]
    assert roll["date"] == voting[-1][0] == "2026-11-27"
    assert abs(roll["value"] - sum(v for _, v in voting[-4:])) < 0.001
    assert roll["a_threshold_m"] == T.fiscal_threshold(CFG, voting)
    assert fi["signals"]["alerts"][0]["value"] == roll["value"]


if __name__ == "__main__":
    main()
