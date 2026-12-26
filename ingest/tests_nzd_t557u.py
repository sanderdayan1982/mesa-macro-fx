"""t557u / t559u · órdenes de Sander 05/06-dic-2026 (ORDEN_ENZO_NZD_PROXIES y las 5 decisiones t559u) · tests del NZD.
Archivo nuevo (no modifica ningún test existente). Cubre:
  1. test sintético que ACTIVA ESTRÉS (era no corta, m5 > p97, ≥ +10 pb, intervención en la ventana, dato > p80) y era_thin que lo bloquea;
  2. ventana de m5 (últimas 5 observaciones en ≤ 10 días hábiles; < 3 → sin dato, hueco en la historia, no vota);
  3. etiquetas LGFA (drenan ESAS) frente a NZDM (QT a NZDM: no drena), nunca «drena» en la serie NZDM;
  4. series retiradas ausentes de los JSON;  5. etiquetas de aproximación;  6. los cuatro estados B;
  7. herencia de calendario (prueba del «día 11» del calendario mensual M+1);  8. coherencia OCR (ODR = OCR, ORRF = OCR + 50);
  9. zero_if_empty;  10. fases del balance con origen;  11. escenarios sin series mensuales retiradas;
  12. solo estados FRESCA/REFERENCIA en los JSON del bot;  13. decisiones t559u/t561u en config con su origin;
  14. t561u: umbral fiscal ±0,5 σ expansiva sin mirar adelante; banca min_valid = floor(N/2)+1; China como contexto mensual sin voto."""
from __future__ import annotations

import json
import os
from datetime import date, timedelta

try:
    from ingest import funding_nzd as FN, quality as Q, blocks as B, blocks_nzd as BN, blocks_nzd_t557u as T
except ImportError:  # ejecutado como script desde ingest/
    import funding_nzd as FN, quality as Q, blocks as B, blocks_nzd as BN, blocks_nzd_t557u as T  # type: ignore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "nzd.json"), encoding="utf-8"))
SPEC = CFG["blocks"]["rates"]["funding_stress"]
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)


def data(b):
    return json.load(open(os.path.join(ROOT, "data", "nzd", "%s.json" % b), encoding="utf-8"))


def bdays(start, n):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def synth(n_days, spike_from, spike_bps, adhoc_day=None, obs_every=1):
    grid = bdays(SPEC["era_start"], n_days)
    ocr = [(d, 2.25) for d in grid]
    on = []
    for i, d in enumerate(grid):
        if i % obs_every:
            continue
        bp = (i % 7) + 1.0 if i < spike_from else spike_bps
        on.append((d, round(2.25 + bp / 100.0, 6)))
    adhoc = [grid[adhoc_day]] if adhoc_day is not None else []
    return FN.path(SPEC, on, ocr, grid, [], adhoc), grid


def t_stress_synthetic():
    # 1 · era larga (200 días hábiles con dato ≥ 120 observaciones), salto a +30 pb, OMO ad hoc en la ventana → ESTRÉS
    rows, grid = synth(200, 190, 30.0, adhoc_day=193)
    last = rows[-1]
    check(not last["era_thin"], "sintético: la era no debería ser corta (n=%s)" % last.get("n"))
    check(last["level"] == "STRESS", "sintético: debería activar ESTRÉS y da %s (m5 %s, cortes %s)" % (last["level"], last["mean5_bps"], last.get("cuts")))
    check(last["floor_ok"] and last["persistence"] and last["day_above_p80"], "sintético: puertas de ESTRÉS no cumplidas")
    # sin intervención → solo FRICCIÓN
    rows2, _ = synth(200, 190, 30.0, adhoc_day=None)
    check(rows2[-1]["level"] == "WATCH", "sin intervención: debería quedarse en FRICCIÓN y da %s" % rows2[-1]["level"])
    # salto por debajo del suelo absoluto de +10 pb → nunca ESTRÉS
    rows3, _ = synth(200, 190, 9.5, adhoc_day=193)
    check(rows3[-1]["level"] != "STRESS", "m5 < +10 pb no puede dar ESTRÉS")
    # era corta (62 días) con el mismo salto → era_thin bloquea ESTRÉS, FRICCIÓN permitida
    rows4, _ = synth(62, 52, 30.0, adhoc_day=55)
    check(rows4[-1]["era_thin"] and rows4[-1]["level"] == "WATCH", "era_thin: debería ser FRICCIÓN sin ESTRÉS y da %s" % rows4[-1]["level"])
    e = FN.entry(SPEC, rows4)
    check(e["era_thin"] and e["stress_entry_gates"]["era_thin_blocks_stress"], "entry: la marca era_thin debe verse")


