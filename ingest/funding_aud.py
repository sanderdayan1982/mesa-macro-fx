"""t526u (orden de Sander 6-dic-2026) · AUD · tensión de financiación con el método del CAD (t519u–t523u, ingest/funding_cad.py).

Medida: AONIA (cash rate efectivo, F1 FIRMMCRID) − objetivo (FIRMMCRTD) en pb, media de 5 días hábiles, solo dentro de la era
(config blocks.rates.funding_stress.era_start = 2025-04-09, OMO a objetivo + 10 pb con adjudicación plena). Mismo motor de niveles
que el CAD (funding_cad.path): cortes de la era hasta la víspera (sin mirar adelante, interpolación lineal), mínimo 120 días hábiles
(era_thin → máximo FRICCIÓN), entrada en ESTRÉS con las cuatro condiciones, salida si media5 ≤ p90 o dato del día ≤ p80.
Intervención del RBA = actuación del día (rondas OMO adicionales, A3 «Additional OMO Amounts» > 0). Las etiquetas que leen los bots
van en español (NORMAL / FRICCIÓN / ESTRÉS / CRISIS); el nivel interno del motor (SAFE/WATCH/STRESS/CRISIS) queda en «level»."""
from __future__ import annotations

from typing import Dict, List

from . import funding_cad as F
from .series import Series, clean

from .narrative import LEVEL_ES_FUNDING as LABEL_ES  # t536u: alias de narrative.py, sin diccionario propio


def _ffill(ev: Series, grid: Series) -> Series:
    out, j, cur = [], 0, None
    ev = clean(ev)
    for d, _ in clean(grid):
        while j < len(ev) and ev[j][0] <= d:
            cur = ev[j][1]
            j += 1
        if cur is not None:
            out.append((d, cur))
    return out


def additional_rounds(ops: List[dict]) -> Series:
    """daily series: value dealt at ADDITIONAL OMO rounds that day (RBA discretionary action), 0 rows omitted."""
    agg: Dict[str, float] = {}
    for o in ops or []:
        if o.get("round") == "additional" and (o.get("value") or 0) > 0:
            agg[o["date"]] = agg.get(o["date"], 0.0) + float(o["value"])
    return sorted(agg.items())


def main_ops_as_term_rows(ops: List[dict]) -> List[dict]:
    """main weekly OMO in the TERM_REPO_RESULTS shape (only used if config intervention.main_omo_upsized.active)."""
    return [{"TR_OPERATION_DATE": o["date"], "TR_TERM_DAYS": o["term"], "TR_ALLOCATED_AMOUNT": o["value"], "TR_TYPE": "Regular"}
            for o in ops or [] if o.get("round") == "main"]


