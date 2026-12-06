"""t557u / t559u (órdenes de Sander 05/06-dic-2026) · NZD · tensión de financiación.

Medida: interbancario a un día (B2 INM.DN.NZK) − OCR (B2 INM.DP1.N), en pb. El overnight del RBNZ es disperso (no se publica todos
los días), así que (t559u punto 4): m5 = media de las ÚLTIMAS 5 OBSERVACIONES dentro de una ventana máxima de 10 días hábiles; con
menos de 3 observaciones en esos 10 días no hay dato ese día (no vota; la gráfica deja el hueco). Era desde el 2-abr-2026 (OMO
semanal con adjudicación plena a OCR + 10 pb). Mismo motor que el CAD/AUD (funding_cad): percentiles de la era hasta la víspera,
FRICCIÓN = m5 > p80 y > 0 pb (salida ≤ p70); ESTRÉS = m5 > p97 + persistencia (intervención discrecional del RBNZ en la ventana y
dato > 0) + suelo absoluto m5 ≥ +10 pb (precio de la OMO) + dato del día > p80, y nunca con era_thin (< 120 observaciones de la era).
Intervención discrecional = OMO ad hoc (operación de D3 en un día que no es el jueves de la OMO semanal) o uso del ORRF."""
from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional

from .series import Series, clean, percentile_value

RANK = {"NO DATA": -1, "SAFE": 0, "WATCH": 1, "STRESS": 2, "CRISIS": 3}
ES = {"NO DATA": "SIN DATO", "SAFE": "NORMAL", "WATCH": "FRICCIÓN", "STRESS": "ESTRÉS", "CRISIS": "CRISIS"}
EN = {"NO DATA": "NO DATA", "SAFE": "NORMAL", "WATCH": "FRICTION", "STRESS": "STRESS", "CRISIS": "CRISIS"}


def spread_bps(on: Series, ocr: Series) -> Dict[str, float]:
    o = dict(clean(ocr))
    return {d: round((v - o[d]) * 100, 2) for d, v in clean(on) if d in o}


def adhoc_omo_dates(omo_ops: List[tuple], weekly_from: str) -> List[str]:
    """operaciones de D3 fuera del jueves de la OMO semanal (desde la era) = actuación discrecional del RBNZ."""
    return sorted({d for d, m, a in omo_ops if d >= weekly_from and date.fromisoformat(d).weekday() != 3 and a})


def path(spec: dict, on: Series, ocr: Series, grid: List[str], orrf: Series, adhoc: List[str], end: Optional[str] = None) -> List[dict]:
    era = spec["era_start"]
    W = int(spec["window"]["max_business_days"])
    K = int(spec["window"]["last_observations"])
    MIN = int(spec["window"]["min_observations"])
    min_n = int(spec["min_n"])
    floor = spec["stress_floor"]["mean5_at_least_bps"]
    fric_above = spec["friction_floor"]["mean5_above_bps"]
    pc = spec["percentiles"]
    sp = spread_bps(on, ocr)
    orrf_d = dict(clean(orrf))
    days = [d for d in grid if d >= era and (end is None or d <= end)]
    rows: List[dict] = []
    m5_hist: List[float] = []
    n_obs = 0
    prev = None
    for i, d in enumerate(days):
        win = days[max(0, i + 1 - W):i + 1]
        obs = [(x, sp[x]) for x in win if x in sp]
        today = sp.get(d)
        r = {"date": d, "overnight_minus_ocr_bps": today, "obs_in_window": len(obs), "mean5_bps": None, "level": "NO DATA", "n": n_obs}
        if len(obs) >= MIN:
            last = obs[-K:]
            m5 = round(sum(v for _, v in last) / len(last), 4)
            cuts = {k: percentile_value(m5_hist, float(p[1:])) for k, p in pc.items()} if len(m5_hist) >= 5 else None
            thin = n_obs < min_n
            day_v = obs[-1][1]
            interv = any((orrf_d.get(x) or 0) > 0 for x in win) or any(win[0] <= x <= d for x in adhoc)
            persist = interv and day_v > 0
            lvl = "SAFE"
            if cuts:
                if m5 > cuts["watch"] and m5 > fric_above:
                    lvl = "WATCH"
                if m5 > cuts["stress"] and persist and not thin and m5 >= floor and day_v > cuts["watch"]:
                    lvl = "STRESS"
                if prev in ("WATCH", "STRESS") and RANK[prev] > RANK[lvl]:
                    if prev == "STRESS" and not thin and m5 > cuts["stress_exit"] and day_v > cuts["watch"]:
                        lvl = prev
                    elif prev == "WATCH" and m5 > cuts["watch_exit"] and m5 > fric_above:
                        lvl = prev
            r.update({"mean5_bps": m5, "level": lvl, "cuts": cuts, "era_thin": thin, "window": [x for x, _ in last], "intervention": interv,
                      "persistence": persist, "floor_ok": m5 >= floor, "day_above_p80": (day_v > cuts["watch"]) if cuts else None, "last_obs_bps": day_v})
            m5_hist.append(m5)
            prev = lvl
        else:
            prev = prev  # sin dato: el nivel no se arrastra al día sin dato, pero la histéresis sigue desde el último día con dato
        if today is not None:
            n_obs += 1
        rows.append(r)
    return rows


