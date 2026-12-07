"""t557u + t559u (órdenes de Sander 05/06-dic-2026) · NZD · sustituir las métricas lentas por diarias / semanales.

Se ejecuta al final de fetch_nzd (después de blocks_nzd y de la capa v0.4) y deja las 4 capas con la regla A + B:
  A = lectura diaria / semanal de la capa (vota 0,85); B = dirección de sus referencias mensuales (vota 0,15 solo si está al día);
  estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y bandera <CAPA>_DIVERGENTE con un nivel menos de confianza.
Las aproximaciones llevan la etiqueta «aproximación» (aproximada=True) y su validación en CALIBRACION_NZD.md. Las series retiradas
salen de los bloques (sus CSV en history/nzd/_retiradas/). Las 5 decisiones de Sander (t559u) se leen de config t557u.decisions_t559u."""
from __future__ import annotations

import csv
import os
from datetime import date, timedelta, timezone
from typing import Dict, List, Optional

from . import funding_nzd as FN
from . import ops_nzd_t557u as O
from . import quality as Q
from . import series as S
from .blocks import (_CONF_DOWN, TRANSMISSION_PRICE_RULE, confirm_state, entry, inherit_calendar, layer_mix, month_es, price_direction,
                     target_coherence)
from .series import Series

OK = ("fresh", "source_current")
APROX = "aproximación"
DIR_SCORE = {"INYECTA": 1.0, "DRENA": -1.0, "ESTABLE": 0.0}
REF = {"role": "reference_monthly", "badge": "mensual · referencia", "layer_block": "B"}

# serie → calendario real (quality.REAL_CALENDARS)
CAL_BY_PREFIX = (("D12:", "rbnz_daily_t1"), ("B2:INM.DN.NZK", "rbnz_daily_sparse"), ("INM.DN.NZK", "rbnz_daily_sparse"), ("B2:", "rbnz_daily_t1"),
                 ("INM.", "rbnz_daily_t1"), ("D3:rr_omo_allocated", "rbnz_omo_weekly"), ("D3:rr_omo_spread", "rbnz_omo_weekly"), ("D3:rr_omo_rate", "rbnz_omo_weekly"),
                 ("D3:rr_omo_outstanding", "rbnz_daily_t1"), ("D3:bmls", "rbnz_daily_t1"), ("D3:", "nzdm_event"), ("D9:", "rbnz_weekly_d9"), ("NZDM:", "nzdm_event"),
                 ("R1:", "rbnz_monthly_m1"), ("R3:", "rbnz_monthly_m1"), ("D10:", "rbnz_monthly_m1"), ("D30:", "rbnz_monthly_m1"), ("C5:", "rbnz_monthly_m1"),
                 ("C50:", "rbnz_monthly_m1"), ("L1:", "rbnz_monthly_m1"), ("L2:", "rbnz_monthly_m1"), ("S40:", "rbnz_monthly_m1"), ("B21:", "rbnz_monthly_m1"),
                 ("D35:", "rbnz_monthly_m1"), ("TSY:", "treasury_ifs_m2"))


def _today() -> date:
    return Q.datetime.now(timezone.utc).date()


def _cur(e: Optional[dict]) -> bool:
    return isinstance(e, dict) and e.get("status") in OK and e.get("calendar_status") != "stale"


def _cal_for(sid: Optional[str]) -> Optional[str]:
    if not sid:
        return None
    for p, c in CAL_BY_PREFIX:
        if sid.startswith(p):
            return c
    return None


def _apply_cal(e: dict, cal: str, cfg: dict) -> None:
    if not isinstance(e, dict) or not e.get("date") or e.get("status") in ("unavailable", "incoherent"):
        return
    r = Q.real_calendar_freshness(date.fromisoformat(str(e["date"])[:10]), _today(), cal, cfg)
    e["status"] = r["status"] if e.get("status") != "degraded" else "degraded"
    e["calendar_status"] = r["status"]
    for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
        e.pop(k, None)
        if r.get(k):
            e[k] = r[k]


def _mk(name: str, ser: Series, label: str, freq: str, unit: str, cfg: dict, sid: str, cal: str, **extra) -> dict:
    e = entry(name, ser, label, freq, unit, cfg, sid, status="fresh" if ser else "unavailable", freshness_calendar=cal)
    _apply_cal(e, cal, cfg)
    e.update(extra)
    return e


def _approx(e: dict, formula: str, validation: str) -> dict:
    e["aproximada"] = True
    e["etiqueta_aproximacion"] = APROX
    if APROX not in e["label"]:
        e["label"] = "%s · %s" % (e["label"], APROX)
    e["formula"] = formula
    e["validacion"] = validation
    return e


def _mom_dir(e: Optional[dict], sign: int, flow: bool) -> Optional[str]:
    """dirección B de una referencia: flujo → signo del propio mes; stock → signo del último cambio mensual; × convención."""
    if not isinstance(e, dict) or e.get("value") is None:
        return None
    v = e.get("value") if flow else e.get("change_abs")
    if v is None:
        return None
    v = v * sign
    return "INYECTA" if v > 0 else "DRENA" if v < 0 else "ESTABLE"


def _majority(dirs: List[str]) -> Optional[str]:
    if not dirs:
        return None
    sc = sum(DIR_SCORE[d] for d in dirs)
    return "INYECTA" if sc > 0 else "DRENA" if sc < 0 else "ESTABLE"


def _mix(cfg: dict, blk: dict, a_dir: Optional[str], a_score: Optional[float], b_dir: Optional[str], b_cur: bool, b_score: Optional[float], flag: str,
         b_text: str, b_date: Optional[str], extra: Optional[dict] = None) -> None:
    sg = blk["signals"]
    state = confirm_state(a_dir or "NO SIGNAL", b_dir, not b_cur)
    mix = layer_mix(cfg["t557u"])
    bs = b_score if (b_cur and b_dir) else None
    if a_score is not None:
        sg["score"] = round(mix["A"] * a_score + mix["B"] * bs, 4) if bs is not None else a_score
    conf = sg.get("confidence", "alta")
    flags = [f for f in sg.get("flags", []) if f != flag]
    if state == "CONTRADICE":
        flags.append(flag)
        conf = _CONF_DOWN.get(conf, "baja")
    sg.update({"flags": flags, "confidence": conf, "b_confirmation": state,
               "mix": {"A": mix["A"], "B": mix["B"] if bs is not None else 0.0, "score_a": a_score, "score_b": bs, "b_current": b_cur, "a_direction": a_dir, "b_direction": b_dir}})
    blk["derived"]["b_confirmation"] = {"label": "Confirmación B (mensual · referencia)", "value": None, "state": state, "a_direction": a_dir, "b_direction": b_dir,
                                        "text": "%s: %s" % (b_text, {"CONFIRMA": "CONFIRMA la lectura A", "CONTRADICE": "CONTRADICE la lectura A",
                                                                     "SIN CONTRADICCIÓN": "SIN CONTRADICCIÓN con la lectura A (no es confirmación)"}.get(state, "SIN DATO NUEVO")),
                                        "flag": flag if state == "CONTRADICE" else None, "status": "fresh", "date": b_date,
                                        "regime_vote": bs is not None, "weight": mix["B"] if bs is not None else 0.0, **(extra or {})}


