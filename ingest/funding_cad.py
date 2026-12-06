"""t519u (orden de Sander 6-dic-2026) · CAD · FUNDING STRESS medido contra el OBJETIVO, con la era actual y por significado.

Medida: CORRA (AVG.INTWO) − objetivo (V39079) en pb, en fechas comunes; 0 = el Banco cumple su objetivo. El diferencial frente al
depósito (overnight_minus_deposit_bps) queda como contexto: cambió de base el 30-ene-2025 (depósito = objetivo − 5 pb).
Media de 5 días hábiles (cinco observaciones de CORRA seguidas, todas dentro de la era) para que un fin de mes aislado no dispare.
Era: desde config rates.funding_stress.era_start (30-ene-2025, banda actual). Percentiles (interpolación lineal, la misma de
series.percentile_value) sólo con la media de 5 días de la era hasta el día anterior (sin mirar adelante), mínimo min_n.

Niveles (vocabulario interno del motor → etiqueta):
  SAFE   NORMAL          media5 ≤ p80
  WATCH  FRICCIÓN        media5 > p80                           («FLOOR FRICTION», amarillo)
  STRESS ESTRÉS          media5 > p97 Y persistencia pese a la intervención del Banco:
                         (OR o ampliación de los repos a plazo en esos 5 días Y CORRA del día > objetivo) o reservas < rango-guía
                                                                («FUNDING STRESS», rojo)
  CRISIS CRISIS          band_position ≥ 0,5 (objetivo + 10 pb) tres días seguidos (la rama SLF queda pendiente: no hay dato
                         diario verificable, ver config)
Histéresis (la de thresholds.py, sobre la media de 5 días): se sigue en FRICCIÓN mientras media5 > p70 y en ESTRÉS mientras
media5 > p90 (la salida es el percentil anterior de la escalera p70 < p80 < p90 < p97, como exit_on «p70/p80/p90»). CRISIS es
absoluta: sale cuando deja de cumplirse."""
from __future__ import annotations

from typing import Dict, List, Optional

from .series import Series, clean, percentile_value
from .narrative import LEVEL_ES_FUNDING as ES

LABEL = {"SAFE": "NORMAL", "WATCH": "FLOOR FRICTION", "STRESS": "FUNDING STRESS", "CRISIS": "FUNDING CRISIS", "NO DATA": "NO SIGNAL"}
_RANK = {"NO DATA": -1, "SAFE": 0, "WATCH": 1, "STRESS": 2, "CRISIS": 3}


def spread_bps(corra: Series, target: Series) -> Series:
    t = dict(target)
    return [(d, round((v - t[d]) * 100, 4)) for d, v in clean(corra) if d in t]


def step_value(ser: Series, d: str) -> Optional[float]:
    """value in force on d (last observation on or before d)"""
    out = None
    for dd, v in ser:
        if dd > d:
            break
        out = v
    return out


def band_position(corra: Series, deposit_step: Series, bank_rate: Series) -> Dict[str, float]:
    br = dict(bank_rate)
    out = {}
    for d, v in clean(corra):
        dep = step_value(deposit_step, d)
        b = br.get(d)
        if dep is not None and b is not None and b != dep:
            out[d] = (v - dep) / (b - dep)
    return out


def _term_bucket(days, spec: dict) -> Optional[str]:
    try:
        x = float(days)
    except (TypeError, ValueError):
        return None
    for name, (lo, hi) in spec["intervention"]["term_repo_upsized"]["term_buckets_days"].items():
        if lo <= x <= hi:
            return name
    return None


def term_repo_upsized_dates(rows: List[dict], spec: dict) -> List[str]:
    """t520u (b)(2): operation dates where a term repo was allotted MORE than the previous operation of the same term and type
    (Valet TERM_REPO_RESULTS, TR_ALLOCATED_AMOUNT); several operations of the same term on one date are summed."""
    agg: Dict[tuple, float] = {}
    for r in rows or []:
        d, b = r.get("TR_OPERATION_DATE"), _term_bucket(r.get("TR_TERM_DAYS"), spec)
        try:
            a = float(r.get("TR_ALLOCATED_AMOUNT"))
        except (TypeError, ValueError):
            continue
        if not d or not b:
            continue
        k = (b, (r.get("TR_TYPE") or "Regular").strip(), str(d)[:10])
        agg[k] = agg.get(k, 0.0) + a
    out, last = [], {}
    for (b, t, d) in sorted(agg, key=lambda k: k[2]):
        a = agg[(b, t, d)]
        if (b, t) in last and a > last[(b, t)]:
            out.append(d)
        last[(b, t)] = a
    return sorted(set(out))