def entry(spec: dict, rows: List[dict], history_len: int = 120) -> dict:
    ok = [r for r in rows if r.get("mean5_bps") is not None]
    L = rows[-1] if rows else None
    if not ok or L is None:
        return {"label": spec["label"], "value": None, "status": "unavailable", "date": None, "unit": "bps", "level": "NO DATA"}
    last_ok = ok[-1]
    cur = L if L.get("mean5_bps") is not None else None
    P = ok[-2] if len(ok) > 1 else None
    base = cur or last_ok
    cuts = base.get("cuts") or {}
    tail = rows[-history_len:]
    out = {"label": spec["label"], "label_en": spec["label_en"], "source_id": "B2 INM.DN.NZK − INM.DP1.N", "unit": "bps", "frequency": "daily",
           "status": "fresh" if cur else "stale", "withheld_cause": None if cur else "menos de %d observaciones del overnight en los últimos %d días hábiles: sin dato hoy (no vota)" % (
               spec["window"]["min_observations"], spec["window"]["max_business_days"]),
           "value": base["mean5_bps"], "date": base["date"], "prev_value": P["mean5_bps"] if P else None, "prev_date": P["date"] if P else None,
           "change_abs": round(base["mean5_bps"] - P["mean5_bps"], 4) if P and base is not P else None,
           "daily_bps": base.get("last_obs_bps"), "obs_in_window": base["obs_in_window"], "window_dates": base.get("window"),
           "level": base["level"], "nivel": ES[base["level"]], "etiqueta": ES[base["level"]], "level_en": EN[base["level"]],
           "era_thin": base.get("era_thin", False), "era_observations": base.get("n"),
           "thresholds": {"method": "percentile", "era_start": spec["era_start"], "n": base.get("n"), "min_n": spec["min_n"],
                          "p70": cuts.get("watch_exit"), "p80": cuts.get("watch"), "p90": cuts.get("stress_exit"), "p97": cuts.get("stress"),
                          "levels": {"FRICCIÓN (> p80 y > %s pb)" % spec["friction_floor"]["mean5_above_bps"]: cuts.get("watch"),
                                     "ESTRÉS (> p97 + persistencia)": cuts.get("stress")},
                          "stress_gates": "ESTRÉS además exige m5 ≥ +%s pb y dato del día > p80, y nunca con era_thin" % spec["stress_floor"]["mean5_at_least_bps"],
                          "stress_gates_en": "STRESS also requires m5 ≥ +%s bp and the day's datum > p80, and never with era_thin" % spec["stress_floor"]["mean5_at_least_bps"]},
           "friction_confirmed": RANK[base["level"]] >= RANK["WATCH"],
           "persistence": {"intervention_in_window": base.get("intervention"), "met": base.get("persistence")},
           "stress_entry_gates": {"mean5_floor_bps": spec["stress_floor"]["mean5_at_least_bps"], "floor_ok": base.get("floor_ok"), "day_above_p80": base.get("day_above_p80"),
                                  "era_thin_blocks_stress": base.get("era_thin", False)},
           "sparkline": [r["mean5_bps"] for r in ok[-52:]],
           "history": {"dates": [r["date"] for r in tail], "values": [r["mean5_bps"] for r in tail]},  # None = hueco (t559u)
           "rule": spec["rule"], "order": "t557u/t559u"}
    return out


def validation_csv(path_: str, rows: List[dict]) -> None:
    import csv
    with open(path_, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "overnight_minus_ocr_bps", "obs_in_window", "mean5_bps", "level", "nivel", "era_n_obs", "era_thin", "p70", "p80", "p90", "p97",
                    "intervention", "persistence", "floor_ok", "day_above_p80"])
        for r in rows:
            c = r.get("cuts") or {}
            w.writerow([r["date"], r.get("overnight_minus_ocr_bps"), r.get("obs_in_window"), r.get("mean5_bps"), r["level"], ES[r["level"]], r.get("n"), r.get("era_thin"),
                        c.get("watch_exit"), c.get("watch"), c.get("stress_exit"), c.get("stress"), r.get("intervention"), r.get("persistence"), r.get("floor_ok"), r.get("day_above_p80")])