def t_window_gaps():
    # 2 · una observación cada 5 días hábiles → en 10 días hay 2 (< 3) → sin dato, hueco (None) en la historia
    rows, _ = synth(60, 999, 0, obs_every=5)
    check(all(r["mean5_bps"] is None and r["level"] == "NO DATA" for r in rows), "con < 3 observaciones en 10 días no debe haber dato")
    rows, _ = synth(60, 999, 0, obs_every=3)  # 3–4 observaciones en 10 días → dato con las disponibles (≤ 5)
    ok = [r for r in rows if r["mean5_bps"] is not None]
    check(ok and all(3 <= len(r["window"]) <= 5 for r in ok), "m5 debe usar entre 3 y 5 observaciones")
    rows, _ = synth(30, 999, 0)
    check(all(len(r["window"]) == 5 for r in rows[5:] if r["mean5_bps"] is not None), "con dato diario m5 usa las últimas 5")
    # orden expresa de Sander, 26-dic-2026: «Sí, publica» (lote 1 y corregir las cuatro pruebas antiguas).
    # With fewer than 3 observations the metric is withheld (rule of point 2 above): then it must be listed in quality.retenidas.
    fs = data("rates")["derived"].get("funding_stress_5d")
    check(SPEC["window"] == {**SPEC["window"], "last_observations": 5, "max_business_days": 10, "min_observations": 3}, "config: ventana 5/10/3")
    if fs is None:
        check(any(r.get("clave") == "funding_stress_5d" and r.get("causa") for r in data("quality").get("retenidas") or []), "funding_stress_5d falta y no consta en quality.retenidas")
    else:
        check("history" in fs and len(fs["history"]["dates"]) == len(fs["history"]["values"]), "historia del funding mal formada")


def t_lgfa_nzdm():
    cb = data("central_bank")["derived"]
    n, l = cb.get("lsap_sales_nzdm"), cb.get("lsap_sales_lgfa")
    check(n is not None and l is not None, "faltan las series LSAP→NZDM y LGFA")
    if n and l:
        check("no drena reservas ESAS" in n["label"] and "drena" not in n["label"].replace("no drena", ""), "NZDM: etiqueta «QT a NZDM: no drena reservas ESAS»")
        check("drenan ESAS" in l["label"] and "QT a NZDM" not in l["label"], "LGFA: etiqueta «drenan ESAS», sin la de la NZDM")
    d3 = CFG["t557u"]["decisions_t559u"]
    check("LGFA" in json.dumps(d3, ensure_ascii=False), "config: falta la decisión t559u 3 (LGFA)")


def t_retired():
    ret = CFG["t557u"]["retired"]
    for b, keys in ret.items():
        if not isinstance(keys, dict) or b not in ("central_bank", "fiscal", "banking", "rates"):
            continue
        d = data(b)
        for k in keys:
            check(k not in (d.get("series") or {}) and k not in (d.get("derived") or {}), "retirada presente en %s: %s" % (b, k))
    for b, keys in T.DROP_DERIVED.items():
        d = data(b)
        for k in keys:
            check(k not in (d.get("derived") or {}), "derivada mensual retirada presente en %s: %s" % (b, k))


def t_approx():
    n = 0
    for b in ("central_bank", "fiscal", "banking", "rates"):
        for sec in ("series", "derived"):
            for k, v in (data(b).get(sec) or {}).items():
                if isinstance(v, dict) and v.get("aproximada"):
                    n += 1
                    check(T.APROX in v["label"] and v.get("formula") and v.get("label_en", "").endswith("approximation"), "aproximación sin etiqueta/fórmula: %s.%s" % (b, k))
    check(n >= 5, "esperaba ≥ 5 series aproximadas y hay %d" % n)
    e = T._approx({"label": "x"}, "f", "v")
    check(e["label"] == "x · aproximación" and e["aproximada"], "_approx no etiqueta")