def path(spec: dict, corra: Series, target: Series, deposit_step: Series, bank_rate: Series,
         or_daily: Series, term_repo_ops: List[dict], reserves_daily: Series, range_low: Optional[float],
         end: Optional[str] = None, fixed_cuts: Optional[Dict[str, float]] = None) -> List[dict]:
    """One row per CORRA date of the era (≤ end). fixed_cuts = {p70,p80,p90,p97} → use those (validation with full-era cuts)."""
    era = spec["era_start"]
    win = int(spec.get("window_days", 5))
    min_n = int(spec.get("min_n", 120))
    pc = spec["percentiles"]
    floor = (spec.get("stress_floor") or {}).get("mean5_at_least_bps")
    # t529u (regla común a todas las monedas): FRICCIÓN exige además media5 > fric_above (pb sobre el objetivo). Opcional: sin la clave
    # en la config de la moneda no cambia nada (el CAD no la lleva hasta su próxima revisión).
    fric_above = (spec.get("friction_floor") or {}).get("mean5_above_bps")
    sp = [(d, v) for d, v in spread_bps(corra, target) if d >= era and (end is None or d <= end)]
    bp = band_position(corra, deposit_step, bank_rate)
    ord_ = dict(clean(or_daily))
    trup = term_repo_upsized_dates(term_repo_ops, spec)
    rows: List[dict] = []
    m5_hist: List[float] = []
    prev = None
    for i, (d, v) in enumerate(sp):
        r = {"date": d, "corra_minus_target_bps": v, "mean5_bps": None, "level": "NO DATA"}
        if i + 1 >= win:
            wdates = [x[0] for x in sp[i + 1 - win:i + 1]]
            m5 = round(sum(x[1] for x in sp[i + 1 - win:i + 1]) / win, 4)
            r["mean5_bps"] = m5
            if fixed_cuts is not None:
                cuts = dict(fixed_cuts)
                n = None
            else:
                n = len(m5_hist)
                # t520u (c): no look-ahead (era up to the day before); with fewer than min_n era days the cuts come from the thin era
                # sample (≥ 5, the percentile floor of thresholds.percentile_level) and the level is capped at FRICCIÓN (era_thin)
                cuts = {k: percentile_value(m5_hist, float(p[1:])) for k, p in pc.items()} if n >= 5 else None
            or5 = any((ord_.get(x) or 0) > 0 for x in wdates)
            tr_up = any(wdates[0] <= x <= d for x in trup)
            res = step_value(reserves_daily, d)
            res_below = res is not None and range_low is not None and res < range_low
            interv = or5 or tr_up  # criterion 3 (market notice) inactive: no daily verifiable series (config)
            persist = (interv and v > 0) or res_below
            last3 = [bp.get(x[0]) for x in sp[max(0, i - 2):i + 1]]
            crisis = len(last3) == 3 and all(x is not None and x >= spec["crisis"]["band_position_at_least"] for x in last3)
            thin = fixed_cuts is None and n < min_n
            lvl = "SAFE"
            if cuts:
                if m5 > cuts["watch"] and (fric_above is None or m5 > fric_above):
                    lvl = "WATCH"
                # t521u: entering ESTRÉS also needs the absolute floor (m5 ≥ +5 pb, band geometry) and the day itself > p80 (no drag)
                floor_ok = floor is None or m5 >= floor
                day_ok = v > cuts["watch"]
                if m5 > cuts["stress"] and persist and not thin and floor_ok and day_ok:
                    lvl = "STRESS"
            if crisis:
                lvl = "CRISIS"
            # hysteresis: FRICCIÓN holds while m5 > p70 (unchanged). ESTRÉS holds only while m5 > p90 AND the day itself > p80
            # t522u: exit ESTRÉS if m5 ≤ p90 OR daily ≤ p80 (same gate as entry condition 3 — what holds the state must be what caused it)
            if cuts and prev in ("WATCH", "STRESS") and _RANK[prev] > _RANK[lvl] and not (thin and prev == "STRESS"):
                if prev == "STRESS":
                    if m5 > cuts["stress_exit"] and v > cuts["watch"]:
                        lvl = prev
                elif m5 > cuts["watch_exit"] and (fric_above is None or m5 > fric_above):
                    lvl = prev
            r.update({"level": lvl, "cuts": cuts, "n": n, "or_in_window": or5, "term_repo_up": tr_up, "reserves_daily": res,
                      "reserves_below_range": res_below, "persistence": persist, "band_position": round(bp[d], 4) if d in bp else None,
                      "crisis_3d": crisis, "window": wdates, "era_thin": thin, "intervention": interv,
                      "floor_ok": (floor is None or m5 >= floor), "day_above_p80": (v > cuts["watch"]) if cuts else None})
            m5_hist.append(m5)
            prev = lvl
        rows.append(r)
    return rows


