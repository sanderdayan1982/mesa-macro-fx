"""GBP v0.4 enrichment — operation-level BoE series, DMO issuance by settlement, APF calendar and the Exchequer residual,
added to the v0.3 blocks WITHOUT touching the live scores (shadow components in signals.components_v04)."""
from __future__ import annotations
from datetime import date, timedelta
from typing import Dict, Optional
from . import series as S
from .series import Series
from .blocks import entry
from .calendar_gbp import uk_holidays
from .scoring import Comps


def _cal_card(label: str, ahead: Series, unit: str, days: int = 28, n: int = 8) -> dict:
    lim = (date.today() + timedelta(days=days)).isoformat()
    sel = [(d, v) for d, v in ahead if d <= lim]
    return {"label": label, "value": round(sum(v for _, v in sel), 3) if ahead else None, "unit": unit,
            "status": "fresh" if ahead else "unavailable", "date": date.today().isoformat(), "calendar": sel[:n]}


def apf_sales_window(cfg: dict, sales: Series) -> Series:
    """Sum UK sessions backward from each observed settlement in the APF results file."""
    amounts = dict(sales)
    closed = uk_holidays(cfg)
    length = cfg["t597u"]["funding"]["window"]["value"]
    output = []
    for day, _ in sales:
        session = date.fromisoformat(day)
        trailing = [day]
        while len(trailing) < length:
            session -= timedelta(days=1)
            if session.weekday() < 5 and session.isoformat() not in closed:
                trailing.append(session.isoformat())
        output.append((day, round(sum(amounts.get(d, 0) for d in trailing), 4)))
    return output


