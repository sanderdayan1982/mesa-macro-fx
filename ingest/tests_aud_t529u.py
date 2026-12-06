"""t529u (orden de Sander 6-dic-2026) · AUD · decisiones 1–4.

1 · Intervención: solo una ronda OMO adicional cuenta; la ampliación de la OMO principal está inactiva (parámetro de config con su origin literal).
    Caso SINTÉTICO inventado que cumple las 4 condiciones → ESTRÉS se activa (la regla no es código muerto), y cada condición, quitada una a una, lo impide.
2 · Rango de reservas 70–105 mm con la frase literal y la página del Informe Anual 2025/26 y la frase literal de Jacobs (70–100) en el origin.
3 · A3.1 no vota: «contexto estructural: vencimientos del QE sin reinversión», etiqueta CONTEXTO, sin voto, peso 0, origin con el motivo.
4 · FRICCIÓN exige media 5 d > p80 de la era Y > 0 pb: 0 días de FRICCIÓN en la era real; sintético con +3 pb sin intervención → FRICCIÓN;
    sin la clave friction_floor (CAD) el motor no cambia."""
from __future__ import annotations

import copy
import json
import os
from datetime import date, timedelta

from . import funding_aud as FA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "aud.json"), encoding="utf-8"))
D = os.path.join(ROOT, "data", "aud")


def bdays(start: str, n: int):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def scenario(n=200, spikes=None, rounds=None, main_ops=None, cfg=None):
    """AONIA = objetivo (0 pb; cada 3.er día −1 pb) y los tramos de `spikes` {(i0, i1): pb}. Devuelve (filas, fechas)."""
    cfg = cfg or CFG
    ds = bdays(cfg["blocks"]["rates"]["funding_stress"]["era_start"], n)
    tgt = 4.35
    on = []
    for i, d in enumerate(ds):
        pb = -1.0 if i % 3 == 1 else 0.0
        for (a, b), v in (spikes or {}).items():
            if a <= i <= b:
                pb = v
        on.append((d, round(tgt + pb / 100.0, 4)))
    raw = {"overnight_rate": on, "policy_rate": [(d, tgt) for d in ds], "es_rate": [(ds[0], round(tgt - 0.10, 2))], "overnight_repo_rate": [(ds[0], round(tgt + 0.25, 2))]}
    ops = [{"date": ds[i], "round": "additional", "term": 7, "value": 1000.0} for i in (rounds or [])]
    ops += [{"date": ds[i], "round": "main", "term": 7, "value": v} for i, v in (main_ops or [])]
    es = [(d, 180000.0) for d in ds]  # saldos ES por encima del rango: la rama de reservas no interviene
    return FA.rows(cfg, raw, ops, es), ds


def lv(rows):
    return [r["level"] for r in rows]