def full_era_cuts(spec: dict, rows: List[dict]) -> Dict[str, float]:
    s = [r["mean5_bps"] for r in rows if r.get("mean5_bps") is not None]
    return {k: percentile_value(s, float(p[1:])) for k, p in spec["percentiles"].items()}


def entry_from_path(spec: dict, rows: List[dict], hist: int = 52, history_len: Optional[int] = None) -> dict:
    """derived entry for rates.funding_stress_5d (value = media 5 d, level from the path's last row)."""
    ok = [r for r in rows if r.get("mean5_bps") is not None]
    if not ok:
        return {"label": spec["label"], "value": None, "status": "unavailable", "date": None, "unit": "bps", "level": "NO DATA"}
    L = ok[-1]
    P = ok[-2] if len(ok) > 1 else None
    cuts = L.get("cuts") or {}
    lv = {"FRICCIÓN (> p80)": cuts.get("watch"), "ESTRÉS (> p97 + persistencia)": cuts.get("stress")} if cuts else {}
    out = {"label": spec["label"], "source_id": "AVG.INTWO − V39079", "unit": "bps", "frequency": "daily", "status": "fresh",
            "value": L["mean5_bps"], "date": L["date"], "prev_value": P["mean5_bps"] if P else None, "prev_date": P["date"] if P else None,
            "change_abs": round(L["mean5_bps"] - P["mean5_bps"], 4) if P else None, "daily_bps": L["corra_minus_target_bps"],
            "level": L["level"], "nivel": ES[L["level"]], "etiqueta": LABEL[L["level"]],
            "thresholds": {"method": "percentile", "description": "percentiles de la era sobre la media de 5 días, sin mirar adelante (t519u/t520u)", "levels": lv, "era_start": spec["era_start"], "n": L.get("n"),
                           "p70": cuts.get("watch_exit"), "p80": cuts.get("watch"), "p90": cuts.get("stress_exit"), "p97": cuts.get("stress")},
            "era_thin": L.get("era_thin", False), "friction_confirmed": _RANK[L["level"]] >= _RANK["WATCH"],
            "persistence": {"or_in_window": L["or_in_window"], "term_repo_upsized_in_window": L["term_repo_up"], "market_notice": "inactivo (sin dato diario verificable)", "corra_above_target": L["corra_minus_target_bps"] > 0,
                            "reserves_daily": L["reserves_daily"], "reserves_below_range": L["reserves_below_range"], "met": L["persistence"]},
            "band_position": L["band_position"], "crisis_3d": L["crisis_3d"],
            "stress_entry_gates": {"mean5_floor_bps": (spec.get("stress_floor") or {}).get("mean5_at_least_bps"), "floor_ok": L.get("floor_ok"), "day_above_p80": L.get("day_above_p80")},
            "sparkline": [r["mean5_bps"] for r in ok[-hist:]], "rule": spec.get("rule"), "order": "t519u"}
    if history_len:  # t550u: dated history for the per-card chart (config charts.history_len.daily); same rows as sparkline
        out["history"] = {"dates": [r["date"] for r in ok[-int(history_len):]], "values": [r["mean5_bps"] for r in ok[-int(history_len):]]}
    if (spec.get("friction_floor") or {}).get("mean5_above_bps") is not None:  # t529u: solo si la moneda lo configura (el CAD no cambia)
        out["friction_gate"] = {"mean5_above_bps": spec["friction_floor"]["mean5_above_bps"]}
    return out