def fiscal_sigma_path(weekly: Series, k: float, min_weeks: int) -> List[dict]:
    """t561u (orden de Sander): umbral A fiscal = ±k·σ de la suma de 4 semanas del flujo fiscal implícito, con ventana EXPANSIVA
    sobre la era de datos disponible (sin mirar adelante: el umbral de la semana t usa solo las sumas hasta t). Con menos de
    `min_weeks` sumas no hay umbral (sin dirección)."""
    import statistics as _st
    s4 = S.rolling_sum(S.clean(weekly), 4)
    out, vals = [], []
    for d, v in s4:
        if v is None:
            continue
        vals.append(v)
        th = round(k * _st.pstdev(vals), 3) if len(vals) >= min_weeks else None
        out.append({"date": d, "sum4": v, "threshold": th, "n": len(vals),
                    "direction": None if th is None else ("INYECTA" if v > th else "DRENA" if v < -th else "ESTABLE")})
    return out


def fiscal_threshold(cfg: dict, weekly: Series) -> Optional[float]:
    fc = cfg["t557u"]["a_direction_cuts"]["fiscal"]
    if fc.get("method") != "sigma_expanding":
        return fc["threshold_m"]
    p = fiscal_sigma_path(weekly, float(fc["k_sigma"]), int(fc["min_weeks"]))
    return p[-1]["threshold"] if p else None


def banking_min_valid(cfg: dict) -> int:
    """t561u (orden de Sander): misma regla que el AUD: mayoría de las entradas válidas, mínimo floor(N/2) + 1 (N = entradas del bloque A)."""
    bc = cfg["t557u"]["a_direction_cuts"]["banking"]
    n = len(bc["inputs"])
    mv = n // 2 + 1
    assert int(bc["min_valid"]) == mv, "config banking.min_valid %s ≠ floor(N/2)+1 = %s" % (bc["min_valid"], mv)
    return mv


def china_context(cfg: dict, hist_dir: str) -> Optional[dict]:
    """t561u punto 1 · hueco 2: exportaciones de bienes a China (Stats NZ, mensual, provisional) como CONTEXTO sin voto.
    Valor = variación interanual de la suma de 3 meses (el comercio es estacional). Calendario real statsnz_omt_m1; retención
    como cualquier serie: si pasa su calendario, no se publica (queda en quality.json)."""
    from . import china_trade_nzd as CT
    spec = cfg["t557u"]["external_context"]["china_exports"]
    rows = [r for r in CT.read_hist(hist_dir) if r.get("three_month_yoy_pct") not in (None, "")]
    if not rows:
        return None
    last = rows[-1]
    y, m = int(last["date"][:4]), int(last["date"][5:7])
    me = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).isoformat()
    # t562u: fecha REAL de la próxima publicación = calendario oficial de Stats NZ (history/nzd/STATSNZ:omt_release_calendar.csv)
    cal = {c["month"]: c for c in CT.read_calendar(hist_dir)}.get(last["date"]) or {}
    nx = date.fromisoformat(cal["next_release"]) if cal.get("next_release") else None
    pb = date.fromisoformat(cal["published"]) if cal.get("published") else None
    r = Q.real_calendar_freshness(date.fromisoformat(me), _today(), "statsnz_omt_m1", cfg, next_publication=nx, published_real=pb)
    prev = rows[-2] if len(rows) > 1 else None
    dates = [(date(int(x["date"][:4]) + (int(x["date"][5:7]) == 12), int(x["date"][5:7]) % 12 + 1, 1) - timedelta(days=1)).isoformat() for x in rows]
    vals = [float(x["three_month_yoy_pct"]) for x in rows]
    return {"label": spec["label"], "label_en": spec["label_en"], "value": vals[-1], "unit": "%", "frequency": "monthly", "date": me,
            "month": last["date"][:7], "prev_value": float(prev["three_month_yoy_pct"]) if prev else None, "prev_date": dates[-2] if prev else None,
            "status": "reference" if r["status"] == "fresh" else "stale", "calendar_status": r["status"], "calendar": r["calendar"],
            "calendar_label": r["calendar_label"], "calendar_url": r["calendar_url"], "next_publication": r.get("next_publication"),
            "next_publication_source": r.get("next_publication_source"), "published": r.get("published"),
            "three_month_sum_m": float(last["three_month_sum"]), "three_month_sum_prev_year_m": float(last["three_month_sum_prev_year"]),
            "month_value_m": float(last["month_value"]), "source_id": "Stats NZ OMT Table 3 · CN", "source_url": last["source_url"],
            "formula": spec["formula"], "marca": "monthly · context", "provisional": True, "regime_vote": False, "vote": spec["vote"],
            "origin": spec["origin"], "context_only": True,
            "history": {"dates": dates[-36:], "values": vals[-36:]}, "sparkline": vals[-24:]}


def retire(cfg: dict, blocks: Dict[str, dict]) -> List[str]:
    out = []
    for bname, keys in cfg["t557u"]["retired"].items():
        if bname not in blocks or not isinstance(keys, dict):
            continue
        for k, why in keys.items():
            for c in ("series", "derived"):
                if k in (blocks[bname].get(c) or {}):
                    del blocks[bname][c][k]
                    out.append("%s.%s" % (bname, k))
            for hk in ("history", "history_daily"):
                rows = (blocks[bname].get(hk) or {}).get("rows")
                if isinstance(rows, dict):
                    rows.pop(k, None)
    return out