def t_b_states():
    check(B.confirm_state("INYECTA", "INYECTA", False) == "CONFIRMA", "B CONFIRMA")
    check(B.confirm_state("INYECTA", "DRENA", False) == "CONTRADICE", "B CONTRADICE")
    check(B.confirm_state("INYECTA", "ESTABLE", False) == "SIN CONTRADICCIÓN", "B SIN CONTRADICCIÓN")
    check(B.confirm_state("INYECTA", "DRENA", True) == "SIN DATO NUEVO", "B vencida → SIN DATO NUEVO")
    blk = {"signals": {"confidence": "alta", "flags": []}, "derived": {}}
    T._mix(CFG, blk, "INYECTA", 1.0, "DRENA", True, -1.0, "BANCO_CENTRAL_DIVERGENTE", "x", "2026-10-31")
    sg = blk["signals"]
    check(abs(sg["score"] - (0.85 * 1.0 + 0.15 * -1.0)) < 1e-9, "mezcla 0,85 A + 0,15 B: %s" % sg["score"])
    check("BANCO_CENTRAL_DIVERGENTE" in sg["flags"] and sg["confidence"] == "media", "CONTRADICE: bandera y confianza un nivel menos")
    blk = {"signals": {"confidence": "alta", "flags": []}, "derived": {}}
    T._mix(CFG, blk, "INYECTA", 1.0, "DRENA", False, -1.0, "F", "x", None)
    check(blk["signals"]["score"] == 1.0 and blk["derived"]["b_confirmation"]["weight"] == 0.0, "B no vigente no vota")
    for b in ("central_bank", "fiscal", "banking"):
        st = (data(b)["derived"].get("b_confirmation") or data(b)["derived"].get("volume_confirmation") or {}).get("state")
        check(st in ("CONFIRMA", "CONTRADICE", "SIN CONTRADICCIÓN", "SIN DATO NUEVO"), "estado B no válido en %s: %s" % (b, st))


def t_calendar_day11():
    # dato de octubre (mes M) publicado dentro de noviembre (M+1): el 11-dic sigue FRESCA (noviembre vence a fin de diciembre)
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2026, 12, 11), "rbnz_monthly_m1", CFG)
    check(r["status"] == "fresh" and r["next_publication"] == "2026-12-31", "día 11: el mensual de octubre debe seguir vigente (%s)" % r)
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2027, 1, 11), "rbnz_monthly_m1", CFG)
    check(r["status"] == "stale", "el 11-ene el mensual de octubre ya está vencido")
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2027, 1, 11), "treasury_ifs_m2", CFG)
    check(r["status"] == "fresh", "Treasury (M+2): octubre vale hasta fin de enero")
    r = Q.real_calendar_freshness(date(2026, 12, 3), date(2026, 12, 4), "rbnz_daily_t1", CFG)
    check(r["status"] == "fresh", "diario T+1")
    m = data("banking")["derived"].get("mortgage_2y_approx") or {}
    if m:
        check(m.get("status") == "fresh" and m.get("calendar") == "rbnz_daily_t1",
              "la hipoteca aproximada hereda del swap diario, no del B21 mensual")
    else:
        # publish_clean retira la serie cuando el swap diario aún no ha salido: el calendario sigue siendo el diario, no el B21.
        q = data("quality")
        held = [w for w in (q.get("withheld") or []) if w.get("key") == "mortgage_2y_approx"]
        swap = [w for w in (q.get("withheld") or []) if w.get("key") == "swap_2y"]
        check(bool(held) and bool(swap),
              "la hipoteca aproximada hereda del swap diario, no del B21 mensual (retenida con el swap 2A)")


def t_ocr_coherence():
    rt = data("rates")["series"]
    o, d, r = rt["ocr"]["value"], rt["odr"]["value"], rt["orrf_rate"]["value"]
    check(abs(d - o) < 1e-9 and abs(r - (o + 0.5)) < 1e-9, "coherencia OCR: ODR %s, ORRF %s, OCR %s" % (d, r, o))
    check("ocr_coherence" in CFG["blocks"]["rates"], "config: falta blocks.rates.ocr_coherence")


def t_zero_if_empty():
    z = CFG["zero_if_empty"]
    on = sorted(k.split(".", 1)[1] for k, v in z.items() if isinstance(v, dict) and v.get("zero_if_empty"))
    check(on == sorted(BN.ZERO_IF_EMPTY_CB), "zero_if_empty: config %s ≠ código %s" % (on, BN.ZERO_IF_EMPTY_CB))
    check(all(v.get("origin") for v in z.values() if isinstance(v, dict)), "zero_if_empty sin origin")


def t_phases():
    ph = CFG["blocks"]["central_bank"]["phases"]
    w = {x["phase"]: x for x in ph["windows"]}
    check(set(w) >= {"QE", "QT", "REPOSICION", "ESTABLE"}, "fases: %s" % sorted(w))
    check(w["REPOSICION"]["from"] == "2026-04-02" and "rbnz.govt.nz" in w["REPOSICION"]["origin"], "REPOSICIÓN desde 2-abr-2026 con enlace del RBNZ")
    check(w["QE"]["from"] == "2020-03-23" and w["QE"]["to"] == "2021-07-23", "ventana QE")
    p = data("central_bank")["derived"]["balance_sheet_phase"]
    check(p["phase"] in w and p.get("origin"), "fase publicada sin origen")


