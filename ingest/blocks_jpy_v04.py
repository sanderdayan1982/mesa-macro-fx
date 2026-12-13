"""JPY definitive daily flows, settlement and BoJ operations enrichment."""
from __future__ import annotations
from datetime import date, timedelta
from typing import Dict, List, Optional
from . import series as S
from .series import Series
from .blocks import entry
from .scoring import Comps
from .ops_jpy import adjacent_session, daily_release_at, holidays


def _cal_card(label: str, ahead: Series, unit: str, days: int = 28, n: int = 8, note: Optional[str] = None) -> dict:
    lim = (date.today() + timedelta(days=days)).isoformat()
    sel = [(d, v) for d, v in ahead if d <= lim and v]
    out = {"label": label, "value": round(sum(v for _, v in sel), 1) if ahead else None, "unit": unit,
           "status": "fresh" if ahead else "unavailable", "date": date.today().isoformat(), "calendar": sel[:n]}
    if note:
        out["note"] = note
    return out


def _pct(v: Optional[float], base: Optional[float]) -> Optional[float]:
    if v is None or not base:
        return None
    return round(v / base * 100, 4)


def fiscal_weeks(ni: Dict[str, Series], closed, today: str) -> List[dict]:
    """Roll covered daily cash flows into fixed Monday–Friday settlement weeks."""
    from collections import defaultdict

    groups = defaultdict(dict)
    for day, value in ni.get("net_issuance_private_daily", []):
        session = date.fromisoformat(day)
        if session.weekday() < 5 and day not in closed:
            friday = session + timedelta(days=4 - session.weekday())
            groups[friday][day] = value
    legs = {
        "JGB issuance settled": dict(ni.get("issued_jgb", [])),
        "Treasury bills issued (discount cash)": dict(ni.get("issued_tbill", [])),
        "JGB principal redeemed to the private sector": dict(ni.get("matured_jgb_net", [])),
        "Treasury bill principal redeemed": dict(ni.get("matured_tbill", [])),
    }
    rows = []
    for friday, observations in sorted(groups.items()):
        days = [(friday - timedelta(days=i)).isoformat() for i in range(4, -1, -1)]
        expected = {d for d in days if d not in closed}
        total = round(sum(observations.values()), 3)
        amounts = {label: round(sum(series.get(d, 0.0) for d in observations), 3)
                   for label, series in legs.items()}
        explained = round(sum(amounts.values()), 3)
        rows.append({"week_ending": friday.isoformat(), "last_session": max(observations),
                     "sessions": len(observations), "partial_week": set(observations) != expected or today < friday.isoformat(),
                     "value": total, "reconciliation": {**amounts, "Total explained": explained,
                                                         "Unexplained residual": round(total - explained, 3)}})
    return rows


def _vote_fiscal(block: dict, cfg: dict, ni: Dict[str, Series], today: str) -> None:
    now = date.fromisoformat(today)
    friday = now - timedelta(days=(now.weekday() - 4) % 7)
    weeks = fiscal_weeks(ni, holidays(cfg), today)
    complete = [w for w in weeks if not w["partial_week"] and not w["reconciliation"]["Unexplained residual"]]
    values = [(w["week_ending"], w["value"]) for w in complete]
    latest = values[-1] if values and values[-1][0] == friday.isoformat() else None
    score = (1 if latest[1] > 0 else -1 if latest[1] < 0 else 0) if latest else None
    direction = {1: "INJECTION", -1: "DRAIN", 0: "NEUTRAL", None: "NO DATA"}[score]
    unit = cfg["units"]["balance_sheet"]
    label = "Net issuance to the private sector (completed weeks, − = drain)"
    source = cfg["t581u"]["fiscal"]["origin"]
    e = entry("net_issuance_private_weekly", values, label, "weekly", unit, cfg, source,
              status="fresh" if latest else "stale" if values else "unavailable")
    e.update(label_en=label, label_es="Emisión neta al sector privado (semanas completas, − = drena)",
             weekly_observations=weeks[-14:], label_sign="negative_drains_reserves")
    if weeks:
        e.update(partial_week=weeks[-1]["partial_week"], sessions=weeks[-1]["sessions"])
    if complete:
        e["reconciliation"] = complete[-1]["reconciliation"]
    block["derived"]["net_issuance_private_weekly"] = e
    for count in (4, 13):
        key = f"net_issuance_private_{count}w"
        window = values[-count:]
        consecutive = len(window) == count and (
            date.fromisoformat(window[-1][0]) - date.fromisoformat(window[0][0])
        ).days == 7 * (count - 1)
        series = [(window[-1][0], round(sum(v for _, v in window), 3))] if consecutive and latest else []
        reading = entry(key, series, f"Net issuance to the private sector · {count} complete weeks",
                        "weekly", unit, cfg, source)
        reading.update(display_only=True, label_sign="negative_drains_reserves")
        block["derived"][key] = reading
    block["as_of"] = latest[0] if latest else e.get("date") or block.get("as_of")
    components = Comps(cfg, "sum")
    if score is not None:
        components.flow("net_issuance_weekly_direction", score)
    block["signals"].update(
        traffic_light={1: "GREEN", -1: "RED", 0: "YELLOW", None: "NONE"}[score],
        score=score, label=direction, vote_inputs=["net_issuance_private_weekly"],
        method_tag=cfg["t581u"]["fiscal"]["method_tag"],
        components=components.to_dict(),
        detail=(f"{label}: {latest[1]:+,.3f} {unit}, week ending {latest[0]}" if latest else "No completed settlement week available"),
        alerts=[{"metric": "net_issuance_private_weekly", "level": "WATCH" if score == -1 else "SAFE" if latest else "NO DATA",
                 "value": latest[1] if latest else None, "threshold": None, "status": e["status"],
                 "action_hint": "Negative net issuance drains reserves"}],
    )
    for key, value, description in (("fiscal_regime", None, "Fiscal settlement regime"),
                                    ("fiscal_regime_score", score, "Fiscal settlement score")):
        block["derived"][key] = dict(label=description, value=value, regime=direction, status=e["status"], date=e["date"])


