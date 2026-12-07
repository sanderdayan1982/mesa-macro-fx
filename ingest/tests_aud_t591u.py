"""t591u · orden de Sander 7-dic-2026 (AUD, puntos 2 y 3).
Punto 2 · ¿doble conteo de la emisión en el voto fiscal?
  · fiscal_flow_z vota con z(−ΔARBALDOGIAGW, 52 semanas) y nada más (blocks_aud.build_fiscal, score_inputs): se recalcula del archivo.
  · fiscal_flow_net_approx (= −ΔARBALDOGIAGW + emisión neta de la semana) no vota: fuera de vote_inputs, score_inputs y regime.json.
  · Conciliación de la semana al 2-dic-2026 con 0 sin explicar: emisión neta v2 = vencimiento TN 9.500 (27-nov) − TN 3.934,681 − TB 909,624
    − TB 854,171 − indexados 237,525 = +3.564,0; net_approx = −8.190 + 3.564 = −4.626.
  · La nota de la serie dice que la suma cuenta la emisión dos veces y que el voto sale solo de −ΔARBALDOGIAGW (ES y EN).
Punto 3 · A3.1 separada en AGS y semis, contexto sin voto
  · Δ mensual de AGBTNHTOT y SEMISHTOT; AGS + semis = Δ total AGSSHTOT cada mes (0 sin explicar).
  · Δ AGS = − tenencia del RBA en los bonos que vencen en el mes (A3.1 por bono).
  · vota False, peso 0, fuera de vote_inputs/score_inputs/regime; label_en, *_es y *_en sin español; FRESCA; tarjetas en el panel."""
from __future__ import annotations

import csv
import json
import os
from datetime import date, timedelta

from . import series as S
from . import blocks_aud_t526u as T6
from . import ops_aud_holdings as H
from .texts_en import looks_spanish

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = ("rba_ags_holdings_change_month", "rba_semis_holdings_change_month")