def enrich_central_bank(block: dict, cfg: dict, ops: Dict[str, Series], apf: Dict[str, Series], resid: Dict[str, Series]) -> dict:
    unit = cfg["units"]["balance_sheet"]
    D = block["derived"]
    reserves_w = S.clean([(d, v) for d, v in zip(block["history"]["dates"], block["history"]["rows"].get("reserves", [])) if v is not None])
    for k, label, src in (("str_net_daily", "STR net flow (+ allocated, − matured; by operation)", "BoE:short-term-repo-omos-by-operation.xlsx"),
                          ("str_outstanding_ops", "STR outstanding (from operations)", "BoE:short-term-repo-omos-by-operation.xlsx"),
                          ("iltr_net_daily", "ILTR net flow (+ allocated, − matured)", "BoE:indexed-long-term-repo-omos-by-operation.xlsx"),
                          ("iltr_outstanding_ops", "ILTR outstanding (from operations)", "BoE:indexed-long-term-repo-omos-by-operation.xlsx"),
                          ("ctrf_net_daily", "CTRF net flow", "BoE:contingent-term-repo-operations-results.xlsx"),
                          ("repo_net_daily", "STR + ILTR + CTRF net flow (daily)", "derived"),
                          ("iltr_cover", "ILTR cover (total bids / allocated)", "BoE:ILTR by operation"),
                          ("apf_sales_daily", "APF gilt sales settled (− reserves, proceeds)", "BoE:gilt-sales-time-series.xlsx")):
        ser = (ops if k in ops else apf).get(k, [])
        D[k] = entry(k, ser, label, "daily", "ratio" if k == "iltr_cover" else unit, cfg, src, status="fresh" if ser else "unavailable")
    D["repo_maturities_next_4w"] = _cal_card("STR/ILTR/CTRF maturing in the next 4 weeks (scheduled drain)", ops.get("repo_maturities_ahead", []), unit)
    D["apf_redemptions_next_12m"] = _cal_card("APF gilt redemptions in the next 12 months (HMT → BoE, no reserve effect; refinancing need)", apf.get("apf_redemptions_ahead", []), unit, 365, 6)
    sales = apf.get("apf_sales_daily", [])
    if cfg.get("t597u"):
        a5 = apf_sales_window(cfg, sales)
        freq = "event"
    else:
        a5, freq = S.rolling_sum(sales, 5), "daily"
    D["apf_sales_5d"] = entry("apf_sales_5d", a5, "APF sales, 5 sessions", freq, unit, cfg,
                             "BoE:gilt-sales-time-series.xlsx" if cfg.get("t597u") else None,
                             status="fresh" if a5 else "unavailable")
    r5 = S.rolling_sum(ops.get("repo_net_daily", []), 5)
    D["repo_net_5d"] = entry("repo_net_5d", r5, "Repo net flow, 5 sessions", "daily", unit, cfg, status="fresh" if r5 else "unavailable")
    D["exchequer_residual_weekly"] = entry("exchequer_residual_weekly", resid.get("exchequer_residual_weekly", []),
                                           "Exchequer residual = ΔR − ΔSTR − ΔLTR − ΔAPF − ΔTFSME − ΔW&M + ΔNotes (weekly identity)", "weekly", unit, cfg, "derived:IADB",
                                           status="fresh" if resid.get("exchequer_residual_weekly") else "unavailable",
                                           equivalence_note="Exchequer + unobserved clients (foreign central banks, CCPs); cleaned per ADJUDICACION_METRICAS_GBP.md 4b")
    D["exchequer_residual_4w"] = entry("exchequer_residual_4w", resid.get("exchequer_residual_4w", []), "Exchequer residual, 4 weeks", "weekly", unit, cfg, status="fresh" if resid.get("exchequer_residual_4w") else "unavailable")
    E = block.get("series") or {}
    if cfg.get("t597u"):
        for key in ("apf_sales_daily", "ctrf_net_daily"):
            D[key]["frequency"] = "event"
        D["ctrf_net_daily"]["zero_if_empty"] = cfg["t597u"]["events"]["ctrf"]["zero_if_empty"]
    if "government_account" in E and resid.get("exchequer_residual_weekly"):
        E["government_account"] = entry("government_account", resid["exchequer_residual_weekly"],
                                        "HMG Exchequer residual at BoE (weekly identity ΔR − ΔSTR − ΔLTR − ΔAPF − ΔTFSME − ΔW&M + ΔNotes)",
                                        "weekly", unit, cfg, "derived:IADB", status="fresh", usd_analog="WTREGEN (weekly residual)",
                                        equivalence_note="HMG deposits at BoE are not published as a standalone Weekly Report line; this is the weekly Exchequer residual from the Bank Return identity")
    if "str_auction_result" in E and ops.get("str_outstanding_ops"):
        E["str_auction_result"] = entry("str_auction_result", ops["str_outstanding_ops"],
                                        "STR operation: allotted / outstanding from BoE operations", "weekly", unit, cfg,
                                        "BoE:short-term-repo-omos-by-operation.xlsx", status="fresh")
    if "iltr_auction_result" in E and ops.get("iltr_outstanding_ops"):
        E["iltr_auction_result"] = entry("iltr_auction_result", ops["iltr_outstanding_ops"],
                                         "ILTR operation: allotted / outstanding from BoE operations", "weekly", unit, cfg,
                                         "BoE:indexed-long-term-repo-omos-by-operation.xlsx", status="fresh")
    if "apf_gilt_sales_by_bucket" in E and apf.get("apf_sales_daily"):
        E["apf_gilt_sales_by_bucket"] = entry("apf_gilt_sales_by_bucket", apf["apf_sales_daily"],
                                              "APF gilt sales settled (− reserves, proceeds)", freq, unit, cfg,
                                              "BoE:gilt-sales-time-series.xlsx", status="fresh")
        bucket_rows = apf.get("apf_sales_buckets", [])
        if bucket_rows:
            E["apf_gilt_sales_by_bucket"].update(label="APF gilt sales by announced maturity sector",
                                                bucket_sales=bucket_rows,
                                                bucket_origin=cfg["t597u"]["events"]["apf_sales"]["bucket_origin"])
    if "source_health" in block and E:
        block["source_health"]["series_loaded"] = sum(1 for v in E.values() if v.get("value") is not None)
    C = Comps(cfg, "mean2")
    lvl = S.last(reserves_w)
    lv = lvl[1] if lvl else None
    if lv:
        # a stale or missing print does not enter the shadow vote (orden INTEGRIDAD-01)
        for name, key in (("repo_net_5d_pct", "repo_net_5d"), ("apf_sales_5d_pct", "apf_sales_5d")):
            ev = D[key]
            v = ev.get("value")
            if ev.get("status") in ("fresh", "proxy") and isinstance(v, (int, float)):
                C.flow(name, round(v / lv * 100, 4))
        so = S.last(ops.get("str_outstanding_ops", []))
        io_ = S.last(ops.get("iltr_outstanding_ops", []))
        C.level("repo_dependence_ops_pct", round(((so[1] if so else 0.0) + (io_[1] if io_ else 0.0)) / lv * 100, 4))
    block["signals"]["components_v04"] = dict(C.to_dict(), note="shadow: not in the live score until the v0.4 replay sets the cuts")
    return block


def net_issuance_card(cfg: dict, daily: Series) -> dict:
    five_sessions = S.rolling_sum(daily, 5)
    return entry("net_issuance", five_sessions, "Net issuance to the private sector, five sessions (− = drain)",
                 "daily", cfg["units"]["balance_sheet"], cfg, "derived",
                 equivalence_note="v0.4 reserve sign: − gilt issuance − Treasury bill issuance + private gilt redemptions"
                                  " + Treasury bill maturities; coupons excluded (piece 1, published apart · t604u)")


def coupons_card(cfg: dict, coupons: Series, sessions: Series) -> dict:
    """t604u: gilt coupons to the private sector as their own series (piece 1, interest spending; + = injection), summed over the
    same five sessions as net issuance. A session with no coupon date carries no coupon."""
    paid = dict(coupons)
    daily = [(day, paid.get(day, 0.0)) for day, _ in sessions]
    spec = cfg["t604u"]["coupons"]
    card = entry("gilt_coupons_private_5d", S.rolling_sum(daily, 5), spec["label_en"], "daily", cfg["units"]["balance_sheet"], cfg,
                 "DMO:D1A × APF profile", status="fresh" if daily else "unavailable",
                 equivalence_note="Scheduled coupons to private holders; not part of net issuance (t604u)")
    card.update(label_en=spec["label_en"], label_es=spec["label_es"], sign=spec["sign"], display_only=True)
    return card