def enrich_fiscal(block: dict, cfg: dict, daily: Dict[str, Dict[str, Series]], ni: Dict[str, Series], juqp: Optional[dict], cab_level: Optional[float],
                  mei_note: Dict[str, object]) -> dict:
    unit = cfg["units"]["balance_sheet"]
    D = block["derived"]
    fin = daily.get("final", {})
    real = S.clean(fin.get("treasury", []))
    D["treasury_realized_daily"] = entry("treasury_realized_daily", real,
                                         "Treasury and others: effect on reserves (final)", "daily", unit, cfg, "boj:juq jd")
    if real:
        D["treasury_realized_daily"]["scheduled_publication"] = daily_release_at(real[-1][0], "jd", cfg)
    t5 = S.rolling_sum(real, 5)
    D["treasury_realized_5d"] = entry("treasury_realized_5d", t5, "Treasury and others, 5 sessions (+ = injection)", "daily", unit, cfg, "derived")
    for kind, key, tag, version in (
        ("jx", "treasury_provisional_daily", "prov", "provisional"),
        ("jp", "treasury_projection_daily", "proj", "projection"),
    ):
        # t588u: the label says what the figure is: «provisional» or «BoJ projection»
        shown = "BoJ projection" if version == "projection" else version
        rec = daily.get("preview", {}).get(kind)
        if rec and rec[tag].get("treasury") is not None:
            day = rec["date"]
            D[key] = entry(key, [(day, rec[tag]["treasury"])], f"Treasury and others ({shown})", "daily", unit, cfg, f"boj:juq {kind}")
            D[key].update(data_version=version, display_only=True, age_days=max(0, D[key].get("age_days") or 0),
                          scheduled_publication=daily_release_at(day, kind, cfg))
    # t588u: when the jx file of a day carries both the BoJ projection (予想, column F) and the provisional result (速報,
    # column G), Treasury surprise = provisional − BoJ projection. Context only: display_only, never votes.
    jx = daily.get("preview", {}).get("jx")
    if jx and jx["prov"].get("treasury") is not None and jx["proj"].get("treasury") is not None:
        day = jx["date"]
        surprise = jx["prov"]["treasury"] - jx["proj"]["treasury"]
        D["treasury_surprise_daily"] = entry("treasury_surprise_daily", [(day, surprise)],
                                             "Treasury surprise (provisional − BoJ projection; context, no vote)", "daily", unit, cfg, "boj:juq jx")
        D["treasury_surprise_daily"].update(data_version="provisional", display_only=True, context_only=True,
                                            provisional=jx["prov"]["treasury"], boj_projection=jx["proj"]["treasury"],
                                            age_days=max(0, D["treasury_surprise_daily"].get("age_days") or 0),
                                            scheduled_publication=daily_release_at(day, "jx", cfg))
    if "treasury_projection_daily" in D:
        block["series"]["treasury_funds_projection"] = D.pop("treasury_projection_daily")
    # MoF net issuance by issue date, net of the BoJ's holdings (mei)
    for k, label in (("net_issuance_private_daily", "MoF net issuance to the private sector by issue date (daily; − = drain): −JGB −T-Bill issued + T-Bill matured + JGB redeemed NET of BoJ holdings"),
                     ("issued_jgb", "JGBs issued (issue date; −; competitive + non-price competitive I/II)"), ("issued_tbill", "T-Bills issued (issue date; −)"),
                     ("matured_tbill", "T-Bills matured (+; gross — not in mei)"), ("matured_jgb_net", "JGBs redeemed to the private sector (+; Σ issued − BoJ holding of the line)"),
                     ("matured_jgb_gross", "JGBs redeemed — gross"), ("coupons_jgb_net", "JGB coupons to the private sector (+; net of BoJ holdings by issue)")):
        ser = ni.get(k, [])
        # t683u: los cupones solo existen en los días de pago (serie de eventos, no diaria): como «daily» se marcaba stale entre pagos (último 2026-12-01)
        # aunque el próximo pago ya está en jgb_coupons_net_next_4w. Como «event» sigue la misma regla que boj_share_by_maturity (fresh si hay serie).
        D[k] = entry(k, ser, label, "event" if k == "coupons_jgb_net" else "daily", unit, cfg, "mof:auction results XLS + boj:mei", status="fresh" if ser else "unavailable")
        if k == "coupons_jgb_net" and ser and ni.get("jgb_coupons_net_ahead"):
            # la regla «edad ≤ 1,5 × periodo» no sirve a una serie de pagos puntuales: está al día si ya consta el próximo pago (calendario del MoF/mei)
            D[k]["status"] = D[k]["calendar_status"] = "fresh"
            D[k]["next_publication"] = min(d for d, _ in ni["jgb_coupons_net_ahead"])
            D[k]["equivalence_note"] = "serie de eventos: solo hay dato los días de pago de cupón; próximo pago %s" % D[k]["next_publication"]
    nd = ni.get("net_issuance_private_daily", [])
    days = [d for d, _ in nd]
    def _dense_pos(sers, sign):
        m: Dict[str, float] = {}
        for ser in sers:
            for d, v in ser:
                m[d] = m.get(d, 0.0) + sign * (v or 0.0)
        return [(d, round(m.get(d, 0.0), 1)) for d in days]
    D["mof_issued_gross"] = entry("mof_issued_gross", _dense_pos((ni.get("issued_jgb", []), ni.get("issued_tbill", [])), 1.0), "MoF issuance settled — JGBs + T-Bills (daily; − = drain)", "daily", unit, cfg, "derived", status="fresh" if nd else "unavailable")
    D["mof_redeemed_net"] = entry("mof_redeemed_net", _dense_pos((ni.get("matured_tbill", []), ni.get("matured_jgb_net", [])), 1.0), "MoF redemptions to the private sector — T-Bills gross + JGBs net of BoJ holdings (daily)", "daily", unit, cfg, "derived", status="fresh" if nd else "unavailable")
    n5 = S.rolling_sum(nd, 5)
    D["net_issuance_private_5d"] = entry("net_issuance_private_5d", n5, "MoF net issuance to the private sector, 5 sessions (− = drain)", "daily", unit, cfg, "derived", status="fresh" if n5 else "unavailable",
                                         equivalence_note="J3: decomposition of the Treasury flow — never summed with 財政等要因 (identity, round 1)")
    resid = S.merge_series(real, nd, lambda a, b: round(a - b, 1))
    # t593u · decisión de Sander 8-dic-2026: mismo nombre que en el AUD (#42). Valor sin cambios (factor Tesoro − emisión neta del MoF
    # al sector privado); el id interno se mantiene. Contexto, sin voto (votes: false). La advertencia de intervención retirada en t581u
    # pasa a la nota (equivalence_note), para que ningún JSON del JPY publicado contenga «intervention» fuera de la serie oficial del MoF.
    residual_en = "Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)"
    D["treasury_ex_issuance_daily"] = entry("treasury_ex_issuance_daily", resid, residual_en, "daily", unit, cfg, "derived")
    D["treasury_ex_issuance_daily"].update(
        label_en=residual_en, label_es="Flujo fiscal sin financiación (ingresos − pagos, sin emisión ni amortizaciones de deuda)",
        display_only=True, context_only=True, votes=False, role="contexto (no vota)",
        equivalence_note="Treasury and others includes flows of foreign monetary authorities")
    # t594u · orden de Sander 8-dic-2026: fiscal_ex_debt_daily (= factor Tesoro + emisión neta) sumaba la emisión en vez de restarla y la
    # contaba dos veces; queda retirada. El saldo fiscal puro es treasury_ex_issuance_daily = factor Tesoro − emisión neta (signo de la mesa).
    D["jgb_redemptions_net_next_12m"] = _cal_card("JGB redemptions next 12 months — NET of BoJ holdings (mei)", ni.get("jgb_redemptions_net_ahead", []), unit, 365, 6,
                                                  note="gross %s" % round(sum(v for _, v in ni.get("jgb_redemptions_gross_ahead", [])), 0))
    D["jgb_coupons_net_next_4w"] = _cal_card("JGB coupons next 4 weeks — NET of BoJ holdings", ni.get("jgb_coupons_net_ahead", []), unit)
    D["tbill_maturities_next_4w"] = _cal_card("T-Bill maturities next 4 weeks (gross)", ni.get("tbill_maturities_ahead", []), unit)
    D["boj_share_by_maturity"] = entry("boj_share_by_maturity", ni.get("boj_share_by_maturity", []), "BoJ share of each JGB maturity (mei / Σ issued)", "event", "ratio", cfg, "boj:mei", status="fresh" if ni.get("boj_share_by_maturity") else "unavailable")
    D["mof_data_cut"] = {"label": "MoF settlement coverage — last issue date in XLS and HTML results", "value": mei_note.get("mof_lag_days"), "cut_date": mei_note.get("mof_cut"),
                         "status": "fresh" if mei_note.get("mof_cut") else "unavailable", "date": mei_note.get("mof_cut"), "xls_cut": mei_note.get("xls_cut"), "coverage_gaps": mei_note.get("coverage_gaps", []), "note": "The settlement coverage combines the historical MoF workbook and complete published auction results"}
    D["mei_asof"] = {"label": "BoJ JGB holdings snapshot (mei) used for netting", "value": mei_note.get("total"), "cut_date": mei_note.get("asof"), "published": mei_note.get("published"),
                     "unit": unit, "status": "fresh" if mei_note.get("asof") else "unavailable", "date": date.today().isoformat(), "unmapped": mei_note.get("unmapped", [])}
    if juqp:
        D["monthly_projection"] = {"label": "BoJ monthly projection (見込み) %s — Treasury funds and others" % juqp.get("month"), "value": juqp.get("treasury"), "unit": unit,
                                   "status": "reference", "date": juqp.get("month") + "-01" if juqp.get("month") else None,
                                   "published": juqp.get("published"), "data_version": "projection", "display_only": True,
                                   "breakdown": {"jgb_net": juqp.get("jgb_net"), "tbill_net": juqp.get("tbill_net"), "other": juqp.get("other"), "banknotes": juqp.get("banknotes"), "surplus": juqp.get("surplus")},
                                   "shortage_days": juqp.get("shortage_days", []), "surplus_days": juqp.get("surplus_days", []),
                                   "note": "monthly reconciliation target: MoF net issuance (net of mei) vs 国債等 + 国庫短期証券等 (BoJ-held redemptions excluded, note 4)"}
        m = juqp.get("month")
        if m and nd:
            mo = [v for d, v in nd if d.startswith(m) and v is not None]
            ref_m = m
            if not mo:
                ref_m = nd[-1][0][:7]
                mo = [v for d, v in nd if d.startswith(ref_m) and v is not None]
            D["monthly_reconciliation"] = {"label": "Month-to-date MoF net issuance (%s) vs BoJ projected JGB + T-Bill net (%s)" % (ref_m, m), "value": round(sum(mo), 1) if mo else None, "unit": unit,
                                           "projected": (juqp.get("jgb_net") or 0) + (juqp.get("tbill_net") or 0), "days": len(mo), "month": ref_m, "status": "fresh" if mo else "unavailable", "date": date.today().isoformat()}
    C = Comps(cfg, "sum")
    if cab_level:
        C.flow("treasury_5d_pct", _pct(t5[-1][1], cab_level) if t5 else 0.0)
        if n5:
            C.flow("net_issuance_5d_pct", _pct(n5[-1][1], cab_level))
        for k, v in ((block["signals"].get("components") or {}).get("flow", {})).items():
            C.flow(k, v)
    block["signals"]["components_v04"] = dict(C.to_dict(), note="Daily Treasury factor and MoF net issuance as percentages of current account balances")
    _vote_fiscal(block, cfg, ni, date.today().isoformat())
    return block