# monthly derived entries of the old engine that are neither an order reference nor a daily/weekly reading (they would be slow votes)
DROP_DERIVED = {"central_bank": ["lsap_runoff_12m", "reconciliation_settlement_cash", "proxy_vs_d10_error", "proxy_vs_d10_error_pct", "csa_daily_oia", "proxy_vs_csa_error",
                                 "residual_flow_band"],
                "fiscal": ["csa_mom", "govt_cash_influence", "net_issuance_month", "tender_load_ratio", "fiscal_regime", "fiscal_regime_score", "non_resident_share",
                           "bond_redeemed_market", "coupons_market_paid", "bond_redemptions_market_next_12m"],
                "banking": ["housing_yoy_pct", "business_agri_yoy_pct", "broad_money_yoy_pct", "private_credit_yoy_pct", "credit_impulse", "loan_to_core_funding", "cfr_headroom_pp"]}


def _ser_of(data: Dict[str, Series], sid: str) -> Series:
    return S.clean(data.get(sid, []))


def _tsy_residual(hist_dir: str) -> Series:
    p = os.path.join(hist_dir, "TSY:core_crown_residual_cash_ytd.csv")
    if not os.path.exists(p):
        return []
    ytd = {r[0]: float(r[1]) for r in csv.reader(open(p)) if r and r[0][:2] == "20" and r[1] not in ("", None)}
    return O.residual_cash_monthly(ytd)


# ═══════════════ 1 · banco central ═══════════════
def central_bank(cfg: dict, cb: dict, data: Dict[str, Series], L: dict, unit: str) -> None:
    E, D = cb["series"], cb["derived"]
    dec = cfg["t557u"]["decisions_t559u"]
    val = cfg["t557u"].get("validation") or {}
    for k in cfg["t557u"]["b_reading"]["central_bank"]["series"]:
        if k in E:
            E[k].update(REF)
    if "fx_swaps_daily" in E:
        E["fx_swaps_daily"]["label"] = "Actividad de swaps de divisas del RBNZ (bruto, D12 «Total FX Swaps»)"
        E["fx_swaps_daily"]["equivalence_note"] = "actividad bruta: no es el libro de swaps de D10 ni su efecto neto (orden t557u 2.7); no sustituye a d10_net_fx_swaps"
    # 2.2 libro OMO: central_bank.omo_outstanding (D3:rr_omo_outstanding) ya es exactamente el libro (comprobado frente a la suma por operación)
    book = L["omo_book"]
    if "omo_outstanding" in E:
        E["omo_outstanding"]["label"] = "Libro de repos inversos de OMO (adjudicado vivo, D3 por operación)"
        E["omo_outstanding"]["omo_book_check"] = {"same_as_d3_operation_sum": True, "last_book": book[-1] if book else None}
        E["omo_outstanding"]["facilities"] = {"ORRF": (E.get("orrf_usage_daily") or {}).get("value"), "BLF": (E.get("blf_usage_daily") or {}).get("value"),
                                              "TLF": "0 desde el 2026-07-29 (programa cerrado; D12 «Term Lending Facility»)", "FLP": "cerrado (D12 «Funding for Lending Programme», sin saldo)",
                                              "note": "no es el «reverse repo» de R1 (perímetro mayor: en oct-2026 15.409 frente a 11.134)"}
    net = [(d, v) for d, v in L["omo_net"] if d >= "2024-01-01"]
    D["omo_net_effect_daily"] = _mk("omo_net_effect_daily", net, "Efecto neto diario de los repos de OMO (Δ libro; + inyecta)", "daily", unit, cfg, "D3 (by operation)", "rbnz_daily_t1",
                                    validacion=val.get("2.2"))
    n5 = S.rolling_sum(net, 5)
    D["omo_net_effect_5d"] = _mk("omo_net_effect_5d", n5, "Efecto neto de los repos de OMO, suma 5 sesiones", "daily", unit, cfg, "D3 (by operation)", "rbnz_daily_t1")
    mb = [(d, v) for d, v in L["monetary_base_approx"] if d >= "2024-01-01"]
    e = _mk("monetary_base_approx", mb, "Base monetaria diaria", "daily", unit, cfg, "D12 settlement cash + R3 currency", "rbnz_daily_t1",
            components={"settlement_cash": (E.get("settlement_cash_daily") or {}).get("value"), "currency_r3": L["cic_used"]},
            seasonal_warning="En diciembre y enero el error sube (efectivo estacional): el efectivo es el del último R3 publicado")
    D["monetary_base_approx"] = _approx(e, "settlement cash de D12 del día + efectivo en circulación del último R3 publicado (2.3)", val.get("2.3", ""))
    # 2.1 ventas LSAP a la NZDM (no drenan) y ventas LGFA (drenan, t559u 3) — eventos por fecha de liquidación
    sn = L["lsap_sales_nzdm"]
    ser = sorted((s, f) for d, s, b, f in sn)
    D["lsap_sales_nzdm"] = _mk("lsap_sales_nzdm", ser, "Ventas LSAP del RBNZ a la NZDM (por liquidación) · QT a NZDM: no drena reservas ESAS", "event", unit, cfg, "D3 «LSAP bond sales - NZGBs»",
                               "nzdm_event", drains_esas=False, etiqueta="QT a NZDM: no drena reservas ESAS",
                               events=[{"operacion": d, "liquidacion": s, "bono": b, "nominal": f} for d, s, b, f in sn[-6:]],
                               note="la venta va del RBNZ a la oficina de deuda: no se suma como drenaje en ninguna capa (línea LSAP de D10 ≈ 0)")
    sl = L["lsap_sales_lgfa"]
    D["lsap_sales_lgfa"] = _mk("lsap_sales_lgfa", sorted((s, f) for d, s, b, f in sl), "Ventas de bonos LGFA del RBNZ (por liquidación) · drenan ESAS", "event", unit, cfg,
                               "D3 «LSAP bond sales - LGFAs»", "nzdm_event", drains_esas=True,
                               events=[{"operacion": d, "liquidacion": s, "bono": b, "nominal": f} for d, s, b, f in sl[-6:]], origin=dec["lgfa_sales_drain_esas"]["origin"])
    # 2.4 nominal LSAP reconstruido: referencia B (no activo)
    lr = L["lsap_nominal_reconstructed"]
    e = _mk("lsap_nominal_reconstructed", lr, "Nominal LSAP reconstruido (D3 compras − ventas por línea)", "monthly", unit, cfg, "D3 LSAP - NZGBs + ventas", "rbnz_daily_t1", **REF)
    e["status"], e["calendar_status"] = ("reference", "reference") if lr else ("unavailable", None)
    e["note"] = dec["lsap_reconstructed_active"]["origin"]
    e["vota_como"] = "referencia B (0,15)"
    E["lsap_nominal_reconstructed"] = _approx(e, "por línea no vencida: compras liquidadas − ventas liquidadas (nominal, no valor razonable)", val.get("2.4", ""))
    E["lsap_nominal_reconstructed"]["label"] = "Nominal LSAP reconstruido (no valor razonable) · %s" % APROX
    # fases del balance (t556u)
    ph = cfg["blocks"]["central_bank"]["phases"]
    win = {w["phase"]: w for w in ph["windows"]}
    asof = book[-1][0] if book else _today().isoformat()
    ref4 = (date.fromisoformat(asof) - timedelta(days=28)).isoformat()
    prevb = [v for d, v in book if d <= ref4]
    omo4 = round(book[-1][1] - prevb[-1], 1) if book and prevb else None
    lsap4 = sum(f for d, s, b, f in sn if ref4 < s <= asof)
    if win["QE"]["from"] <= asof <= win["QE"]["to"]:
        p = "QE"
    elif asof >= win["REPOSICION"]["from"] and omo4 is not None and omo4 > 0:
        p = "REPOSICION"
    elif asof >= win["QT"]["from"] and lsap4 > 0:
        p = "QT"
    else:
        p = "ESTABLE"
    from .narrative import PHASE_ES
    D["balance_sheet_phase"] = {"label": "Fase del balance del RBNZ (por el activo que crece)", "value": None, "phase": p, "phase_es": PHASE_ES.get(p, p), "status": "fresh",
                                "date": asof, "omo_book_change_4w": omo4, "lsap_sales_nzdm_4w": lsap4,
                                "origin": win.get(p, win["ESTABLE"])["origin"], "rule": ph["rule"]}
    # A + B
    br = cfg["t557u"]["b_reading"]["central_bank"]["series"]
    dirs, per, cur_all = [], {}, True
    for k, sign in br.items():
        if k == "lsap_nominal_reconstructed":
            ee = E.get(k)
        else:
            ee = E.get(k)
        dd = _mom_dir(ee, sign, flow=k.startswith("d10_"))
        if dd is None:
            continue
        c = _cur(ee) or (ee or {}).get("status") == "reference"
        per[k] = {"direction": dd, "date": ee.get("date"), "current": c}
        if c:
            dirs.append(dd)
        cur_all = cur_all and c
    b_dir = _majority(dirs)
    sg = cb["signals"]
    sa = sg.get("score")
    cut = cfg["t557u"]["a_direction_cuts"]["central_bank"]
    a_dir = None if sa is None else ("INYECTA" if sa >= cut["injection_at_least"] else "DRENA" if sa <= cut["drain_at_most"] else "ESTABLE")
    b_date = max([v["date"] for v in per.values() if v.get("date")] or [None])
    _mix(cfg, cb, a_dir, sa, b_dir, bool(dirs), DIR_SCORE.get(b_dir) if b_dir else None, "BANCO_CENTRAL_DIVERGENTE",
         "balance y flujos mensuales del RBNZ (R1/R3/D10, %s)" % month_es(b_date), b_date, extra={"per_series": per})