def t_scenarios():
    retired = set()
    for b, keys in CFG["t557u"]["retired"].items():
        if isinstance(keys, dict):
            retired |= {"%s.%s" % (b, k) for k in keys}
    for b, keys in T.DROP_DERIVED.items():
        retired |= {"%s.%s" % (b, k) for k in keys}
    for s in CFG["scenarios"]["items"]:
        for c in s.get("conditions", []) + s.get("required", []):
            ref = c.split()[0]
            check(ref not in retired, "escenario %s usa una serie mensual retirada: %s" % (s["id"], ref))
            check(ref != "fiscal.fiscal_regime", "escenario %s usa fiscal_regime (mensual)" % s["id"])


def t_publish_states():
    for b in ("central_bank", "fiscal", "banking", "rates"):
        for sec in ("series", "derived"):
            for k, v in (data(b).get(sec) or {}).items():
                if isinstance(v, dict) and "status" in v:
                    check(v["status"] in ("fresh", "reference"), "estado no publicable en %s.%s: %s" % (b, k, v["status"]))


def t_decisions():
    d = CFG["t557u"]["decisions_t559u"]
    txt = json.dumps(d, ensure_ascii=False)
    for needle in ("LSAP", "valor de mercado", "LGFA", "120", "fuera de mercado"):
        check(needle in txt, "decisiones t559u: falta «%s»" % needle)
    check(SPEC["stress_floor"]["mean5_at_least_bps"] == 10 and SPEC["min_n"] == 120 and SPEC["era_start"] == "2026-04-02", "funding: suelo 10, min_n 120, era 2-abr-2026")
    check("rbnz.govt.nz" in SPEC["era_origin"], "funding: era sin enlace del RBNZ")
    d61 = CFG["t557u"]["decisiones_t561u"]
    check({"fiscal_a_threshold", "banking_a_min_valid", "nzgb_outstanding_weekly_active"} <= set(d61) and all(v.get("origin") for v in d61.values()),
          "decisiones t561u en config con origin")
    check("69/69" in d61["nzgb_outstanding_weekly_active"]["origin"] and "0,28 %" in d61["nzgb_outstanding_weekly_active"]["origin"], "3.6: origin con 69/69 y 0,28 %")