def enrich_central_bank(block: dict, cfg: dict, daily: Dict[str, Dict[str, Series]], ops: Dict[str, Series], recon: Series, cab_level: Optional[float], ops_note: Dict[str, object]) -> dict:
    unit = cfg["units"]["balance_sheet"]
    D = block["derived"]
    fin = daily.get("final", {})
    for k, label in (("ops_ex_lsp", "BOJ Loans and Market Operations excl. Loan Support Program (daily file; cash)"), ("jgb_purch", "Outright purchases of JGBs settled (daily file; CASH)"),
                     ("banknotes", "Banknotes factor (− = net issuance)"), ("net_change", "Net change in current account balances"), ("cab", "Current account balances (amount outstanding)")):
        ser = S.clean(fin.get(k, []))
        D["%s_v04" % k] = entry("%s_v04" % k, ser, label, "daily", unit, cfg, "boj:juq jd", status="fresh" if ser else "unavailable")
    for k, label in (("jgb_purch_settled", "Outright JGB purchases by operation — FACE, at Date of Exercise (T+1)"), ("ops_net_daily", "Net of reported BoJ operations (face value)"),
                     ("slf_out", "Securities lending facility — JGSs sold under repo (− at start)"), ("pooled_supplied", "Funds-supplying against pooled collateral (+ at start)"),
                     ("jgb_purch_upto1y", "BoJ outright JGB purchases — residual maturity ≤ 1Y (face)"),
                     ("jgb_purch_1to3y", "BoJ outright JGB purchases — residual maturity > 1Y to 3Y [2Y sector] (face)"),
                     ("jgb_purch_3to5y", "BoJ outright JGB purchases — residual maturity > 3Y to 5Y [5Y sector] (face)"),
                     ("jgb_purch_5to10y", "BoJ outright JGB purchases — residual maturity > 5Y to 10Y [10Y sector] (face)"),
                     ("jgb_purch_10to25y", "BoJ outright JGB purchases — residual maturity > 10Y to 25Y [20Y sector] (face)"),
                     ("jgb_purch_over25y", "BoJ outright JGB purchases — residual maturity > 25Y [30Y/40Y sector] (face)"),
                     ("jgb_purch_iib", "BoJ outright JGB purchases — Inflation-Indexed Bonds (face)")):
        ser = ops.get(k, [])
        D[k] = entry(k, ser, label, "daily", unit, cfg, "boj:ope XLSX by operation", status="fresh" if ser else "unavailable")
    D["jgb_purch_face_minus_cash"] = entry("jgb_purch_face_minus_cash", recon, "Reconciliation: JGB purchases FACE (ope) − CASH (daily file), same settlement date", "daily", unit, cfg, "derived",
                                           status="fresh" if recon else "unavailable", equivalence_note="the reserve flow is the cash line; face is what the market delivered (7,659 vs 7,200 on 2026-09-10)")
    closed = holidays(cfg)
    rolling_ops = []
    o5 = []
    for day, value in ops.get("ops_net_daily", []):
        if rolling_ops and adjacent_session(date.fromisoformat(day), -1, closed).isoformat() != rolling_ops[-1][0]:
            rolling_ops = []
        rolling_ops = (rolling_ops + [(day, value)])[-5:]
        if len(rolling_ops) == 5:
            o5.append((day, round(sum(v for _, v in rolling_ops), 3)))
    D["ops_net_5d"] = entry("ops_net_5d", o5, "BoJ operations net, 5 sessions (face)", "daily", unit, cfg, "derived", status="fresh" if o5 else "unavailable")
    D["ops_calendar_next_4w"] = _cal_card("Operation end dates next 4 weeks (− repayments of funds-supplying ops, + SLF repurchases)", ops.get("ops_calendar_ahead", []), unit)
    D["ops_data_cut"] = {"label": "Last operations file parsed", "value": ops_note.get("lag_days"), "cut_date": ops_note.get("last_date"), "status": "fresh" if ops_note.get("last_date") else "unavailable",
                         "date": date.today().isoformat(), "note": "ope files: %s; daily files: %s" % (ops_note.get("ope_files"), ops_note.get("daily_files"))}
    C = Comps(cfg, "mean2")
    if cab_level:
        j = D.get("jgb_purch_v04", {}).get("value")
        if o5:
            C.flow("ops_net_5d_pct", _pct(o5[-1][1], cab_level))
        cash5 = S.rolling_sum(S.clean(fin.get("ops_ex_lsp", [])), 5)
        if cash5:
            C.flow("ops_cash_5d_pct", _pct(cash5[-1][1], cab_level))
        for k, v in ((block["signals"].get("components") or {}).get("flow", {})).items():
            C.flow(k, v)
    block["signals"]["components_v04"] = dict(C.to_dict(), note="shadow (J4): operations by operation (face) + 金融調節 cash line, 5 sessions in % of 当座預金残高; cuts by the v0.4 replay")
    return block