# ═══════════════ 2 · Tesoro / fiscal ═══════════════
def fiscal(cfg: dict, fi: dict, data: Dict[str, Series], L: dict, unit: str, upcoming: List[dict], hist_dir: str) -> None:
    E, D = fi["series"], fi["derived"]
    val = cfg["t557u"].get("validation") or {}
    dec = cfg["t557u"]["decisions_t559u"]
    last = L["last_day"]
    for k in ("govt_cash_influence_month", "bond_maturities_month", "nzgb_outstanding", "crown_settlement_account", "nzgb_non_resident_holdings",
              "treasury_residual_cash", "nzdm_ecp_on_issue", "kauri_holdings"):
        if k in E:
            E[k].update(REF)
    # treasury residual cash (The Treasury, interim financial statements) — real parser (punto 0.2)
    trc = _tsy_residual(hist_dir)
    E["treasury_residual_cash"] = _mk("treasury_residual_cash", trc, "Residual cash del núcleo de la Corona (mes; Treasury, estados financieros mensuales)", "monthly", unit, cfg,
                                      "TSY:FI Residual Cash", "treasury_ifs_m2", **REF)
    E["treasury_residual_cash"]["source_url"] = O.TREASURY_FSG_PAGE
    # 3.1 flujo fiscal implícito · semanal
    rw = [(d, v) for d, v in L["residual_weekly"] if d >= "2024-01-01"]
    voting = [(d, v) for d, v in L["residual_voting_weeks"] if d >= "2024-01-01"]
    formula = ("ΔESAS − Δlibro OMO − (− emisión de bonos y letras + vencimientos de bonos de mercado y letras) "
               "− efecto de ventas LGFA del RBNZ − recompras del RBNZ, por fecha de liquidación")
    formula_en = ("ΔESAS − ΔOMO book − (− bond and bill issuance + market bond and bill maturities) "
                  "− RBNZ LGFA sales cash effect − RBNZ repurchases, by settlement date")
    e = _mk("govt_cash_influence_residual", rw, "Flujo fiscal implícito semanal (+ inyecta / − drena)",
            "weekly", unit, cfg, "D12 + D3 + NZDM",
            "rbnz_daily_t1" if rw and L["residual_weeks"][-1]["partial_week"] else "nzd_fiscal_week", formula_en=formula_en)
    D["govt_cash_influence_residual"] = _approx(e, formula, val.get("3.1", ""))
    e["label_en"] = "Weekly implied fiscal flow (+ injects / − drains) · approximation"
    e["etiqueta"] = "flujo fiscal implícito · aproximación"
    if rw:
        week = L["residual_weeks"][-1]
        e.update({key: week[key] for key in ("partial_week", "sessions", "sessions_expected", "votes")})
        e["week_partial"] = e["partial_week"]
        if e["partial_week"]:
            n, total = e["sessions"], e["sessions_expected"]
            e["week_label"] = f"semana incompleta · {n} de {total} sesiones · no vota"
            e["week_label_en"] = f"partial week · {n} of {total} sessions · does not vote"
        else:
            e["week_label"] = f"semana completa · {e['sessions']} sesiones"
            e["week_label_en"] = f"complete week · {e['sessions']} sessions"
    for n in (4, 13):
        key = f"govt_cash_influence_residual_{n}w"
        roll = S.rolling_sum(voting, n)
        e = _mk(key, roll, f"Flujo fiscal implícito, suma de {n} semanas completas", "weekly", unit, cfg,
                "weekly 3.1 sum", "nzd_fiscal_week",
                label_en=f"Implied fiscal flow, {n} complete weeks · approximation",
                formula_en=f"Sum of {n} complete weeks of series 3.1")
        D[key] = _approx(e, f"suma de {n} semanas completas de la serie 3.1", val.get("3.1", ""))
    # 3.2 emisión de bonos semanal
    bi = O.weekly_sum({d: v for d, v in L["bonds_issued_daily"] if d >= "2024-01-01"}, last)
    e = _mk("bonds_issued_weekly", bi, "Emisión de bonos semanal (subastas + sindicaciones, por liquidación)", "weekly", unit, cfg, "NZDM tender history + syndication", "rbnz_daily_t1",
            excludes_non_market=True, non_market_origin=dec["bonds_issued_include_non_market"]["origin"])
    D["bonds_issued_weekly"] = _approx(e, "subastas aceptadas (nominales + indexados, T+3) + sindicaciones, por fecha de liquidación; sin emisión fuera de mercado (t559u 5)", val.get("3.2", ""))
    ahead = [(d, v) for d, v in L["bonds_issued_daily"] if d > last]
    D["bonds_issued_weekly"]["settling_ahead"] = [{"fecha": d, "importe": v} for d, v in ahead[:4]]
    # 3.3 letras
    ti = O.weekly_sum({d: v for d, v in L["tbills_issued_daily"] if d >= "2024-01-01"}, last)
    D["tbills_issued_weekly"] = _approx(_mk("tbills_issued_weekly", ti, "Emisión de letras semanal (efectivo de liquidación, T+1)", "weekly", unit, cfg, "NZDM tender history", "rbnz_daily_t1"),
                                        "Σ nominal adjudicado ÷ (1 + rendimiento medio/100 × días/365), días = vencimiento − liquidación", val.get("3.3", ""))
    tm_future = [(d, v) for d, v in L["tbills_maturing"] if d > last]
    tm_past = [(d, v) for d, v in L["tbills_maturing"] if "2024-01-01" <= d <= last]
    e = _mk("tbills_maturing", tm_past, "Vencimientos de letras (calendario exacto, todas las reaperturas)", "event", unit, cfg, "NZDM tender history", "nzdm_event",
            next_4w=round(sum(v for d, v in tm_future if d <= (date.fromisoformat(last) + timedelta(days=28)).isoformat()), 1),
            calendar_ahead=[{"fecha": d, "nominal": v} for d, v in tm_future[:8]])
    e["validacion"] = val.get("3.3m", "")
    D["tbills_maturing"] = e
    tn = [(d, v) for d, v in L["tbill_net_daily"] if d >= "2024-01-01"]
    D["tbill_net_contribution_daily"] = _mk("tbill_net_contribution_daily", tn, "Contribución neta de las letras a las reservas (vencimientos − emisión), diaria", "daily", unit, cfg,
                                            "3.3", "nzdm_event")
    D["tbill_net_contribution_weekly"] = _mk("tbill_net_contribution_weekly", O.weekly_sum(dict(tn), last), "Contribución neta de las letras a las reservas, semanal", "weekly", unit, cfg,
                                             "3.3", "rbnz_daily_t1")
    # 3.4 calendario de vencimientos de bonos (resta LSAP del RBNZ, t559u 1)
    mats = L["bond_maturities"]
    past = [(r["pay"], r["amount"]) for r in mats if "2024-01-01" <= r["pay"] <= last]
    fut = [r for r in mats if r["pay"] > last]
    e = _mk("bond_maturities_calendar", past, "Vencimientos de bonos de mercado (sin la parte del RBNZ)", "event", unit, cfg, "NZDM bonds on issue + D3", "nzdm_event",
            calendar_ahead=[{"vencimiento": r["maturity"], "pago": r["pay"], "mercado_fin_mes_previo": r["market_prev_month_end"], "recompras": r["repurchases_after"],
                             "tenencia_rbnz": r["rbnz_lsap"], "importe_que_inyecta": r["amount"]} for r in fut[:4]],
            subtract_lsap=dec["bond_maturities_subtract_lsap"]["value"], origin=dec["bond_maturities_subtract_lsap"]["origin"])
    e["validacion"] = val.get("3.4", "")
    D["bond_maturities_calendar"] = e
    # 3.5 calendario de subastas (oferta prevista)
    up = sorted([u for u in upcoming or [] if u.get("tender")], key=lambda u: u["tender"])
    D["tender_schedule_weekly"] = {"label": "Subastas anunciadas (oferta prevista, no adjudicación)", "value": round(sum(u.get("volume") or 0 for u in up), 1) if up else None, "unit": unit,
                                   "status": "fresh" if up else "unavailable", "date": min(u["announcement"] for u in up) if up else None, "frequency": "weekly",
                                   "etiqueta": "oferta prevista", "items": [{"tipo": u["kind"], "subasta": u["tender"], "liquidacion": u.get("settlement"), "volumen": u.get("volume"),
                                                                              "numero": u.get("number")} for u in up],
                                   "calendar_label": cfg["t557u"]["publication_clock"]["nzdm_upcoming"]}
    # 3.6 NZGB nominales en circulación semanal
    nw = [(d, v) for d, v in L["nzgb_outstanding_weekly"] if d >= "2024-01-01"]
    D["nzgb_outstanding_weekly"] = _approx(_mk("nzgb_outstanding_weekly", nw, "NZGB nominales en circulación, semanal", "weekly", unit, cfg, "NZDM on issue + 3.2 + 3.4", "rbnz_daily_t1",
                                               anchor=L.get("onissue_last_snapshot")),
                                           "último fin de mes del fichero on-issue (nominales) + emisión 3.2 − vencimientos − recompras", val.get("3.6", ""))
    D["nzgb_outstanding_weekly"]["origin"] = cfg["t557u"]["decisiones_t561u"]["nzgb_outstanding_weekly_active"]["origin"]
    # A + B
    th = fiscal_threshold(cfg, L["residual_voting_weeks"])  # t561u: ±0,5 σ expansiva (config a_direction_cuts.fiscal)
    s4 = D["govt_cash_influence_residual_4w"]
    v4 = s4.get("value")
    a_dir = None if (v4 is None or th is None or not _cur(s4)) else ("INYECTA" if v4 > th else "DRENA" if v4 < -th else "ESTABLE")
    a_score = None if a_dir is None else 0.5 * DIR_SCORE[a_dir]
    s4["a_threshold_m"] = th
    s4["a_threshold_method"] = cfg["t557u"]["a_direction_cuts"]["fiscal"].get("method")
    br = cfg["t557u"]["b_reading"]["fiscal"]["series"]
    dirs, per = [], {}
    for k, sign in br.items():
        ee = E.get(k)
        dd = _mom_dir(ee, sign, flow=k in ("govt_cash_influence_month", "bond_maturities_month", "treasury_residual_cash"))
        if dd is None:
            continue
        c = _cur(ee)
        per[k] = {"direction": dd, "date": ee.get("date"), "current": c}
        if c:
            dirs.append(dd)
    b_dir = _majority(dirs)
    sg = fi["signals"]
    sg["label"] = {"INYECTA": "INJECTION", "DRENA": "DRAIN", "ESTABLE": "NEUTRAL"}.get(a_dir, "NO DATA")
    sg["traffic_light"] = {"INYECTA": "GREEN", "DRENA": "RED", "ESTABLE": "YELLOW"}.get(a_dir, "NONE")
    sg["detail"] = "flujo fiscal implícito 4 semanas %s m (umbral ±%s) · semana %s m" % (v4, round(th, 1) if th is not None else "—", (D["govt_cash_influence_residual"] or {}).get("value"))
    b_date = max([v["date"] for v in per.values() if v.get("date")] or [None])
    _mix(cfg, fi, a_dir, a_score, b_dir, bool(dirs), 0.5 * DIR_SCORE[b_dir] if b_dir else None, "FISCAL_DIVERGENTE",
         "referencias fiscales mensuales (D10, R3, D30, Treasury, %s)" % month_es(b_date), b_date, extra={"per_series": per})
    sg["alerts"] = [a for a in sg.get("alerts", []) if a.get("metric") not in ("fiscal_regime", "net_issuance_month", "tender_load_ratio")]
    sg["alerts"].insert(0, {"metric": "govt_cash_influence_residual_4w", "level": "NO DATA" if a_dir is None else ("SAFE" if a_dir == "ESTABLE" else "WATCH"), "direction": a_dir, "value": v4, "threshold": {"WATCH_high": th, "WATCH_low": -th}, "status": s4.get("status"),
                            "action_hint": "flujo fiscal implícito (aproximación), suma 4 semanas"})


