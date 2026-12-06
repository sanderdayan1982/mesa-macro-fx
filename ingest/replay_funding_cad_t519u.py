"""t519u · tabla de validación del FUNDING STRESS del CAD (toda la era desde el 30-ene-2025), con datos de Valet.

  python -m ingest.replay_funding_cad_t519u [--cache DIR] [--out validation/cad_funding_t519u.csv] [--end 2026-12-03]

Columnas: fecha, CORRA − objetivo (pb), media de 5 días, nivel antiguo (motor vigente hasta el t519u: CORRA − depósito,
percentil 750 d con ancla 2020-03-23 + absoluto secundario 5/10/20, histéresis p70/p80/p90), nivel nuevo (motor t519u/t520u, cortes
de la era hasta el día anterior), nivel nuevo con los cortes de la era completa, OR ese día, OR en la ventana, ampliación de repos
a plazo en la ventana, fin de mes / trimestre, reservas diarias (Lynx + RTR) frente al rango 50–70 mm, band_position."""
from __future__ import annotations

import argparse
import csv
import json
import os
import urllib.request
from typing import Dict, List

from . import funding_cad as F
from . import thresholds as TH
from .series import clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALET = "https://www.bankofcanada.ca/valet/observations/%s/json?start_date=%s"
IDS = {"AVG.INTWO": "2019-01-01", "V39079": "2019-01-01", "V39078": "2019-01-01", "OPERATING.BAND.LO": "2009-01-01",
       "SPRA_OUT": "2019-01-01", "ACTUAL": "2019-01-01", "REAL_TIME_RAIL_AMOUNT": "2026-01-01"}


def load(sid: str, cache: str = None):
    j = None
    if cache and os.path.exists(os.path.join(cache, sid + ".json")):
        j = json.load(open(os.path.join(cache, sid + ".json")))
    else:
        req = urllib.request.Request(VALET % (sid, IDS[sid]), headers={"User-Agent": "mesa-macro-fx"})
        j = json.load(urllib.request.urlopen(req, timeout=90))
    out = []
    for r in j["observations"]:
        v = (r.get(sid) or {}).get("v")
        if v not in (None, ""):
            out.append((r["d"], float(v)))
    return clean(out)


def reserves_daily(actual, rtr):
    rt = dict(rtr)
    return [(d, v + rt.get(d, 0.0)) for d, v in actual]


def old_levels(cfg: dict, corra, deposit_step, start: str) -> Dict[str, dict]:
    spec = cfg["blocks"]["rates"]["thresholds"]["overnight_minus_deposit_bps"]
    TH.set_era_anchor(cfg["regime"]["dual"]["era_start"])
    od = [(d, round((v - F.step_value(deposit_step, d)) * 100, 4)) for d, v in corra if F.step_value(deposit_step, d) is not None]
    out, prev = {}, None
    for i, (d, v) in enumerate(od):
        if d < start:
            continue
        c = TH.classify(v, od[:i + 1], spec, "daily", prev)
        out[d] = {"value": v, "level": c["level"]}
        prev = c["level"] if c["level"] in ("WATCH", "STRESS", "CRISIS") else None
    TH.set_era_anchor(None)
    return out


def month_end_flags(dates: List[str]) -> Dict[str, str]:
    out = {}
    for i, d in enumerate(dates):
        nxt = dates[i + 1] if i + 1 < len(dates) else None
        if nxt and nxt[:7] != d[:7]:
            out[d] = "fin de trimestre" if d[5:7] in ("03", "06", "09", "12") else "fin de mes"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out", default=os.path.join(ROOT, "validation", "cad_funding_t519u.csv"))
    ap.add_argument("--end", default=None)
    a = ap.parse_args(argv)
    cfg = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))
    spec = cfg["blocks"]["rates"]["funding_stress"]
    S = {k: load(k, a.cache) for k in IDS}
    tro = list(csv.DictReader(open(os.path.join(ROOT, "history", "cad", "groups", "TERM_REPO_RESULTS.csv"), encoding="utf-8")))
    res = reserves_daily(S["ACTUAL"], S["REAL_TIME_RAIL_AMOUNT"])
    lo = cfg["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    args = (spec, S["AVG.INTWO"], S["V39079"], S["OPERATING.BAND.LO"], S["V39078"], S["SPRA_OUT"], tro, res, lo)
    eng = F.path(*args, end=a.end)
    cuts = F.full_era_cuts(spec, eng)
    full = {r["date"]: r for r in F.path(*args, end=a.end, fixed_cuts=cuts)}
    old = old_levels(cfg, S["AVG.INTWO"], S["OPERATING.BAND.LO"], spec["era_start"])
    ordaily = dict(S["SPRA_OUT"])
    me = month_end_flags([r["date"] for r in eng])
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    cols = ["fecha", "corra_menos_objetivo_pb", "media5_pb", "corra_menos_deposito_pb", "nivel_antiguo", "nivel_nuevo", "nivel_nuevo_cortes_era_completa",
            "or_ese_dia", "or_en_5_dias", "repo_plazo_ampliado_en_5_dias", "intervencion_en_5_dias", "era_thin", "fin_de_mes_o_trimestre", "reservas_diarias_mm", "reservas_vs_rango_50_70",
            "band_position", "p80_dia", "p97_dia", "suelo_abs_ok", "dia_sobre_p80"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in eng:
            d = r["date"]
            o = old.get(d, {})
            rv = r.get("reserves_daily")
            c = r.get("cuts") or {}
            w.writerow([d, r["corra_minus_target_bps"], r.get("mean5_bps") if r.get("mean5_bps") is not None else "", o.get("value", ""),
                        F.ES.get(o.get("level"), o.get("level") or ""), F.ES[r["level"]], F.ES[full[d]["level"]],
                        "sí" if (ordaily.get(d) or 0) > 0 else "no", "sí" if r.get("or_in_window") else "no", "sí" if r.get("term_repo_up") else "no", "sí" if r.get("intervention") else "no", "sí" if r.get("era_thin") else "no",
                        me.get(d, ""), "" if rv is None else round(rv / 1000, 1),
                        "" if rv is None else ("por debajo" if rv < lo else "dentro" if rv <= 70000 else "por encima"),
                        "" if r.get("band_position") is None else r["band_position"], c.get("watch", ""), c.get("stress", ""),
                        "" if r.get("mean5_bps") is None else ("sí" if r.get("floor_ok") else "no"),
                        "" if r.get("day_above_p80") is None else ("sí" if r["day_above_p80"] else "no")])
    print(json.dumps({"rows": len(eng), "full_era_cuts": cuts, "out": os.path.relpath(a.out, ROOT)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