def enrich_fiscal(block: dict, cfg: dict, iss: Dict[str, Series], cal: Dict[str, Series], resid: Dict[str, Series], reserves_w: Series) -> dict:
    unit = cfg["units"]["balance_sheet"]
    D = block["derived"]
    for k, label, src in (("gilt_issued_daily", "Gilts issued (Δ amount in issue, by settlement; D1A daily archive)", "DMO:D1A archive"),
                          ("gilt_redeemed_private", "Private-held gilt redemptions (+ reserves)", "DMO:D1A archive − APF profile"),
                          ("gilt_redeemed_apf", "APF-held gilt redemptions (HMT → BoE, no reserve effect)", "DMO:D1A archive × APF profile"),
                          ("tbill_issued", "T-bills issued (− reserves, by issue date)", "DMO:D2.2D"),
                          ("tbill_matured", "T-bills matured (+ reserves)", "DMO:D2.2D"),
                          ("tbill_cover", "T-bill tender cover", "DMO:D2.2D"),
                          ("coupons_private_paid", "Coupons paid to private holders (+ reserves)", "DMO:D1A × APF profile"),
                          ("net_issuance_private_daily", "Net issuance to the private sector (daily; − = drain)", "derived")):
        ser = iss.get(k, [])
        if k == "gilt_redeemed_apf" and cfg.get("t597u"):
            ser = [(day, value) for day, value in ser if value > 0]
        # t705u: los cupones solo tienen fila en las fechas de pago (serie de eventos, no diaria): como «daily» salía stale/retenida entre pagos
        # (último pago 2026-12-07; el calendario del DMO no debe ningún pago hasta enero). Calendario «step» (como nzdm_event/aofm_event): el último
        # pago vale con su fecha real. No cambia valores, votos ni umbrales (display_only).
        D[k] = entry(k, ser, label, "event" if k == "coupons_private_paid" else "daily", "ratio" if k == "tbill_cover" else unit, cfg, src,
                     status="fresh" if ser else "unavailable", freshness_calendar="dmo_coupon_event" if k == "coupons_private_paid" else None)
    D["gilt_redeemed_apf"].update(frequency="event", display_only=True)
    D["net_issuance"] = net_issuance_card(cfg, iss.get("net_issuance_private_daily", []))
    if cfg.get("t604u"):
        D["gilt_coupons_private_5d"] = coupons_card(cfg, iss.get("coupons_private_paid", []), iss.get("net_issuance_private_daily", []))
    D["gilt_redemptions_private_next_4w"] = _cal_card("Private-held gilt redemptions, next 4 weeks", cal.get("gilt_redemptions_private_ahead", []), unit)
    D["gilt_coupons_private_next_4w"] = _cal_card("Coupons to private holders, next 4 weeks", cal.get("gilt_coupons_private_ahead", []), unit)
    D["tbill_maturities_next_4w"] = _cal_card("T-bill maturities, next 4 weeks", iss.get("tbill_maturities_ahead", []), unit)
    D["exchequer_residual_weekly"] = entry("exchequer_residual_weekly", resid.get("exchequer_residual_weekly", []), "Exchequer residual (weekly identity on the Weekly Report)", "weekly", unit, cfg, "derived:IADB",
                                           status="fresh" if resid.get("exchequer_residual_weekly") else "unavailable")
    D["exchequer_residual_4w"] = entry("exchequer_residual_4w", resid.get("exchequer_residual_4w", []), "Exchequer residual, 4 weeks", "weekly", unit, cfg, status="fresh" if resid.get("exchequer_residual_4w") else "unavailable")
    E = block.get("series") or {}
    if "dmo_tbill_tender" in E and iss.get("tbill_issued"):
        E["dmo_tbill_tender"] = entry("dmo_tbill_tender", iss["tbill_issued"],
                                      "DMO T-bill tender issued (D2.2D)", "weekly", unit, cfg,
                                      "DMO:D2.2D", status="fresh")
    if "source_health" in block and E:
        block["source_health"]["series_loaded"] = sum(1 for v in E.values() if v.get("value") is not None)
    C = Comps(cfg, "sum")
    lvl = S.last(reserves_w)
    lv = lvl[1] if lvl else None
    if lv:
        C.flow("net_issuance_5d_pct", round((D["net_issuance"]["value"] or 0.0) / lv * 100, 4))
        C.flow("exchequer_residual_4w_pct", round((D["exchequer_residual_4w"]["value"] or 0.0) / lv * 100, 4))
        C.flow("net_spending_band_x_z", (block["signals"].get("components") or {}).get("flow", {}).get("net_spending_band_x_z", 0.0))
    block["signals"]["components_v04"] = dict(C.to_dict(), note="shadow: not in the live score until the v0.4 replay sets the cuts; CGNCR stays as the monthly anchor")
    return block