def apply_rates(cfg: dict, rates: dict, raw: Dict[str, Series], or_daily: Series, term_repo_ops: List[dict], reserves_daily: Series) -> dict:
    """t519u/t520u: rates.funding_stress_5d is THE funding level (block label, regime price gate, scenario L1/L4, «funding» alerts);
    CORRA − depósito and the daily CORRA − objetivo stay as context without a level (the 750-day window is retired for this measure)."""
    spec = cfg["blocks"]["rates"].get("funding_stress")
    if not spec or not rates:
        return rates
    lo = cfg["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    rows = path(spec, raw.get("overnight_rate", []), raw.get("policy_rate", []), raw.get("band_low", []), raw.get("bank_rate", []),
                or_daily, term_repo_ops, reserves_daily, lo)
    ent = entry_from_path(spec, rows, history_len=((cfg.get("charts") or {}).get("history_len") or {}).get("daily"))  # t550u
    D = rates["derived"]
    from .blocks import inherit_calendar  # t521u: real calendar of CORRA and the target (boc_daily_t1)
    inherit_calendar(ent, [(rates.get("series") or {}).get(x) for x in ("overnight_rate", "policy_rate")], ["overnight_rate", "policy_rate"])
    D["funding_stress_5d"] = ent
    for k in ("overnight_minus_deposit_bps", "overnight_minus_policy_bps"):
        e = D.get(k)
        if isinstance(e, dict):
            for x in ("level", "percentile", "thresholds", "secondary_level", "window", "friction_confirmed"):
                e.pop(x, None)
            e["role"] = "contexto (t520u: el nivel de funding es rates.funding_stress_5d)"
    lvl = ent["level"]
    sg = rates["signals"]
    curve = (D.get("curve_10y_2y_bps") or {}).get("level")
    comps = [{"SAFE": 0.5, "WATCH": -0.5, "STRESS": -1.5, "CRISIS": -2.0}.get(lvl, 0.0),
             {"SAFE": 0.5, "WATCH": 0.0, "STRESS": -0.5, "CRISIS": -1.0}.get(curve, 0.0),
             {"SAFE": 0.25, "WATCH": 0.0, "STRESS": -0.5}.get((D.get("policy_minus_3m_bps") or {}).get("level"), 0.0)]
    ok = ent.get("value") is not None
    sg["score"] = round(max(-2.0, min(2.0, sum(comps))), 2) if ok else sg.get("score")
    sg["label"] = LABEL[lvl] if ok else "NO SIGNAL"
    sg["traffic_light"] = "NONE" if not ok else "RED" if lvl in ("STRESS", "CRISIS") else "YELLOW" if lvl == "WATCH" or curve in ("STRESS", "CRISIS") else "GREEN"
    sg["detail"] = "CORRA − objetivo media 5 d %s pb (%s) · diario %s pb · band %s · curve %s" % (ent.get("value"), ES[lvl], ent.get("daily_bps"), (D.get("band_position") or {}).get("value"), (D.get("curve_10y_2y_bps") or {}).get("curve_state"))
    al = [a for a in sg.get("alerts", []) if a.get("metric") not in ("overnight_minus_deposit_bps", "overnight_minus_policy_bps")]
    sg["alerts"] = [{"metric": "funding_stress_5d", "level": lvl, "value": ent.get("value"), "threshold": (ent.get("thresholds") or {}).get("levels"),
                     "status": ent.get("status"), "action_hint": "CORRA − objetivo, media 5 d: > p80 fricción · > p97 + intervención = estrés"}] + al
    if rates.get("history", {}).get("signal_log"):
        rates["history"]["signal_log"][-1]["label"] = sg["label"]
        rates["history"]["signal_log"][-1]["score"] = sg["score"]
    return rates