def rows(cfg: dict, raw: Dict[str, Series], ops: List[dict], es_daily: Series, end=None, fixed_cuts=None) -> List[dict]:
    spec = cfg["blocks"]["rates"]["funding_stress"]
    on, tgt = clean(raw.get("overnight_rate", [])), clean(raw.get("policy_rate", []))
    ceiling = _ffill(raw.get("overnight_repo_rate", []), tgt)
    iv = spec.get("intervention") or {}
    add = additional_rounds(ops) if (iv.get("additional_omo_round") or {}).get("active") else []
    term = main_ops_as_term_rows(ops) if (iv.get("main_omo_upsized") or {}).get("active") else []
    lo = cfg["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    return F.path(spec, on, tgt, clean(raw.get("es_rate", [])), ceiling, add, term, clean(es_daily), lo, end=end, fixed_cuts=fixed_cuts)


def apply_rates(cfg: dict, rates: dict, raw: Dict[str, Series], ops: List[dict], es_daily: Series) -> dict:
    """rates.funding_stress_5d = THE funding level of the AUD (block label, FLOOR_FRICTION / SCARCITY gate, L1/L4, funding alerts)."""
    spec = cfg["blocks"]["rates"].get("funding_stress")
    if not spec or not rates:
        return rates
    rw = rows(cfg, raw, ops, es_daily)
    ent = F.entry_from_path(spec, rw, history_len=((cfg.get("charts") or {}).get("history_len") or {}).get("daily"))  # t550u
    ent["source_id"] = "FIRMMCRID − FIRMMCRTD"
    ent["etiqueta"] = LABEL_ES.get(ent.get("level"), ent.get("etiqueta"))
    lv = (ent.get("thresholds") or {}).get("levels") or {}
    if "FRICCIÓN (> p80)" in lv and ent.get("friction_gate"):  # t529u: FRICCIÓN = media5 > p80 Y > 0 pb
        lv["FRICCIÓN (> p80 y > %s pb)" % ent["friction_gate"]["mean5_above_bps"]] = lv.pop("FRICCIÓN (> p80)")
    if isinstance(ent.get("persistence"), dict):
        ent["persistence"].pop("or_in_window", None)
        ent["persistence"]["additional_omo_round_in_window"] = (rw[-1] if rw else {}).get("or_in_window")
        ent["persistence"]["market_notice"] = "inactivo (sin dato diario verificable)"
    from .blocks import inherit_calendar
    inherit_calendar(ent, [(rates.get("series") or {}).get(x) for x in ("overnight_rate", "policy_rate")], ["overnight_rate", "policy_rate"])
    D = rates["derived"]
    D["funding_stress_5d"] = ent
    for k in ("overnight_minus_target_bps", "overnight_minus_deposit_bps", "overnight_minus_es_rate_bps"):
        e = D.get(k)
        if isinstance(e, dict):
            for x in ("level", "percentile", "percentile_level", "thresholds", "secondary_level", "window", "friction_confirmed", "excess_side"):
                e.pop(x, None)
            e["role"] = "contexto (t526u: el nivel de financiación es rates.funding_stress_5d)"
    D.pop("overnight_minus_deposit_bps", None)  # alias of the retired 750-day level (regime key moved to funding_stress_5d)
    lvl = ent["level"]
    sg = rates["signals"]
    ok = ent.get("value") is not None
    bb = (D.get("bbsw_minus_target_bps") or {}).get("level")
    curve = (D.get("curve_10y_2y_bps") or {}).get("level")
    comps = [{"SAFE": 0.25, "WATCH": -0.5, "STRESS": -1.5, "CRISIS": -2.0}.get(lvl, 0.0),
             {"SAFE": 0.25, "WATCH": -0.25, "STRESS": -0.75, "CRISIS": -1.0}.get(bb, 0.0),
             {"SAFE": 0.25, "WATCH": 0.0, "STRESS": -0.5, "CRISIS": -1.0}.get(curve, 0.0)]
    sg["score"] = round(max(-2.0, min(2.0, sum(comps))), 2) if ok else None
    sg["label"] = LABEL_ES[lvl] if ok else "SIN DATO"
    sg["traffic_light"] = "NONE" if not ok else "RED" if lvl in ("STRESS", "CRISIS") else "YELLOW" if lvl == "WATCH" or bb in ("STRESS", "CRISIS") else "GREEN"
    sg["flags"] = [f for f in sg.get("flags", []) if f != "AONIA_BELOW_FLOOR_SIDE"]
    sg["detail"] = "AONIA − objetivo media 5 d %s pb (%s) · diario %s pb · banda %s · BBSW − objetivo %s pb · 10A − 2A %s" % (
        ent.get("value"), LABEL_ES[lvl], ent.get("daily_bps"), (D.get("band_position") or {}).get("value"),
        (D.get("bbsw_minus_target_bps") or {}).get("value"), (D.get("curve_10y_2y_bps") or {}).get("value"))
    al = [a for a in sg.get("alerts", []) if a.get("metric") not in ("overnight_minus_target_bps", "overnight_minus_deposit_bps")]
    sg["alerts"] = [{"metric": "funding_stress_5d", "level": lvl, "nivel": LABEL_ES[lvl], "value": ent.get("value"), "threshold": (ent.get("thresholds") or {}).get("levels"),
                     "status": ent.get("status"), "action_hint": "AONIA − objetivo, media 5 d: > p80 fricción · > p97 + suelo + dato del día + intervención = estrés"}] + al
    if rates.get("history", {}).get("signal_log"):
        rates["history"]["signal_log"][-1]["label"] = sg["label"]
        rates["history"]["signal_log"][-1]["score"] = sg["score"]
    return rates