# ═══════════════ 3 · transmisión bancaria ═══════════════
def banking(cfg: dict, bk: dict, rates: dict, data: Dict[str, Series], L: dict) -> None:
    E = bk["series"]
    val = cfg["t557u"].get("validation") or {}
    # t563u (orden de Sander, 6-dic-2026): cada serie lleva su etiqueta inglesa en la fuente (label_en), no a mano en el JSON
    extra_ids = {"mismatch_ratio_1w": ("L1:LIQ.MBA3.M11ZZZZR4", "Ratio de desajuste a 1 semana (%) · L1", "%", "1-week mismatch ratio (%) · L1"),
                 "deposits_by_sector_total": ("S40:BSCA.MAC1L1.A", "Depósitos bancarios totales (bruto) · S40", cfg["units"]["balance_sheet"],
                                              "Total bank deposits (gross) · S40"),
                 "mortgage_rate_2y_special": ("B21:INRL.MAL2.D2", "Hipoteca especial nueva a 2 años (media fin de mes) · B21", "%",
                                              "New 2-year special mortgage rate (month-end average) · B21")}
    for k, (sid, lab, u, lab_en) in extra_ids.items():
        E[k] = _mk(k, _ser_of(data, sid), lab, "monthly", u, cfg, sid, "rbnz_monthly_m1", label_en=lab_en)
    for k in list(E):
        if isinstance(E[k], dict):
            sid = E[k].get("source_id")
            if sid and _cal_for(sid):
                _apply_cal(E[k], _cal_for(sid), cfg)
            E[k].update(REF)
    if "private_sector_credit" in E:
        E["private_sector_credit"]["label"] = "Crédito al sector privado (C50 «D. Private sector credit», MCA.MDC.PSC)"
    # bloque A
    mort = [(d, v) for d, v in L["mortgage_2y_approx"] if d >= "2024-01-01"]
    mg = L["mortgage_margin"]
    m_last = mg.get(mort[-1][0][:7]) if mort else None
    swap = (rates.get("series") or {}).get("swap_2y")
    e = _mk("mortgage_2y_approx", mort, "Hipoteca especial 2 años diaria (swap 2A + margen B21)", "daily", "%", cfg, "B2 INM.DS02.NZZC + B21 margin", "rbnz_daily_t1",
            margin_pp=m_last, margin_month=mort[-1][0][:7] if mort else None)
    # hereda el calendario del swap diario (el margen es una media de meses pasados de B21: no caduca con el swap del día)
    inherit_calendar(e, [swap], ["rates.swap_2y"])
    e["margin_source"] = {"b21_last": (E.get("mortgage_rate_2y_special") or {}).get("date"), "months": 12}
    D = {"mortgage_2y_approx": _approx(e, "swap 2A del día (B2 INM.DS02.NZZC) + media de (B21 2A − media mensual del swap 2A) de los 12 meses anteriores; margen recalculado con cada B21",
                                       val.get("5", ""))}
    bb = (rates.get("derived") or {}).get("bank_bill_90d_minus_ocr_bps")
    araw = {"mortgage_2y_approx": mort,
            "bkbm90_minus_ocr": [(d, v / 100.0) for d, v in S.clean(((rates.get("history_daily") or {}).get("rows") or {}).get("bank_bill_90d_minus_ocr_bps") or [])]}
    if not araw["bkbm90_minus_ocr"]:
        b90, ocr = _ser_of(data, "B2:INM.DB03.NZZV"), dict(_ser_of(data, "B2:INM.DP1.N"))
        araw["bkbm90_minus_ocr"] = [(d, round(v - ocr[d], 4)) for d, v in b90 if d in ocr]
    ok_a = [k for k, ee in (("mortgage_2y_approx", D["mortgage_2y_approx"]), ("bkbm90_minus_ocr", bb)) if _cur(ee)]
    import copy
    from . import blocks as B
    saved = copy.deepcopy(B.TRANSMISSION_PRICE_RULE)
    B.TRANSMISSION_PRICE_RULE["min_valid"] = banking_min_valid(cfg)
    try:
        pdir = price_direction(araw, ok_a)
    finally:
        B.TRANSMISSION_PRICE_RULE.clear()
        B.TRANSMISSION_PRICE_RULE.update(saved)
    tl, score = TRANSMISSION_PRICE_RULE["map"].get(pdir["direction"], ("NONE", 0.0))
    # bloque B: volumen
    vb = cfg["t557u"]["b_reading"]["banking"]
    per, cnt = {}, {"ACELERA": 0, "FRENA": 0, "ESTABLE": 0}
    m = vb["prev_months"]
    for k in vb["series"]:
        from . import blocks_nzd as BN
        sid = BN.MAP_BK.get(k) or (extra_ids.get(k) or (None,))[0] or (E.get(k) or {}).get("source_id")
        g = [(d, v) for d, v in S.pct_change_series(_ser_of(data, sid)) if v is not None] if sid else []
        if len(g) < m + 1:
            continue
        lastv, prev = g[-1][1], sum(v for _, v in g[-m - 1:-1]) / m
        st = "ACELERA" if lastv > prev else "FRENA" if lastv < prev else "ESTABLE"
        per[k] = {"date": g[-1][0], "mom_pct": round(lastv, 4), "prev3_mean": round(prev, 4), "reading": st, "current": _cur(E.get(k))}
        cnt[st] += 1
    vdir = None if len(per) < vb["min_valid"] else ("ACELERA" if cnt["ACELERA"] > cnt["FRENA"] + cnt["ESTABLE"] else "FRENA" if cnt["FRENA"] > cnt["ACELERA"] + cnt["ESTABLE"] else "ESTABLE")
    b_cur = bool(per) and all(v["current"] for v in per.values())
    state = confirm_state(pdir["direction"], vdir, not b_cur)
    mix = layer_mix(cfg["t557u"])
    b_score = {"ACELERA": 1.0, "FRENA": -1.0, "ESTABLE": 0.0}.get(vdir) if (b_cur and vdir) else None
    sa = score if tl != "NONE" else None
    fs = round(mix["A"] * sa + mix["B"] * b_score, 4) if (sa is not None and b_score is not None) else sa
    conf = "alta" if pdir["valid"] == 2 else "media" if pdir["valid"] >= 1 else "baja"
    flags = []
    if state == "CONTRADICE":
        flags.append("TRANSMISION_DIVERGENTE")
        conf = _CONF_DOWN[conf]
    ref_d = max([v["date"] for v in per.values()] or [None])
    from .blocks import confirm_text
    D["transmission_signal"] = {"label": "Transmisión por precio (bloque A)", "value": None, "signal": "NO SIGNAL" if tl == "NONE" else tl, "price_direction": pdir["direction"],
                                "status": "fresh" if pdir["valid"] else "unavailable", "date": max([v["date"] for v in pdir["per_series"].values()] or [None]),
                                "rule": cfg["t557u"]["a_direction_cuts"]["banking"]["rule"], "valid_series": pdir["valid"], "per_series": pdir["per_series"], "score_a": sa}
    D["volume_confirmation"] = {"label": "Confirmación de volumen (bloque B, mensual · referencia)", "value": None, "state": state, "volume_direction": vdir, "price_direction": pdir["direction"],
                                "ref_month": ref_d[:7] if ref_d else None, "text": "crédito, dinero y depósitos (referencia mensual de %s): %s" % (month_es(ref_d), confirm_text(state)),
                                "flag": "TRANSMISION_DIVERGENTE" if flags else None, "status": "fresh" if per else "unavailable", "date": ref_d, "per_series": per, "counts": cnt,
                                "regime_vote": b_score is not None, "weight": mix["B"] if b_score is not None else 0.0, "score_b": b_score, "volume_series": vb["series"],
                                "context_only": vb["context_only"]}
    bk["derived"] = D
    sg = bk["signals"]
    sg.update({"traffic_light": tl if tl != "NONE" else "NONE", "score": fs, "label": tl if tl != "NONE" else "NO DATA", "flags": flags, "confidence": conf,
               "b_confirmation": state, "mix": {"A": mix["A"], "B": mix["B"] if b_score is not None else 0.0, "score_a": sa, "score_b": b_score, "b_current": b_cur},
               "detail": "hipoteca 2A aprox %s %% · BKBM90 − OCR %s pb · %s · volumen %s" % (D["mortgage_2y_approx"].get("value"), (bb or {}).get("value"), pdir["direction"], state)})
    sg["alerts"] = [{"metric": "transmission_signal", "level": {"ENDURECE": "WATCH", "RELAJA": "SAFE", "ESTABLE": "SAFE"}.get(pdir["direction"], "NO DATA"), "direction": pdir["direction"],
                     "value": None, "threshold": {"WATCH": "price direction TIGHTENS (28-day change, majority of 2)"}, "status": "fresh",
                     "action_hint": "transmisión por precio (hipoteca 2A aprox + BKBM90 − OCR)"},
                    {"metric": "volume_confirmation", "level": "WATCH" if state == "CONTRADICE" else "SAFE" if state in ("CONFIRMA", "SIN CONTRADICCIÓN") else "NO DATA", "state": state,
                     "value": None, "threshold": {"WATCH": "B CONTRADICTS (TRANSMISSION_DIVERGENT)"}, "status": "fresh", "action_hint": "referencia B: TRANSMISION_DIVERGENTE si CONTRADICE"}]
    a_date = D["transmission_signal"].get("date")
    if a_date:
        bk["as_of"] = a_date


