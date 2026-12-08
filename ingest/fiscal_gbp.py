"""Sterling Treasury financing, by cash settlement and fixed Thu–Wed weeks."""
from collections import defaultdict
from datetime import date, timedelta

from . import series as S
from .blocks import entry
from .calendar_gbp import uk_holidays, weekly_report_lag
from .ops_gbp import _d21e_kind, _iso, _num


def bill_cash(rows, today):
    """D2.2D returns the tender price per £100 face. Redemption is at face."""
    issues, maturities, missing = defaultdict(float), defaultdict(float), set()
    for row in rows:
        size = _num(row.get("size_m"))
        day = _iso(row.get("issue_date"))
        maturity = _iso(row.get("maturity_date"))
        price = _num(row.get("average_price_gbp"))
        if day and day <= today:
            if size is None or price is None:
                missing.add(day)
            else:
                issues[day] -= size * price / 100
        if maturity and maturity <= today:
            if size is None:
                missing.add(maturity)
            else:
                maturities[maturity] += size
    return issues, maturities, missing


def build_weekly(cfg, rows, archive, gilt_redemptions, today):
    """Complete only if the DMO settlement feeds cover every session and all legs are cash."""
    if not archive or not rows.get("d22d") or not rows.get("d21e"):
        return []
    last = min(today, max(archive))
    first = min(archive)
    bill_issues, bill_maturities, missing_bill_cash = bill_cash(rows["d22d"], last)
    latest_bill_settlement = max((_iso(r.get("issue_date")) or "" for r in rows["d22d"]), default="")
    latest_gilt_settlement = max((_iso(r.get("settlement")) or "" for r in rows["d21e"]), default="")
    settled_through = min(last, latest_bill_settlement, latest_gilt_settlement)
    missing_gilt_cash = {
        row["settlement"] for row in rows["d21e"]
        if _d21e_kind(row) in {"issue", "buyback"} and row.get("settlement")
    }
    # The existing D1A archival reconstruction is in nominal amounts.
    # A positive private redemption cannot be treated as a verified cash leg.
    missing_gilt_cash.update(d for d, value in gilt_redemptions if value)
    source_dates = {r.get("settlement") for r in rows["d21e"]}
    snapshot_dates = sorted(archive)
    for previous, day in zip(snapshot_dates, snapshot_dates[1:]):
        if day not in source_dates and sum(archive[day].values()) != sum(archive[previous].values()):
            missing_gilt_cash.add(day)
    day = date.fromisoformat(first)
    day -= timedelta(days=(day.weekday() - 3) % 7)
    closed = uk_holidays(cfg)
    result = []
    while day.isoformat() <= today:
        close = day + timedelta(days=6)
        sessions = [(day + timedelta(days=i)).isoformat() for i in range(7)
                    if (day + timedelta(days=i)).weekday() < 5 and (day + timedelta(days=i)).isoformat() not in closed]
        observed = [d for d in sessions if d in archive and d <= last]
        unpriced = sorted(set(sessions) & (missing_gilt_cash | missing_bill_cash))
        covered = bool(sessions) and observed == sessions and close.isoformat() <= settled_through
        bill_issue = round(sum(bill_issues[d] for d in observed), 6)
        bill_maturity = round(sum(bill_maturities[d] for d in observed), 6)
        result.append({"week_start": day.isoformat(), "date": close.isoformat(), "sessions": len(observed),
                       "expected_sessions": len(sessions), "partial_week": not covered or bool(unpriced),
                       "missing_cash_dates": unpriced, "bill_issuance_cash": bill_issue, "bill_redemptions": bill_maturity,
                       "net_financing_cash": round(bill_issue + bill_maturity, 6) if covered and not unpriced else None})
        day += timedelta(days=7)
    return result


def attach(cfg, fiscal, rows, archive, iss, weekly, policy, today):
    unit = cfg["units"]["balance_sheet"]
    source = "DMO:D2.1E,D2.2D,D1A"
    derived = fiscal["derived"]
    windows = build_weekly(cfg, rows, archive, iss.get("gilt_redeemed_private", []), today)
    complete = [(r["date"], r["net_financing_cash"]) for r in windows if r["net_financing_cash"] is not None]
    card = entry("net_treasury_financing_weekly", complete, "Net Treasury financing", "weekly", unit, cfg, source)
    past = [row for row in windows if row["date"] <= today]
    if past:
        latest = past[-1]
        card.update(partial_week=latest["partial_week"], sessions=latest["sessions"], coverage=latest)
        if latest["partial_week"]:
            card.update(status="stale", calendar_status="stale",
                        withheld_cause="DMO settlement cash or end-of-day coverage incomplete")
    else:
        card.update(withheld_cause="DMO settlement coverage unavailable")
    derived["net_treasury_financing_weekly"] = card
    cash_issues, cash_maturities, missing_cash = bill_cash(rows.get("d22d", []), today)
    for key, title, amounts in (("tbill_issued", "Treasury bills issued (settlement cash)", cash_issues),
                                 ("tbill_matured", "Treasury bills redeemed (settlement cash)", cash_maturities)):
        values = [(d, round(v, 6)) for d, v in sorted(amounts.items()) if d not in missing_cash]
        derived[key] = entry(key, values, title, "event", unit, cfg, "DMO:D2.2D")
    for key in ("dmo_tbill_tender",):
        fiscal["series"].pop(key, None)
    fiscal["_financing_validation"] = past

    stocks = []
    for day, holdings in sorted(archive.items()):
        if not rows.get("d22d"):
            break
        outstanding = sum(size for row in rows["d22d"]
                          if (size := _num(row.get("size_m"))) is not None
                          and (issue := _iso(row.get("issue_date"))) and (maturity := _iso(row.get("maturity_date")))
                          and issue <= day < maturity)
        stocks.append((day, round(sum(holdings.values()) + outstanding, 4)))
    derived["gross_marketable_debt"] = entry("gross_marketable_debt", stocks, "Gross marketable debt", "daily",
                                             unit, cfg, "DMO:D1A TOTAL_AMOUNT_IN_ISSUE + live D2.2D bills")
    interest = S.merge_series(weekly, policy, lambda reserves, rate: round(reserves * rate / 52 / 100, 6))
    card = entry("interest_on_reserves", interest, "Interest on reserves (estimate, own calculation)", "weekly",
                 unit, cfg, "derived:RPWB56A*IUDBEDR/52/100")
    card["display_only"] = True
    if card.get("date"):
        lag = weekly_report_lag(card["date"], date.fromisoformat(today), cfg)
        if lag["status"] == "LAG":
            card.update(status="stale", calendar_status="stale")
    derived["interest_on_reserves"] = card
    for key in ("exchequer_residual_weekly", "exchequer_residual_4w"):
        if key in derived:
            derived[key].update(label="Exchequer flow estimate (residual)" + (" · four weeks" if key.endswith("4w") else ""),
                                display_only=True)
    if "coupons_private_paid" in derived:
        derived["coupons_private_paid"].update(label="Gilt coupons to private holders (scheduled, estimate)", display_only=True)
    if "gilt_redeemed_apf" in derived:
        derived["gilt_redeemed_apf"].update(display_only=True)
    observed = [derived[k].get("date") for k in ("gross_marketable_debt", "exchequer_residual_weekly") if k in derived]
    fiscal["as_of"] = max((day for day in observed if day), default=fiscal["as_of"])