def _j(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def _csv(sid):
    return [(r[0], float(r[1])) for r in csv.reader(open(os.path.join(ROOT, "history/aud/%s.csv" % sid), encoding="utf-8"))
            if r and r[0] != "date" and r[1] not in ("", None)]


def _hist(e):
    h = (e or {}).get("history") or {}
    return dict(zip(h.get("dates") or [], h.get("values") or []))


def point2(fails):
    cfg, fi, rg = _j("config/aud.json"), _j("data/aud/fiscal.json"), _j("data/aud/regime.json")
    D = fi["derived"]
    ga = _csv("ARBALDOGIAGW")
    ff = [(d, -v) for d, v in S.diff_series(ga)]
    z = dict((d, v) for d, v in S.rolling_zscore(ff, 52) if v is not None)
    if D["fiscal_flow_weekly"]["date"] == "2026-12-02" and round(dict(ff)["2026-12-02"], 1) != -8190.0:
        fails.append("−ΔARBALDOGIAGW al 2-dic ≠ −8.190")
    zd = D["fiscal_flow_zscore"]["date"]
    if zd in z and abs(round(z[zd], 3) - D["fiscal_flow_zscore"]["value"]) > 0.001:
        fails.append("fiscal_flow_zscore no es z(−ΔARBALDOGIAGW, 52): %s vs %s" % (round(z[zd], 3), D["fiscal_flow_zscore"]["value"]))
    comp = (fi.get("signals") or {}).get("components", {}).get("flow", {})
    if zd in z and abs(comp.get("fiscal_flow_z", 99) - round(max(-2, min(2, z[zd])), 2)) > 0.005:
        fails.append("el voto fiscal_flow_z no sale de z(−ΔARBALDOGIAGW)")
    si = cfg["publish_rule"]["score_inputs"]["fiscal"]["fiscal_flow_z"]
    if any("net_approx" in k or "issuance" in k for k in si):
        fails.append("score_inputs.fiscal.fiscal_flow_z lleva emisión: %s" % si)
    blob = json.dumps({"vi": cfg["publish_rule"].get("vote_inputs"), "si": cfg["publish_rule"]["score_inputs"], "rg": rg.get("inputs"), "sig": fi.get("signals")}, ensure_ascii=False)
    if "fiscal_flow_net_approx" in blob:
        fails.append("fiscal_flow_net_approx aparece en las entradas del voto")
    # conciliación de la semana al 2-dic-2026 (ventana del motor: 26-nov … 2-dic)
    lo, w = "2026-11-25", "2026-12-02"
    v2 = {d: v for d, v in _hist(D["net_issuance_private_v2_daily"]).items() if lo < d <= w}
    parts = {"tn_matured": 9500.0, "tn_settled": -3934.681, "tb_settled": -909.624 - 854.171, "tib_settled": -237.525}
    for k, ref in parts.items():
        got = round(sum(v for d, v in _hist(D[k]).items() if lo < d <= w), 3)
        if abs(got - round(ref, 3)) > 0.001:
            fails.append("semana 2-dic: %s = %s, esperado %s" % (k, got, ref))
    cpn = sum(v for d, v in _hist(D["tb_coupons_net_daily"]).items() if lo < d <= w) + sum(v for d, v in _hist(D["tb_redemptions_net_daily"]).items() if lo < d <= w)
    wk = round(sum(v2.values()), 1)
    if wk != 3564.0 or round(sum(parts.values()) + cpn - wk, 1) != 0.0:
        fails.append("semana 2-dic: emisión neta v2 %s ≠ 3.564,0 o resto sin explicar" % wk)
    na = _hist(D["fiscal_flow_net_approx"]).get(w)
    if na is not None and round(na, 1) != round(dict(ff)[w] + wk, 1):
        fails.append("net_approx 2-dic ≠ −ΔARBALDOGIAGW + emisión neta")
    if na is not None and round(na, 1) != -4626.0:
        fails.append("net_approx 2-dic ≠ −4.626")
    n = cfg["blocks"]["fiscal"]["derived"]["fiscal_flow_net_approx"]
    if "dos veces" not in n["anti_doble_conteo"] or "fiscal_flow_z" not in n["anti_doble_conteo"]:
        fails.append("la nota de fiscal_flow_net_approx no explica el doble conteo ni de dónde sale el voto")
    en = D["fiscal_flow_net_approx"].get("equivalence_note_en") or ""
    if "twice" not in en or looks_spanish(en):
        fails.append("equivalence_note_en de fiscal_flow_net_approx sin la nota nueva o con español")


def point3(fails):
    cfg, cb, rg = _j("config/aud.json"), _j("data/aud/central_bank.json"), _j("data/aud/regime.json")
    sp = cfg["blocks"]["central_bank"]["a31_split"]
    if sp.get("order") != "t591u" or not sp.get("origin") or not sp.get("origin_en"):
        fails.append("a31_split sin orden/origin")
    # constructor sobre datos sintéticos
    blk = {"series": {}, "derived": {}}
    T6.a31_split(cfg, blk, {"AGBTNHTOT": [("2026-08-31", 100.0), ("2026-09-30", 60.0)], "SEMISHTOT": [("2026-08-31", 50.0), ("2026-09-30", 45.0)]})
    if blk["derived"]["rba_ags_holdings_change_month"]["value"] != -40.0 or blk["derived"]["rba_semis_holdings_change_month"]["value"] != -5.0:
        fails.append("a31_split: Δ mensual mal calculado")
    ags, sem, tot = dict(_csv("AGBTNHTOT")), dict(_csv("SEMISHTOT")), dict(_csv("AGSSHTOT"))
    ds = sorted(set(ags) & set(sem) & set(tot))
    for a, b in zip(ds, ds[1:]):
        if round((ags[b] - ags[a]) + (sem[b] - sem[a]) - (tot[b] - tot[a]), 1) != 0.0:
            fails.append("A3.1 %s: Δ AGS + Δ semis ≠ Δ total" % b)
    rows = H.parse_a31_csv(open(os.path.join(ROOT, "history/aud/rba_a3.1_ags_bonds.csv"), encoding="utf-8").read())
    bym = {}
    for r in rows:
        bym.setdefault(r["date"], []).append(r)
    md = sorted(bym)
    for a, b in zip(md[-13:], md[-12:]):
        mat = sum(r["holding"] for r in bym[a] if a < r["maturity"] <= b)
        if b in ags and a in ags and round(ags[b] - ags[a] + mat, 1) != 0.0:
            fails.append("A3.1 %s: Δ AGS ≠ − vencimientos por bono (%s)" % (b, mat))
    D = cb["derived"]
    blob = json.dumps({"vi": cfg["publish_rule"].get("vote_inputs"), "si": cfg["publish_rule"]["score_inputs"], "rg": rg.get("inputs"), "sig": cb.get("signals")}, ensure_ascii=False)
    for k in NEW:
        e = D.get(k)
        if not e:
            fails.append("data/aud/central_bank.json sin derived.%s" % k)
            continue
        if e.get("vota") is not False or e.get("weight") != 0.0 or e.get("role") != "context":
            fails.append("%s: debe ser contexto, sin voto, peso 0" % k)
        if k in blob:
            fails.append("%s aparece en las entradas del voto" % k)
        if not e.get("label_en") or looks_spanish(e["label_en"]) or looks_spanish(e.get("equivalence_note_en", "x de")) or looks_spanish(e.get("origin_en", "x de")):
            fails.append("%s: label_en / *_en ausente o con español" % k)
        if e.get("etiqueta_es") != "CONTEXTO" or e.get("etiqueta_en") != "CONTEXT" or e.get("estado") != "FRESCA":
            fails.append("%s: etiqueta_es/etiqueta_en/estado" % k)
        if "undefined" in json.dumps(e):
            fails.append("%s: undefined" % k)
        src = {"rba_ags_holdings_change_month": ags, "rba_semis_holdings_change_month": sem}[k]
        sd = sorted(src)
        if e.get("date") != sd[-1] or round(e["value"], 1) != round(src[sd[-1]] - src[sd[-2]], 1):
            fails.append("%s: último dato/fecha no coinciden con la A3.1" % k)
        if e.get("calendar") != "rba_monthly_m1":
            fails.append("%s: sin el calendario oficial de la A3.1" % k)
    html = open(os.path.join(ROOT, "aud/index.html"), encoding="utf-8").read()
    if not all(("'%s'" % k) in html for k in NEW):
        fails.append("aud/index.html sin las dos tarjetas")


def main() -> int:
    fails: list = []
    point2(fails)
    point3(fails)
    for f in fails:
        print("FAIL", f)
    print("tests_aud_t591u: %s" % ("OK" if not fails else "%d fallos" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