# ═══════════════ 4 · tipos ═══════════════
def rates(cfg: dict, rt: dict, data: Dict[str, Series], L: dict, hist_dir: str, root: str, orrf: Series, omo_ops: List[tuple]) -> List[dict]:
    spec = cfg["blocks"]["rates"]["funding_stress"]
    on, ocr = _ser_of(data, "B2:INM.DN.NZK"), _ser_of(data, "B2:INM.DP1.N")
    grid = [d for d, _ in ocr]
    adhoc = FN.adhoc_omo_dates(omo_ops, spec["era_start"])
    rows = FN.path(spec, on, ocr, grid, orrf, adhoc)
    hl = int(((cfg.get("charts") or {}).get("history_len") or {}).get("daily", 120))
    ent = FN.entry(spec, rows, hl)
    ent["adhoc_omo_dates"] = adhoc[-5:]
    inherit_calendar(ent, [(rt.get("series") or {}).get("ocr")], ["ocr"]) if ent.get("status") == "fresh" else None
    rt["derived"]["funding_stress_5d"] = ent
    try:
        FN.validation_csv(os.path.join(root, spec["validation_csv"]), rows)
    except Exception:  # noqa
        pass
    # OCR coherence (ODR = OCR, ORRF = OCR + 50)
    oc = cfg["blocks"]["rates"]["ocr_coherence"]
    for k, sid in (("odr", "B2:INM.DD1.N"), ("orrf_rate", "B2:INM.DD2.N")):
        e = (rt.get("series") or {}).get(k)
        if not isinstance(e, dict):
            continue
        coh = target_coherence(oc[k], _ser_of(data, sid), ocr)
        if coh:
            e["coherence"] = coh
            if not coh["ok"]:
                e["status"] = "incoherent"
    # A: tipos diarios (sin B). FRICCIÓN de la tensión de financiación activa friction_confirmed
    sg = rt["signals"]
    fl = [f for f in sg.get("flags", []) if f not in ("FUNDING_FRICTION", "FUNDING_STRESS", "ERA_THIN")]
    if ent.get("level") == "WATCH":
        fl.append("FUNDING_FRICTION")
    if ent.get("level") == "STRESS":
        fl.append("FUNDING_STRESS")
    if ent.get("era_thin"):
        fl.append("ERA_THIN")
    sg["flags"] = fl
    sg["funding_stress"] = {"level": ent.get("level"), "nivel": ent.get("nivel"), "value": ent.get("value"), "date": ent.get("date"), "era_thin": ent.get("era_thin")}
    sg.setdefault("alerts", []).insert(0, {"metric": "funding_stress_5d", "level": ent.get("level"), "nivel": ent.get("nivel"), "value": ent.get("value"),
                                           "threshold": (ent.get("thresholds") or {}).get("levels"), "status": ent.get("status"),
                                           "action_hint": "overnight − OCR, media de 5 observaciones en ≤ 10 días hábiles: > p80 y > 0 fricción · ESTRÉS con p97 + persistencia + ≥ +10 pb (nunca con era_thin)"})
    fc = (rt.get("derived") or {}).get("friction_confirmed")
    if isinstance(fc, dict):
        fc["funding_stress_level"] = ent.get("level")
    return rows


