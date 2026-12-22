"""Sterling Treasury financing, by cash settlement and fixed Thu–Wed weeks."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from . import series as S
from .blocks import entry
from .calendar_gbp import uk_holidays, weekly_report_lag
from .ops_gbp import _d21e_kind, _iso, _num, coupon_from_name, dividend_dates
from .quality import _next_bd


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


def accrued_interest(terms, settlement, closed, ex_dividend_days, short_first_coupon=None):
    """Accrued interest per £100 under DMO GBP_21 §2 and its Appendix III reference."""
    coupon = coupon_from_name(terms.get("name", ""))
    day = date.fromisoformat(settlement)
    dates = dividend_dates(terms.get("dividend_dates", ""), f"{day.year - 1}-01-01", f"{day.year + 1}-12-31")
    previous = max((d for d in dates if d <= settlement), default=None)
    following = min((d for d in dates if d > settlement), default=None)
    if coupon is None or previous is None or following is None:
        return None
    issued = _iso(terms.get("first_issue_date"))
    if issued == settlement:
        return 0.0
    first_coupon_date = _iso(terms.get("first_coupon_date")) or short_first_coupon
    if issued and previous < issued and not first_coupon_date:
        return None  # The first coupon may be irregular and needs its prospectus.
    start, end = date.fromisoformat(previous), date.fromisoformat(following)
    accrual_start = date.fromisoformat(issued) if issued and previous < issued else start
    period_days = (end - start).days
    if first_coupon_date and following < first_coupon_date:
        # The first quasi-coupon date passes without a payment or an ex-dividend period.
        return (day - accrual_start).days / period_days * coupon / 2
    record_date = end
    for _ in range(ex_dividend_days):
        record_date -= timedelta(days=1)
        while record_date.weekday() >= 5 or record_date.isoformat() in closed:
            record_date -= timedelta(days=1)
    if day > record_date:
        return (day - end).days / period_days * coupon / 2
    fraction = (day - accrual_start).days / period_days
    if first_coupon_date == following and issued and issued < previous:
        # Carry the interest earned before the unpaid quasi-coupon date of a long first coupon.
        prior = date.fromisoformat(max(d for d in dates if d < previous))
        fraction += (start - date.fromisoformat(issued)).days / (start - prior).days
    return fraction * coupon / 2


def _financing_operation(spec, row, clean_price, nominal, ratio, accrued, cash):
    day, isin = row["settlement"], row["isin"]
    control = spec["dmo_controls"].get(day, {}).get(isin, {})
    kind = control.get("kind") or (row.get("type") or "outright").lower()
    # The published proceeds are comparable to clean cash, including any index uplift.
    # Use decimal arithmetic here so an exact tolerance boundary remains inclusive.
    clean = Decimal(str(abs(nominal))) * Decimal(str(clean_price)) * Decimal(str(ratio)) / 100
    operation = {
        "settlement_date": day, "trade_date": control.get("trade_date"), "isin": isin, "kind": kind,
        "clean_price_per_100": clean_price, "nominal_m": abs(nominal), "index_ratio": ratio,
        "own_clean_m": float(clean), "own_accrued_m": abs(nominal) * accrued * ratio / 100 if accrued is not None else None,
        "own_settlement_m": cash, "dmo_control_m": None, "difference_m": None,
    }
    if kind == "syndication":
        texts = spec["control_text"]
        operation.update(note_en=texts["commission_note_en"], note_es=texts["commission_note_es"])
    if "value" in control:
        official = Decimal(str(control["value"]))
        difference = clean - official
        limits = spec["control_tolerances"]
        tolerance = (clean * Decimal(str(limits["syndication_pct"])) / 100 if kind == "syndication"
                     else Decimal(str(limits["auction_and_tender_m"])))
        operation.update(dmo_control_m=float(official), dmo_control_source=control["origin"],
                         difference_m=float(difference), tolerance_m=float(tolerance),
                         control_breach=abs(difference) > tolerance)
    return operation


def _control_breaches(operations):
    breaches = []
    for operation in operations:
        if operation.get("control_breach"):
            difference = operation["difference_m"]
            isin = operation["isin"]
            display = f"{difference:+.12f}".rstrip("0").rstrip(".")
            display_es = display.replace(".", ",")
            breaches.append({
                "code": "GBP_FINANCING_CONTROL_BREACH",
                "date": operation["settlement_date"], "trade_date": operation["trade_date"],
                "isin": isin, "kind": operation["kind"],
                "difference_m": difference, "tolerance_m": operation["tolerance_m"],
                "cause_en": f"{isin} clean cash difference exceeds the control tolerance (own calculation minus DMO {display} GBP million).",
                "cause_es": f"La diferencia del efectivo limpio de {isin} rebasa la tolerancia de control (cálculo propio menos DMO {display_es} M£).",
            })
    return breaches


def gilt_cash(cfg, rows, archive, today, apf_maturities=(), apf_redemptions=(), *, reconciliation_notes=None,
              operations=None):
    """Daily settled flows in £mn, with per-instrument reasons for withheld days."""
    spec = cfg["t597u"]["treasury_financing"]
    closed = uk_holidays(cfg)
    first = min(archive)
    terms_by_isin = dict(rows.get("gilt_terms", {}))
    terms_by_isin.update({r["isin"]: r for r in rows.get("d1a", []) if r.get("isin")})
    issues, redemptions = defaultdict(float), defaultdict(float)
    missing, reported = defaultdict(list), defaultdict(set)
    unexplained = defaultdict(list)
    materiality = Decimal(str(cfg["t599u"]["d1a_materiality_m"]["value"]))
    apf_cash = dict(apf_redemptions)
    for row in rows["d21e"]:
        day, isin = row.get("settlement"), row.get("isin")
        if not day or not first <= day <= today:
            continue
        reported[day].add(isin)
        kind = _d21e_kind(row)
        if kind in {"cancel", "exchange"}:
            continue
        # D2.1E supplies nominal and a fallback price. Prefer the published AAP or reoffer.
        published = spec["clean_prices"].get(day, {}).get(isin, {})
        clean_price = _num(published.get("value", row.get("clean_price")))
        nominal = _num(row.get("nominal_m"))
        terms = terms_by_isin.get(isin, {})
        if clean_price is None or not nominal:
            missing[day].append(f"{isin or 'unknown ISIN'}: settlement price or nominal unavailable")
            continue
        ratio = 1.0
        if "index" in terms.get("type", "").lower() or "index-linked" in (terms.get("name") or row.get("name", "")).lower():
            ratio = spec["index_ratios"].get(day, {}).get(isin, {}).get("value")
            if not ratio:
                missing[day].append(f"{isin}: official settlement-date index ratio unavailable")
                continue
        first_coupon = spec["short_first_coupons"].get(isin, {}).get("value")
        accrued = accrued_interest(terms, day, closed, spec["ex_dividend_business_days"]["value"], first_coupon)
        cash = abs(nominal) * (clean_price + accrued) * ratio / 100 if accrued is not None else None
        direction = 1 if kind == "buyback" else -1
        if operations is not None and direction == -1 and isin:
            operations.append(_financing_operation(spec, row, clean_price, nominal, ratio, accrued, cash))
        if cash is None:
            missing[day].append(f"{isin}: coupon rate or payment period unavailable")
            continue
        issues[day] += direction * cash
    snapshots = sorted(d for d in archive if d <= today)
    for previous, day in zip(snapshots, snapshots[1:]):
        before, after = archive[previous], archive[day]
        current = date.fromisoformat(day)
        if _next_bd(date.fromisoformat(previous), closed) != current:
            continue  # The missing snapshot already prevents a complete weekly sum.
        week_end = current + timedelta(days=(2 - current.weekday()) % 7)
        for isin in before.keys() - after.keys() - reported[day]:
            terms = terms_by_isin.get(isin, {})
            maturity = terms.get("redemption_date")
            # D1A may remove a stock on the close before its payment date.
            following = _next_bd(date.fromisoformat(day), closed).isoformat()
            if maturity not in (day, following) or maturity > today:
                unexplained[week_end, isin].append((day, -Decimal(str(before[isin]))))
                continue
            if apf_maturities is None or maturity in apf_maturities and maturity not in apf_cash:
                missing[maturity].append(f"{isin}: private cash redemption unavailable")
                continue
            gilt_type = terms.get("type", "")
            if gilt_type == "Conventional":
                redemptions[maturity] += before[isin]
            elif gilt_type == "Index-linked 3 months":
                ratio = spec["index_ratios"].get(maturity, {}).get(isin, {}).get("value")
                if ratio is not None:
                    redemptions[maturity] += before[isin] * ratio
                else:
                    missing[maturity].append(f"{isin}: official redemption-date index ratio unavailable")
            else:
                missing[maturity].append(f"{isin}: private cash redemption unavailable")
        for isin in after.keys() - reported[day]:
            change = Decimal(str(after[isin])) - Decimal(str(before.get(isin, 0)))
            if change:
                unexplained[week_end, isin].append((day, change))
    for (_, isin), changes in sorted(unexplained.items()):
        # Each unexplained movement counts toward the weekly cap for that gilt.
        immaterial = sum(abs(amount) for _, amount in changes) <= materiality
        notes = reconciliation_notes if immaterial else missing
        if notes is not None:
            for day, amount in changes:
                number = format(amount.normalize(), "+f").replace("-", "−").replace(".", ",")
                classification = "immaterial" if immaterial else "material"
                notes.setdefault(day, []).append(f"unexplained {number} M£ in D1A amount in issue ({isin}), {classification}")
    for day in redemptions.keys() & apf_cash.keys():
        if apf_cash[day] > redemptions[day]:
            missing[day].append("APF nominal exceeds verified gilt redemptions")
        else:
            redemptions[day] -= apf_cash[day]
    return issues, redemptions, missing


def build_weekly(cfg, rows, archive, gilt_redemptions, today, *, apf_maturities=(), apf_redemptions=(),
                 operations=None):
    """Complete only if the DMO settlement feeds cover every session and all legs are cash."""
    if not archive or not rows.get("d21e"):
        return []
    last = min(today, max(archive))
    first = min(archive)
    reconciliation_notes = {}
    gilt_issues, gilt_maturities, missing_gilt_cash = gilt_cash(
        cfg, rows, archive, last, apf_maturities, apf_redemptions, reconciliation_notes=reconciliation_notes,
        operations=operations)
    if not rows.get("d22d"):
        return []
    bill_issues, bill_maturities, missing_bill_cash = bill_cash(rows["d22d"], last)
    latest_bill_settlement = max((_iso(r.get("issue_date")) or "" for r in rows["d22d"]), default="")
    latest_gilt_settlement = max((_iso(r.get("settlement")) or "" for r in rows["d21e"]), default="")
    for day, value in gilt_redemptions:
        if value and day not in gilt_maturities and day not in missing_gilt_cash:
            missing_gilt_cash[day].append("private gilt redemption cash unavailable")
    # D2.1E only advances on a gilt auction settlement. During an official DMO pause the
    # last auction can sit weeks behind D1A / D2.2D. If D2.1E loaded, D1A covers `last`,
    # and D1A shows no unpriced gilt change after that last gilt settlement, a zero-auction
    # week is complete: cap only by bills and D1A, never invent a later gilt auction.
    d1a_covers_last = bool(archive) and max(archive) >= last
    unpriced_gilt_after = any(day > latest_gilt_settlement for day in missing_gilt_cash) if latest_gilt_settlement else True
    if rows.get("d21e") and d1a_covers_last and latest_gilt_settlement and not unpriced_gilt_after:
        settled_through = min(last, latest_bill_settlement) if latest_bill_settlement else last
    else:
        settled_through = min(last, latest_bill_settlement, latest_gilt_settlement)
    day = date.fromisoformat(first)
    day -= timedelta(days=(day.weekday() - 3) % 7)
    closed = uk_holidays(cfg)
    result = []
    while day.isoformat() <= today:
        close = day + timedelta(days=6)
        sessions = [(day + timedelta(days=i)).isoformat() for i in range(7)
                    if (day + timedelta(days=i)).weekday() < 5 and (day + timedelta(days=i)).isoformat() not in closed]
        observed = [d for d in sessions if d in archive and d <= last]
        reasons = {d: sorted(missing_gilt_cash.get(d, []) +
                             (["Treasury bill settlement price or nominal unavailable"] if d in missing_bill_cash else []))
                   for d in sessions if d in missing_gilt_cash or d in missing_bill_cash}
        unpriced = sorted(reasons)
        covered = bool(sessions) and observed == sessions and close.isoformat() <= settled_through
        bill_issue = round(sum(bill_issues[d] for d in observed), 6)
        bill_maturity = round(sum(bill_maturities[d] for d in observed), 6)
        gilt_issue = round(sum(gilt_issues[d] for d in observed), 6)
        gilt_maturity = round(sum(gilt_maturities[d] for d in observed), 6)
        result.append({"week_start": day.isoformat(), "date": close.isoformat(), "sessions": len(observed),
                       "expected_sessions": len(sessions), "partial_week": not covered or bool(unpriced),
                       "missing_sessions": sorted(set(sessions) - set(observed)),
                       "settlement_reports_through": settled_through, "missing_cash_dates": unpriced, "cash_issues": reasons,
                       "d1a_notes": {d: sorted(reconciliation_notes[d]) for d in sessions if d in reconciliation_notes},
                       "bill_issuance_cash": bill_issue, "bill_redemptions": bill_maturity,
                       "gilt_issuance_and_buyback_cash": gilt_issue, "gilt_private_redemptions": gilt_maturity,
                       "net_financing_cash": round(gilt_issue + gilt_maturity + bill_issue + bill_maturity, 6)
                       if covered and not unpriced else None,
                       # t606u: cash of each session already settled and fully priced, for the provisional estimate (never summed beyond that)
                       "session_cash": {d: round(gilt_issues[d] + gilt_maturities[d] + bill_issues[d] + bill_maturities[d], 6)
                                        for d in observed if d <= settled_through and d not in reasons}})
        day += timedelta(days=7)
    return result


def attach(cfg, fiscal, rows, archive, iss, weekly, policy, today, apf_maturities=(), apf_redemptions=()):
    unit = cfg["units"]["balance_sheet"]
    source = "DMO:D2.1E,D2.2D,D1A"
    derived = fiscal["derived"]
    operations = []
    windows = build_weekly(cfg, rows, archive, iss.get("gilt_redeemed_private", []), today,
                           apf_maturities=apf_maturities, apf_redemptions=apf_redemptions, operations=operations)
    operations.sort(key=lambda op: (op["settlement_date"], op["isin"]), reverse=True)
    fiscal["financing_operations"] = operations
    fiscal["financing_control_breaches"] = _control_breaches(operations)
    complete = [(r["date"], r["net_financing_cash"]) for r in windows if r["net_financing_cash"] is not None]
    card = entry("net_treasury_financing_weekly", complete, "Net Treasury financing (approximation: clean + accrued)",
                 "weekly", unit, cfg, source)
    spec = cfg["t597u"]["treasury_financing"]
    texts = spec["control_text"]
    card.update(display_only=True, origin=spec["origin"], method_en=texts["method_en"], method_es=texts["method_es"])
    past = [row for row in windows if row["date"] <= today]
    if past:
        latest = past[-1]
        card.update(partial_week=latest["partial_week"], sessions=latest["sessions"], coverage=latest)
        if latest["partial_week"] and complete:
            card.update(status="reference", calendar_status="reference")
        elif latest["partial_week"]:
            card.update(withheld_cause="DMO settlement cash or end-of-day coverage incomplete")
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
    fiscal["_open_weeks"] = [row for row in windows if row["date"] > today]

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
    if "exchequer_residual_4w" in derived:
        derived["exchequer_residual_4w"].update(label="Exchequer flow estimate (residual) · four weeks", display_only=True)
    if "coupons_private_paid" in derived:
        derived["coupons_private_paid"].update(label="Gilt coupons to private holders (scheduled, estimate)", display_only=True)
    if "gilt_redeemed_apf" in derived:
        derived["gilt_redeemed_apf"].update(display_only=True)
    observed = [derived[k].get("date") for k in ("gross_marketable_debt", "exchequer_residual_weekly") if k in derived]
    fiscal["as_of"] = max((day for day in observed if day), default=fiscal["as_of"])
