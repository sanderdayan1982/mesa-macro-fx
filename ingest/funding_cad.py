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

ES = {"SAFE": "NORMAL", "WATCH": "FRICCIÓN", "STRESS": "ESTRÉS", "CRISIS": "CRISIS", "NO DATA": "SIN DATO"}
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


def path(spec: dict, corra: Series, target: Series, deposit_step: Series, bank_rate: Series,
         or_daily: Series, term_repo_out: Series, reserves_daily: Series, range_low: Optional[float],
         end: Optional[str] = None, fixed_cuts: Optional[Dict[str, float]] = None) -> List[dict]:
    """One row per CORRA date of the era (≤ end). fixed_cuts = {p70,p80,p90,p97} → use those (validation with full-era cuts)."""
    era = spec["era_start"]
    win = int(spec.get("window_days", 5))
    min_n = int(spec.get("min_n", 120))
    pc = spec["percentiles"]
    sp = [(d, v) for d, v in spread_bps(corra, target) if d >= era and (end is None or d <= end)]
    bp = band_position(corra, deposit_step, bank_rate)
    ord_ = dict(clean(or_daily))
    tro = clean(term_repo_out)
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
                cuts = {k: percentile_value(m5_hist, float(p[1:])) for k, p in pc.items()} if n >= min_n else None
            or5 = any((ord_.get(x) or 0) > 0 for x in wdates)
            before = sp[i - win][0] if i - win >= 0 else None
            t0 = step_value(tro, before) if before else None
            t1 = step_value(tro, d)
            tr_up = t0 is not None and t1 is not None and t1 > t0
            res = step_value(reserves_daily, d)
            res_below = res is not None and range_low is not None and res < range_low
            persist = ((or5 or tr_up) and v > 0) or res_below
            last3 = [bp.get(x[0]) for x in sp[max(0, i - 2):i + 1]]
            crisis = len(last3) == 3 and all(x is not None and x >= spec["crisis"]["band_position_at_least"] for x in last3)
            lvl = "SAFE"
            if cuts:
                if m5 > cuts["watch"]:
                    lvl = "WATCH"
                if m5 > cuts["stress"] and persist:
                    lvl = "STRESS"
            if crisis:
                lvl = "CRISIS"
            # hysteresis (thresholds.py semantics): stay in the previous level while still beyond its exit percentile
            if cuts and prev in ("WATCH", "STRESS") and _RANK[prev] > _RANK[lvl]:
                ex = cuts["watch_exit"] if prev == "WATCH" else cuts["stress_exit"]
                if m5 > ex:
                    lvl = prev
            r.update({"level": lvl, "cuts": cuts, "n": n, "or_in_window": or5, "term_repo_up": tr_up, "reserves_daily": res,
                      "reserves_below_range": res_below, "persistence": persist, "band_position": round(bp[d], 4) if d in bp else None,
                      "crisis_3d": crisis, "window": wdates})
            m5_hist.append(m5)
            prev = lvl
        rows.append(r)
    return rows


def full_era_cuts(spec: dict, rows: List[dict]) -> Dict[str, float]:
    s = [r["mean5_bps"] for r in rows if r.get("mean5_bps") is not None]
    return {k: percentile_value(s, float(p[1:])) for k, p in spec["percentiles"].items()}


def entry_from_path(spec: dict, rows: List[dict], hist: int = 52) -> dict:
    """derived entry for rates.funding_stress_5d (value = media 5 d, level from the path's last row)."""
    ok = [r for r in rows if r.get("mean5_bps") is not None]
    if not ok:
        return {"label": spec["label"], "value": None, "status": "unavailable", "date": None, "unit": "bps", "level": "NO DATA"}
    L = ok[-1]
    P = ok[-2] if len(ok) > 1 else None
    cuts = L.get("cuts") or {}
    lv = {"FRICCIÓN (> p80)": cuts.get("watch"), "ESTRÉS (> p97 + persistencia)": cuts.get("stress")} if cuts else {}
    return {"label": spec["label"], "source_id": "AVG.INTWO − V39079", "unit": "bps", "frequency": "daily", "status": "fresh",
            "value": L["mean5_bps"], "date": L["date"], "prev_value": P["mean5_bps"] if P else None, "prev_date": P["date"] if P else None,
            "change_abs": round(L["mean5_bps"] - P["mean5_bps"], 4) if P else None, "daily_bps": L["corra_minus_target_bps"],
            "level": L["level"], "nivel": ES[L["level"]], "etiqueta": LABEL[L["level"]],
            "thresholds": {"method": "percentiles de la era sobre la media de 5 días (t519u)", "levels": lv, "era_start": spec["era_start"], "n": L.get("n"),
                           "p70": cuts.get("watch_exit"), "p80": cuts.get("watch"), "p90": cuts.get("stress_exit"), "p97": cuts.get("stress")},
            "persistence": {"or_in_window": L["or_in_window"], "term_repo_up": L["term_repo_up"], "corra_above_target": L["corra_minus_target_bps"] > 0,
                            "reserves_daily": L["reserves_daily"], "reserves_below_range": L["reserves_below_range"], "met": L["persistence"]},
            "band_position": L["band_position"], "crisis_3d": L["crisis_3d"],
            "sparkline": [r["mean5_bps"] for r in ok[-hist:]], "rule": spec.get("rule"), "order": "t519u"}