# ═══════════════ calendarios de todas las series ═══════════════
def apply_calendars(cfg: dict, blocks: Dict[str, dict]) -> None:
    for bname, blk in blocks.items():
        for k, e in list((blk.get("series") or {}).items()):
            if not isinstance(e, dict) or e.get("status") == "reference":
                continue
            cal = _cal_for(e.get("source_id"))
            if cal:
                _apply_cal(e, cal, cfg)
    cb, rt = blocks.get("central_bank") or {}, blocks.get("rates") or {}
    anchors = {"D12": (cb.get("series") or {}).get("settlement_cash_daily"), "B2": (rt.get("series") or {}).get("ocr"), "ON": (rt.get("series") or {}).get("overnight_interbank")}
    for bname, blk in blocks.items():
        for k, e in list((blk.get("derived") or {}).items()):
            if not isinstance(e, dict) or e.get("calendar") or e.get("status") in ("unavailable", "reference") or e.get("frequency") not in ("daily", "weekly"):
                continue
            if bname == "rates":
                src = "ON" if "overnight" in k or k in ("band_position",) else "B2"
            elif bname == "central_bank":
                src = "D12"
            else:
                continue
            if anchors.get(src):
                inherit_calendar(e, [anchors[src]], [src])


def drop_pending(blocks: Dict[str, dict]) -> None:
    for blk in blocks.values():
        for c in ("series", "derived"):
            cont = blk.get(c) or {}
            for k in list(cont):
                e = cont[k]
                if isinstance(e, dict) and e.get("status") == "unavailable" and e.get("value") is None and not e.get("date"):
                    del cont[k]