def t_fiscal_sigma():
    # t561u: umbral = ±0,5 σ expansiva de la suma de 4 semanas, sin mirar adelante
    fc = CFG["t557u"]["a_direction_cuts"]["fiscal"]
    check(fc["method"] == "sigma_expanding" and fc["k_sigma"] == 0.5 and fc.get("origin"), "config fiscal: método σ expansiva 0,5")
    wk = [("2025-%02d-%02d" % (1 + i // 28, 1 + i % 28), float(((i * 37) % 11 - 5) * 300)) for i in range(60)]
    p = T.fiscal_sigma_path(wk, 0.5, 26)
    check(all(r["threshold"] is None for r in p[:25]) and p[25]["threshold"] is not None, "σ: sin umbral antes de 26 sumas")
    wk2 = wk[:40] + [(d, v * 10) for d, v in wk[40:]]  # el futuro cambia mucho: el pasado no puede cambiar
    p2 = T.fiscal_sigma_path(wk2, 0.5, 26)
    check([r["threshold"] for r in p[:30]] == [r["threshold"] for r in p2[:30]], "σ: el umbral histórico mira adelante")
    import statistics as st
    s4 = [r["sum4"] for r in p]
    check(abs(p[-1]["threshold"] - 0.5 * st.pstdev(s4)) < 1e-2, "σ: el último umbral = 0,5 σ de todas las sumas")
    th = T.fiscal_threshold(CFG, wk)
    check(th == p[-1]["threshold"], "fiscal_threshold usa el método de config")
    v = json.load(open(os.path.join(ROOT, "validation", "nzd_fiscal_threshold_resumen.json"), encoding="utf-8"))
    check(v["threshold_fixed_m"] == 1000 and v["threshold_sigma_now_m"] > 0, "CSV de validación del umbral fiscal")


def t_banking_min_valid():
    bc = CFG["t557u"]["a_direction_cuts"]["banking"]
    n = len(bc["inputs"])
    check(n == 2 and T.banking_min_valid(CFG) == n // 2 + 1 == 2, "banca A: N=2 → min_valid floor(N/2)+1 = 2")


def t_china_context():
    spec = CFG["t557u"]["external_context"]["china_exports"]
    check("creativecommons" in spec["origin"].lower() or "Creative Commons" in spec["origin"], "China: licencia en el origin")
    # t562u: la próxima publicación es la del calendario oficial de Stats NZ (no «fin de mes»)
    from ingest import china_trade_nzd as CT
    cal = {c["month"]: c for c in CT.read_calendar(os.path.join(ROOT, "history", "nzd"))}
    c10 = cal.get("2026-10-01") or {}
    check(c10.get("published") == "2026-11-19" and c10.get("next_release") == "2026-12-18", "China: calendario Stats NZ (oct publicado 19-nov-2026, nov el 18-dic-2026): %s" % c10)
    nx, pb = date.fromisoformat(c10["next_release"]), date.fromisoformat(c10["published"])
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2026, 12, 18), "statsnz_omt_m1", CFG, next_publication=nx, published_real=pb)
    check(r["status"] == "fresh" and r["next_publication"] == "2026-12-18" and r["next_publication_source"] == "release_calendar" and r["published"] == "2026-11-19",
          "China: vigente hasta el día del calendario real (18-dic-2026) y fecha real de publicación %s" % r)
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2026, 12, 19), "statsnz_omt_m1", CFG, next_publication=nx, published_real=pb)
    check(r["status"] == "stale", "China: pasada la fecha real del calendario (19-dic sin dato) → STALE y se retiene (antes aguantaba hasta el 31-dic)")
    r = Q.real_calendar_freshness(date(2026, 10, 31), date(2026, 12, 11), "statsnz_omt_m1", CFG)
    check(r["next_publication_source"] == "rule", "China: sin fecha de calendario se anota que es la regla")
    html = ('"DateString":"19 November 2026" ... <p>Overseas merchandise trade: November 2026 <em></em>will be released on 18 December 2026.</p> '
            '/assets/Uploads/Overseas-merchandise-trade/Overseas-merchandise-trade-October-2026/Download-data/overseas-merchandise-trade-october-2026.xlsx '
            '/assets/Uploads/Overseas-merchandise-trade/Overseas-merchandise-trade-October-2026/Download-data/overseas-merchandise-trade-october-2026-revisions-to-previously-published-statistics.xlsx')
    pr = CT.parse_release_page(html.encode())
    check(str(pr["published"]) == "2026-11-19" and str(pr["next_release"]) == "2026-12-18" and pr["xlsx"].endswith("october-2026.xlsx"), "China: parse de la página de la publicación %s" % pr)
    check(CT.missing_months({"2024-10-01": 1, "2025-01-01": 1}) == ["2024-11-01", "2024-12-01"], "China: detecta meses que faltan, sin interpolar")
    h = [x["date"] for x in CT.read_hist(os.path.join(ROOT, "history", "nzd"))]
    check(not CT.missing_months({d: 1 for d in h}) and all(m in h for m in ("2024-11-01", "2024-12-01", "2025-11-01", "2026-01-01")), "China: los 4 meses que faltaban están en la historia (t562u)")
    cx = data("rates")["derived"].get("china_exports_3m_yoy")
    if cx:
        check(cx["regime_vote"] is False and cx["marca"] == "monthly · context" and cx["status"] == "reference", "China: contexto sin voto, «monthly · context», REFERENCIA")
        check(len(cx["history"]["values"]) >= 2, "China: historia para la gráfica")
    q = data("quality") if os.path.exists(os.path.join(ROOT, "data", "nzd", "quality.json")) else {}
    check(cx is not None or any("china" in str(x.get("clave", "")) for x in q.get("retenidas") or []), "China: ni publicada ni retenida")
    for s in CFG["scenarios"]["items"]:
        check(not any("china" in c for c in s.get("conditions", [])), "China no puede entrar en escenarios (no vota)")


def main() -> int:
    for f in (t_stress_synthetic, t_window_gaps, t_lgfa_nzdm, t_retired, t_approx, t_b_states, t_calendar_day11, t_ocr_coherence,
              t_zero_if_empty, t_phases, t_scenarios, t_publish_states, t_decisions, t_fiscal_sigma, t_banking_min_valid, t_china_context):
        try:
            f()
        except Exception as e:  # un caso que revienta es un fallo, no un SKIP
            FAILS.append("%s: %s: %s" % (f.__name__, type(e).__name__, e))
    for x in FAILS:
        print("FAIL", x)
    print("tests_nzd_t557u: %d fallos" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