def main() -> int:
    fails = []
    spec = CFG["blocks"]["rates"]["funding_stress"]
    iv = spec["intervention"]
    # ── 1 · intervención ──
    if iv["main_omo_upsized"]["active"] is not False:
        fails.append("main_omo_upsized debe estar inactiva")
    if iv["main_omo_upsized"]["origin"] != "full allotment desde 9-abr-2025: el tamaño lo fija la demanda (discurso de Kent, 2-abr-2025)":
        fails.append("origin literal de main_omo_upsized")
    if iv["additional_omo_round"]["active"] is not True:
        fails.append("additional_omo_round debe estar activa")
    if not all(w in spec["stress_floor"]["origin"] for w in ("objetivo − 10", "objetivo + 10", "al menos tan por encima")):
        fails.append("origin del suelo +10 pb sin la geometría (ES = objetivo − 10, OMO = objetivo + 10)")
    if spec["stress_floor"]["mean5_at_least_bps"] != 10:
        fails.append("suelo +10 pb")
    # caso inventado: 130 días planos, luego 2 días de AONIA a +30 pb (días 130–131; media 5 d ≈ +12 pb ≥ +10) con una ronda OMO adicional el día 131
    # (2 días y no 3 seguidos: con 3 días en el precio de la OMO o por encima, la regla de CRISIS tiene prioridad)
    sp = {(130, 131): 30.0}
    rows, ds = scenario(spikes=sp, rounds=[131])
    L = lv(rows)
    if "STRESS" not in L[130:140]:
        fails.append("sintético con las 4 condiciones: ESTRÉS no se activa (regla muerta). niveles %s" % L[128:142])
    first = next((i for i, x in enumerate(L) if x == "STRESS"), None)
    if first is not None:
        r = rows[first]
        if not (r["mean5_bps"] > r["cuts"]["stress"] and r["mean5_bps"] >= 10 and r["day_above_p80"] and r["intervention"] and not r["era_thin"]):
            fails.append("el día de entrada no cumple las 4 condiciones: %s" % {k: r.get(k) for k in ("mean5_bps", "cuts", "day_above_p80", "intervention", "era_thin")})
    # sin cada condición no hay ESTRÉS
    cases = {
        "sin intervención (sin ronda adicional)": scenario(spikes=sp)[0],
        "ampliación de la OMO principal (inactiva): no cuenta": scenario(spikes=sp, main_ops=[(125, 100.0), (131, 200.0)])[0],
        "media 5 d bajo el suelo de +10 pb (+6 pb)": scenario(spikes={(130, 134): 6.0}, rounds=[131])[0],
        "era corta (< 120 días)": scenario(n=100, spikes={(70, 71): 30.0}, rounds=[71])[0],
    }
    for k, rw in cases.items():
        if "STRESS" in lv(rw):
            fails.append("ESTRÉS no debe activarse: %s" % k)
    # el parámetro cambiable: con main_omo_upsized activa, la misma ampliación sí cuenta
    cfg2 = copy.deepcopy(CFG)
    cfg2["blocks"]["rates"]["funding_stress"]["intervention"]["main_omo_upsized"]["active"] = True
    if "STRESS" not in lv(scenario(spikes=sp, main_ops=[(125, 100.0), (131, 200.0)], cfg=cfg2)[0]):
        fails.append("con main_omo_upsized activa, una ampliación de la OMO principal debe contar como intervención")
    # salida: baja de p90 o el día ≤ p80 → vuelve a FRICCIÓN/NORMAL
    if first is not None and "STRESS" in L[first + 1:]:
        end = max(i for i, x in enumerate(L) if x == "STRESS")
        if end > 133:
            fails.append("ESTRÉS no sale tras volver el día a 0 pb (último día en ESTRÉS %s)" % ds[end])
    # ── 4 · FRICCIÓN > 0 pb ──
    if spec["friction_floor"]["mean5_above_bps"] != 0 or "no es fricción" not in spec["friction_floor"]["origin"]:
        fails.append("friction_floor 0 pb con su origin")
    flat = lv(scenario()[0])
    if "WATCH" in flat or "STRESS" in flat:
        fails.append("era plana (0/−1 pb): sin FRICCIÓN ni ESTRÉS")
    mild = lv(scenario(spikes={(130, 134): 3.0})[0])
    if "WATCH" not in mild[130:140] or "STRESS" in mild:
        fails.append("+3 pb sin intervención debe dar FRICCIÓN (y no ESTRÉS): %s" % mild[128:140])
    cfg3 = copy.deepcopy(CFG)
    del cfg3["blocks"]["rates"]["funding_stress"]["friction_floor"]
    old = lv(scenario(cfg=cfg3)[0])
    if "WATCH" not in old:
        fails.append("sin friction_floor (regla anterior) la era plana debe reproducir la FRICCIÓN por p80 negativo (prueba de que la regla cambia algo)")
    # CAD intacto: sin friction_floor el motor da lo mismo que antes (cfg3 con spikes ≡ misma ruta que con friction_floor = −1e9)
    cfg4 = copy.deepcopy(CFG)
    cfg4["blocks"]["rates"]["funding_stress"]["friction_floor"]["mean5_above_bps"] = -1e9
    if lv(scenario(spikes=sp, rounds=[131], cfg=cfg3)[0]) != lv(scenario(spikes=sp, rounds=[131], cfg=cfg4)[0]):
        fails.append("el motor sin friction_floor debe equivaler a un suelo −∞ (el CAD no cambia)")
    # era real: 0 FRICCIÓN, 0 ESTRÉS
    import csv
    rows_csv = list(csv.DictReader(open(os.path.join(ROOT, "validation", "aud_funding_t526u.csv"), encoding="utf-8")))
    for col in ("nivel_nuevo", "nivel_nuevo_cortes_era_completa"):
        bad = [r["fecha"] for r in rows_csv if r[col] in ("FRICCIÓN", "ESTRÉS", "CRISIS")]
        if bad:
            fails.append("CSV %s: días en FRICCIÓN/ESTRÉS/CRISIS: %d (%s…)" % (col, len(bad), bad[:3]))
    # ── 2 · rango de reservas ──
    pa = CFG["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]
    if pa["boc_target_range"] != [70000, 105000]:
        fails.append("rango de reservas 70000–105000: %s" % pa["boc_target_range"])
    AR = "Estimates for this ample level remain imprecise, with a recent survey of banks pointing to a range of between $70 billion and $105 billion."
    JA = "But that has since declined to around $70–100 billion – well below the current level of reserves."
    if AR not in pa["origin"] or "p. 88" not in pa["origin"] or "estimación orientativa" not in pa["origin"] or "se define por la demanda" not in pa["origin"]:
        fails.append("origin de reservas: frase literal del Informe, página y nota de estimación orientativa")
    if JA not in pa["origin"] or "https://www.rba.gov.au/speeches/2026/sp-so-2026-08-25.html" not in pa["origin"]:
        fails.append("origin de reservas: frase literal de Jacobs con su URL")
    q = pa.get("citas_literales") or {}
    if q.get("informe_anual_2025_26", {}).get("frase") != AR or q.get("informe_anual_2025_26", {}).get("pagina") != 88:
        fails.append("citas_literales del Informe (frase y página 88)")
    if q.get("discurso_jacobs_2026_08_25", {}).get("frase") != JA:
        fails.append("citas_literales del discurso de Jacobs")
    # ── 3 · A3.1 contexto, sin voto ──
    a31 = CFG["blocks"]["central_bank"]["b_reading"]["a31_holdings"]
    if a31["etiqueta"] != "CONTEXTO" or a31["active"] is not False or a31["label"] != "contexto estructural: vencimientos del QE sin reinversión":
        fails.append("config A3.1: etiqueta CONTEXTO, inactiva, texto de la orden")
    if "sería contarlo dos veces" not in a31["origin"] or "capa fiscal" not in a31["origin"]:
        fails.append("origin de A3.1 con el motivo (doble conteo con la capa fiscal)")
    cb = json.load(open(os.path.join(D, "central_bank.json"), encoding="utf-8"))
    c = cb["derived"].get("a31_context") or {}
    if c.get("etiqueta") != "CONTEXTO" or c.get("vota") is not False or c.get("weight") != 0.0 or "estructural: vencimientos del qe sin reinversión" not in c.get("label", "").lower():
        fails.append("data/aud/central_bank.json derived.a31_context: etiqueta CONTEXTO, sin voto, peso 0")
    bc = cb["derived"].get("b_confirmation") or {}
    if (bc.get("a31") or {}).get("vota") is not False or (bc.get("a31") or {}).get("etiqueta") != "CONTEXTO":
        fails.append("b_confirmation.a31 debe ser CONTEXTO sin voto")
    if "a31_context" in json.dumps((cb.get("signals") or {}).get("vote_inputs", [])) or "a31" in json.dumps((json.load(open(os.path.join(D, "regime.json"), encoding="utf-8")).get("inputs") or {})):
        fails.append("A3.1 aparece en las entradas de voto")
    pub = CFG.get("publish_rule") or {}
    if "a31_context" in json.dumps(pub) or "a31_total" in json.dumps(pub.get("vote_inputs", {})):
        fails.append("A3.1 en vote_inputs de publish_rule")
    for x in fails:
        print("FAIL", x)
    print("tests_aud_t529u: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