def finalize(cfg: dict, blocks: Dict[str, dict], data: Dict[str, Series], hist_dir: str, raw_dir: str, root: str, tender_rows: List[dict], upcoming: List[dict]) -> dict:
    """→ resumen para el oplog (retiradas, errores)."""
    if not cfg.get("t557u") or not raw_dir or not os.path.exists(os.path.join(raw_dir, "D12.xlsx")):
        return {"skipped": True}
    dec = cfg["t557u"]["decisions_t559u"]
    L = O.live(raw_dir, hist_dir, tender_rows, {"bond_maturities_subtract_lsap": dec["bond_maturities_subtract_lsap"]["value"],
                                                "bonds_issued_include_non_market": dec["bonds_issued_include_non_market"]["value"]}, cfg)
    unit = cfg["units"]["balance_sheet"]
    gone = retire(cfg, blocks)
    for bname, keys in DROP_DERIVED.items():
        for k in keys:
            (blocks.get(bname) or {}).get("derived", {}).pop(k, None)
    hist = {}
    for k, ser in (("omo_book_outstanding", L["omo_book"]), ("monetary_base_approx_daily", L["monetary_base_approx"]), ("govt_cash_influence_residual_weekly", L["residual_weekly"]),
                   ("bonds_issued_weekly", O.weekly_sum(dict(L["bonds_issued_daily"]), L["last_day"])), ("nzgb_outstanding_weekly", L["nzgb_outstanding_weekly"]),
                   ("mortgage_2y_approx_daily", L["mortgage_2y_approx"])):
        if ser:
            hist["t557u_%s" % k] = ser
    apply_calendars(cfg, blocks)
    central_bank(cfg, blocks["central_bank"], data, L, unit)
    fiscal(cfg, blocks["fiscal"], data, L, unit, upcoming, hist_dir)
    rows = rates(cfg, blocks["rates"], data, L, hist_dir, root, _ser_of(data, "D12:overnight_reverse_repo"), O.Raw(raw_dir).omo_ops())
    banking(cfg, blocks["banking"], blocks["rates"], data, L)
    drop_pending(blocks)
    cx = china_context(cfg, hist_dir)  # t561u: capa externa · CONTEXTO sin voto; si pasa su calendario la retiene publish_clean (quality.json)
    if cx:
        blocks["rates"].setdefault("derived", {})["china_exports_3m_yoy"] = cx
    return {"retired": gone, "china_context": bool(cx), "errors": L["errors"], "funding_rows": len(rows), "last_day": L["last_day"], "history": hist}
