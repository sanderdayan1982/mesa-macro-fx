"""t526u · tabla de validación de la tensión de financiación del AUD (toda la era desde el 9-abr-2025), con los datos del RBA.

  python -m ingest.replay_funding_aud_t526u [--out validation/aud_funding_t526u.csv] [--end 2026-12-03]

Mismas columnas que validation/cad_funding_t519u.csv (nombres heredados del CAD): «corra» = AONIA (F1 FIRMMCRID), «deposito» = tipo
ES (A2 ARBAMPNRPESB), «or» = ronda OMO adicional del RBA (actuación discrecional del día), «repo_plazo_ampliado» = OMO principal mayor
que la anterior del mismo plazo (INACTIVA como intervención: con adjudicación plena la fija la demanda; solo informativa),
«reservas_vs_rango_50_70» = saldos ES (A3 AESAT) frente al rango de demanda del RBA 70–100 mm (el nombre de la columna es el del CAD).
nivel_antiguo = regla AUD vigente hasta t526u (absoluto secundario sobre AONIA − objetivo diario: ≥ 3 VIGILANCIA, ≥ 5 tres sesiones
TENSIÓN, ≥ 15 CRISIS; el percentil 750 d no cambiaba nada en la era, todos los días 0 o −1 pb).
Lee history/aud/*.csv y la última copia de la tabla de operaciones OMO (logs/aud/raw, o fixtures/aud)."""
from __future__ import annotations

import argparse
import csv
import json
import os

from . import funding_aud as FA
from . import funding_cad as F
from . import ops_aud as O
from .series import clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "history", "aud")
ES = {"SAFE": "NORMAL", "WATCH": "FRICCIÓN", "STRESS": "ESTRÉS", "CRISIS": "CRISIS", "NO DATA": "SIN DATO"}
OLD = {"SAFE": "NORMAL", "WATCH": "VIGILANCIA", "STRESS": "TENSIÓN", "CRISIS": "CRISIS"}


def hist(i, end=None):
    p = os.path.join(H, i + ".csv")
    if not os.path.exists(p):
        return []
    return clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", None) and (end is None or r[0] <= end)])


def ops():
    for p in (os.path.join(ROOT, "logs", "aud", "raw", "rba_%s.csv" % O.RBA_OMO_DETAILS), os.path.join(ROOT, "fixtures", "aud", "rba_%s.csv" % O.RBA_OMO_DETAILS.replace("-", "_"))):
        if os.path.exists(p):
            return O.parse_omo_details(open(p, encoding="utf-8").read())
    return []


def main_upsized(op_rows):
    out, last = set(), {}
    for o in sorted([o for o in op_rows if o.get("round") == "main"], key=lambda o: o["date"]):
        t = o["term"]
        if t in last and o["value"] > last[t]:
            out.add(o["date"])
        last[t] = o["value"]
    return out


def old_level(sp, i):
    v = sp[i][1]
    last3 = [x[1] for x in sp[max(0, i - 2):i + 1]]
    if v >= 15:
        return "CRISIS"
    if len(last3) == 3 and all(x >= 5 for x in last3):
        return "STRESS"
    if v >= 3:
        return "WATCH"
    return "SAFE"


def build(end=None):
    cfg = json.load(open(os.path.join(ROOT, "config", "aud.json"), encoding="utf-8"))
    raw = {"overnight_rate": hist("FIRMMCRID", end), "policy_rate": hist("FIRMMCRTD", end), "es_rate": hist("ARBAMPNRPESB", end), "overnight_repo_rate": hist("ARBAMPNORR", end)}
    op = [o for o in ops() if end is None or o["date"] <= end]
    es_d = hist("AESAT", end)
    rows = FA.rows(cfg, raw, op, es_d, end=end)
    full = F.full_era_cuts(cfg["blocks"]["rates"]["funding_stress"], rows)
    rows_full = FA.rows(cfg, raw, op, es_d, end=end, fixed_cuts=full)
    add = dict(FA.additional_rounds(op))
    ups = main_upsized(op)
    sp = [(r["date"], r["corra_minus_target_bps"]) for r in rows]
    esr = {d: v for d, v in FA._ffill(raw["es_rate"], raw["policy_rate"])}
    on = dict(raw["overnight_rate"])
    lo, hi = cfg["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"]
    out = []
    for i, r in enumerate(rows):
        d = r["date"]
        rf = rows_full[i]
        win = r.get("window") or [d]
        cuts = r.get("cuts") or {}
        res = r.get("reserves_daily")
        q = d[5:]
        eom = "fin de trimestre" if q in ("03-31", "06-30", "09-30", "12-31") else ("fin de mes" if d[:7] != (rows[i + 1]["date"][:7] if i + 1 < len(rows) else d[:7]) else "")
        if q == "06-30":
            eom = "fin de ejercicio fiscal (EOFY)"
        yn = lambda b: "sí" if b else "no"
        out.append({"fecha": d, "corra_menos_objetivo_pb": r["corra_minus_target_bps"], "media5_pb": r.get("mean5_bps") if r.get("mean5_bps") is not None else "",
                    "corra_menos_deposito_pb": round((on[d] - esr[d]) * 100, 2) if d in esr else "",
                    "nivel_antiguo": OLD[old_level(sp, i)], "nivel_nuevo": ES[r["level"]], "nivel_nuevo_cortes_era_completa": ES[rf["level"]],
                    "or_ese_dia": yn(add.get(d, 0) > 0), "or_en_5_dias": yn(any(add.get(x, 0) > 0 for x in win)),
                    "repo_plazo_ampliado_en_5_dias": yn(any(x in ups for x in win)) + " (inactiva)",
                    "intervencion_en_5_dias": yn(r.get("intervention")), "era_thin": yn(r.get("era_thin")), "fin_de_mes_o_trimestre": eom,
                    "reservas_diarias_mm": round(res / 1000.0, 1) if res is not None else "",
                    "reservas_vs_rango_50_70": "" if res is None else ("debajo de 70–100" if res < lo else "dentro de 70–100" if res <= hi else "encima de 70–100"),
                    "band_position": r.get("band_position") if r.get("band_position") is not None else "",
                    "p80_dia": cuts.get("watch", ""), "p97_dia": cuts.get("stress", ""),
                    "suelo_abs_ok": yn(r.get("floor_ok")) if r.get("mean5_bps") is not None else "",
                    "dia_sobre_p80": yn(r.get("day_above_p80")) if r.get("day_above_p80") is not None else ""})
    return out, rows, full


COLS = ["fecha", "corra_menos_objetivo_pb", "media5_pb", "corra_menos_deposito_pb", "nivel_antiguo", "nivel_nuevo", "nivel_nuevo_cortes_era_completa", "or_ese_dia",
        "or_en_5_dias", "repo_plazo_ampliado_en_5_dias", "intervencion_en_5_dias", "era_thin", "fin_de_mes_o_trimestre", "reservas_diarias_mm", "reservas_vs_rango_50_70",
        "band_position", "p80_dia", "p97_dia", "suelo_abs_ok", "dia_sobre_p80"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "validation", "aud_funding_t526u.csv"))
    ap.add_argument("--end", default=None)
    a = ap.parse_args()
    out, rows, full = build(a.end)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in out:
            w.writerow(r)
    from collections import Counter
    print("filas", len(out), "niveles", dict(Counter(r["nivel_nuevo"] for r in out)), "cortes era completa", full)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
