"""t592u · orden de Sander 7-dic-2026 (AUD): fiscal_flow_net_approx redefinida como flujo fiscal sin financiación.
· fiscal_flow_net_approx = −ΔARBALDOGIAGW − emisión neta v2 de la semana (ventana (miércoles−7, miércoles]); 4 y 13 semanas = suma de esa serie.
· Semana al 2-dic-2026: −8.190 = saldo fiscal puro −11.754 + gestión de deuda +3.564, con 0 sin explicar.
· Etiqueta «Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)» y su *_es; votes: false; no vota.
· Boletín del AUD (ES y EN): la línea del Tesoro lleva el desglose con las cifras del JSON.
· A3.1 AGS / semis: votes: false.
· Calendario: «published» de las series de la A3.1 = fila «Publication date» del fichero A3.1 del RBA (no una regla de fin de mes).
t593u (orden de Sander, 8-dic-2026): ingest/tests_aud_t591u.py se retira (fijaba la fórmula anterior, −4.626); sus comprobaciones válidas pasan aquí:
· conciliación −Δcaja = saldo fiscal puro + gestión de deuda, 0 sin explicar (18-nov, 25-nov, 2-dic);
· el voto fiscal sale de −Δcaja (z −0,742) y no de la serie de contexto;
· A3.1 AGS / semis (punto 3 de la t591u)."""
from __future__ import annotations

import csv
import json
import os

from . import series as S
from . import blocks_aud_t526u as T6
from . import ops_aud_holdings as H
from .texts_en import looks_spanish

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL_EN = "Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)"
LABEL_ES = "Flujo fiscal sin financiación (ingresos − pagos, sin emisión ni amortizaciones de deuda)"


def _j(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def _csv(name):
    return [(r[0], float(r[1])) for r in csv.reader(open(os.path.join(ROOT, "history/aud/%s.csv" % name), encoding="utf-8"))
            if r and r[0] != "date" and r[1] not in ("", None)]


def _hist(e):
    h = (e or {}).get("history") or {}
    return dict(zip(h.get("dates") or [], h.get("values") or []))


def ex_financing(fails):
    cfg, fi, ag, rg = _j("config/aud.json"), _j("data/aud/fiscal.json"), _j("data/aud/agent.json"), _j("data/aud/regime.json")
    D = fi["derived"]
    ff = [(d, -v) for d, v in S.diff_series(_csv("ARBALDOGIAGW"))]
    nis = dict(T6._weekly_sum(_csv("net_issuance_private_v2_daily"), [d for d, _ in ff]))
    exp = {d: round(v - nis[d], 1) for d, v in ff if d in nis}
    got = _hist(D["fiscal_flow_net_approx"])
    for d, v in got.items():
        if d in exp and round(v, 1) != exp[d]:
            fails.append("fiscal_flow_net_approx %s = %s ≠ −Δcaja − emisión neta %s" % (d, v, exp[d]))
    ser = sorted(got.items())
    for n in (4, 13):
        h = _hist(D["fiscal_flow_net_approx_%dw" % n])
        for i, (d, v) in enumerate(ser):
            if i >= n - 1 and d in h and round(h[d], 1) != round(sum(x for _, x in ser[i - n + 1:i + 1]), 1):
                fails.append("%dw %s = %s ≠ suma de %d semanas" % (n, d, h[d], n))
    w = "2026-12-02"
    cash, pure, debt = dict(ff).get(w), got.get(w), nis.get(w)
    if cash is not None and round(cash - (pure + debt), 1) != 0.0:
        fails.append("semana 2-dic: −Δcaja %s ≠ puro %s + deuda %s" % (cash, pure, debt))
    if D["fiscal_flow_net_approx"]["date"] == w and (round(pure, 1), round(debt, 1)) != (-11754.0, 3564.0):
        fails.append("semana 2-dic: puro %s / deuda %s ≠ −11.754 / +3.564" % (pure, debt))
    cw = D["fiscal_flow_net_approx"].get("components_weekly") or {}
    if w in (cw.get("dates") or []):
        i = cw["dates"].index(w)
        if (round(cw["pure_fiscal_balance"][i], 1), round(cw["debt_management_net_issuance"][i], 1)) != (round(pure, 1), round(debt, 1)):
            fails.append("components_weekly no coincide con la serie")
    else:
        fails.append("sin components_weekly de la semana al 2-dic")
    n = cfg["blocks"]["fiscal"]["derived"]["fiscal_flow_net_approx"]
    if n.get("label_en") != LABEL_EN or n.get("label") != LABEL_ES:
        fails.append("etiqueta ES/EN de la serie")
    for k in ("fiscal_flow_net_approx", "fiscal_flow_net_approx_4w", "fiscal_flow_net_approx_13w"):
        e = D[k]
        if e.get("votes") is not False:
            fails.append("%s sin votes: false" % k)
        if looks_spanish(e.get("label_en") or "") or not e.get("label_en"):
            fails.append("%s label_en ausente o con español" % k)
    if D["fiscal_flow_net_approx"].get("label_en") != LABEL_EN:
        fails.append("data label_en")
    blob = json.dumps({"vi": cfg["publish_rule"].get("vote_inputs"), "si": cfg["publish_rule"]["score_inputs"], "sig": fi.get("signals"), "rg": rg.get("inputs")}, ensure_ascii=False)
    if "fiscal_flow_net_approx" in blob:
        fails.append("la serie aparece en las entradas del voto")
    es = ag["liquidity_bulletin"]["treasury_message"]
    en = ag["liquidity_bulletin_en"]["treasury_message"]
    # t683u: antes fijaba las cifras de la semana del 2-dic en el dato vivo y se puso rojo al publicarse la semana del 9-dic (regla t634u:
    # un test sobre dato vivo no fija cifras). Ahora las cifras esperadas salen del propio JSON (components_weekly en la fecha de la serie).
    import re
    e_fl = fi["derived"]["fiscal_flow_net_approx"]
    cw = e_fl["components_weekly"]
    i_w = cw["dates"].index(e_fl["date"])
    pure_bn, debt_bn = round(cw["pure_fiscal_balance"][i_w] / 1000.0, 2), round(cw["debt_management_net_issuance"][i_w] / 1000.0, 2)
    def _num(t, dec):
        return float(t.replace("\u2212", "-").replace(".", "").replace(",", ".")) if dec == "," else float(t.replace("\u2212", "-").replace(",", ""))
    for txt, dec, rx in ((es, ",", r"Desglose \(semana al (\d+)-(\w+)\): saldo fiscal puro ([+\u2212-]?)A\$([\d.,]+) mm · gestión de deuda ([+\u2212-]?)A\$([\d.,]+) mm"),
                         (en, ".", r"Breakdown \(week to (\d+)-(\w+)\): pure fiscal balance ([+\u2212-]?)A\$([\d.,]+) bn · debt management ([+\u2212-]?)A\$([\d.,]+) bn")):
        m = re.search(rx, txt)
        if not m:
            fails.append("boletín %s sin el desglose: %s" % ("ES" if dec == "," else "EN", txt[-160:]))
        elif abs(_num(m.group(3) + m.group(4), dec) - pure_bn) > 0.006 or abs(_num(m.group(5) + m.group(6), dec) - debt_bn) > 0.006 or int(m.group(1)) != int(e_fl["date"][8:10]):
            fails.append("boletín %s: el desglose no coincide con components_weekly de %s (%s / %s)" % ("ES" if dec == "," else "EN", e_fl["date"], pure_bn, debt_bn))


def a31(fails):
    cb, fi = _j("data/aud/central_bank.json"), _j("data/aud/fiscal.json")
    rows = H.parse_a31_csv(open(os.path.join(ROOT, "history/aud/rba_a3.1_ags_bonds.csv"), encoding="utf-8").read())
    pub = sorted({r["publication_date"] for r in rows if r.get("publication_date")})[-1]
    blocks = {"central_bank": cb, "fiscal": fi}
    for bname, sec, key in T6.A31_ENTRIES:
        e = (blocks[bname].get(sec) or {}).get(key)
        if not e:
            continue
        if e.get("published") != pub:
            fails.append("%s.%s published %s ≠ Publication date del RBA %s" % (bname, key, e.get("published"), pub))
    for k in ("rba_ags_holdings_change_month", "rba_semis_holdings_change_month"):
        if cb["derived"][k].get("votes") is not False:
            fails.append("%s sin votes: false" % k)
    # sonda: la fecha sale del fichero, no del reloj
    if pub != "2026-12-01":
        fails.append("Publication date de la A3.1 en el archivo = %s (esperado 2026-12-01)" % pub)



WEEKS_T593U = {  # t593u: semana → (−Δcaja, saldo fiscal puro, gestión de deuda = emisión neta v2)
    "2026-11-18": (5140.0, 2058.3, 3081.7),
    "2026-11-25": (-23412.0, -19303.9, -4108.1),
    "2026-12-02": (-8190.0, -11754.0, 3564.0),
}


def reconciliation_and_vote(fails):
    """t593u (orden de Sander, 8-dic-2026)."""
    cfg, fi, rg = _j("config/aud.json"), _j("data/aud/fiscal.json"), _j("data/aud/regime.json")
    D = fi["derived"]
    cw = D["fiscal_flow_net_approx"].get("components_weekly") or {}
    dates = cw.get("dates") or []
    for w, (cash_ref, pure_ref, debt_ref) in WEEKS_T593U.items():
        if w not in dates:
            fails.append("sin components_weekly de la semana %s" % w)
            continue
        i = dates.index(w)
        cash, pure, debt = cw["minus_delta_cash"][i], cw["pure_fiscal_balance"][i], cw["debt_management_net_issuance"][i]
        if (round(cash, 1), round(pure, 1), round(debt, 1)) != (cash_ref, pure_ref, debt_ref):
            fails.append("semana %s: %s / %s / %s ≠ %s / %s / %s" % (w, cash, pure, debt, cash_ref, pure_ref, debt_ref))
        if round(cash - (pure + debt), 1) != 0.0:
            fails.append("semana %s: −Δcaja ≠ saldo fiscal puro + gestión de deuda (sin explicar %s)" % (w, round(cash - (pure + debt), 1)))
    # el voto fiscal sale de −Δcaja
    ff = [(d, -v) for d, v in S.diff_series(_csv("ARBALDOGIAGW"))]
    z = dict((d, v) for d, v in S.rolling_zscore(ff, 52) if v is not None)
    zd = D["fiscal_flow_zscore"]["date"]
    if zd == "2026-12-02" and round(dict(ff)[zd], 1) != -8190.0:
        fails.append("−ΔARBALDOGIAGW al 2-dic ≠ −8.190")
    if zd in z and abs(round(z[zd], 3) - D["fiscal_flow_zscore"]["value"]) > 0.001:
        fails.append("fiscal_flow_zscore no es z(−ΔARBALDOGIAGW, 52)")
    comp = (fi.get("signals") or {}).get("components", {}).get("flow", {})
    if zd in z and abs(comp.get("fiscal_flow_z", 99) - round(max(-2, min(2, z[zd])), 2)) > 0.005:
        fails.append("el voto fiscal_flow_z no sale de z(−ΔARBALDOGIAGW)")
    if zd == "2026-12-02" and round(comp.get("fiscal_flow_z", 99), 2) != -0.74:
        fails.append("voto fiscal_flow_z al 2-dic ≠ −0,74")
    si = cfg["publish_rule"]["score_inputs"]["fiscal"]["fiscal_flow_z"]
    if sorted(si) != sorted(["fiscal_flow_zscore", "fiscal_flow_weekly", "government_account"]):
        fails.append("score_inputs.fiscal.fiscal_flow_z cambió: %s" % si)
    blob = json.dumps({"vi": cfg["publish_rule"].get("vote_inputs"), "si": cfg["publish_rule"]["score_inputs"], "rg": rg.get("inputs"), "sig": fi.get("signals")}, ensure_ascii=False)
    if "fiscal_flow_net_approx" in blob:
        fails.append("la serie de contexto fiscal_flow_net_approx aparece en las entradas del voto")
    if D["fiscal_flow_net_approx"].get("votes") is not False:
        fails.append("fiscal_flow_net_approx sin votes: false")


def a31_split(fails):
    """Punto 3 de la t591u (antes en tests_aud_t591u): A3.1 separada en AGS y semis, contexto sin voto."""
    cfg, cb, rg = _j("config/aud.json"), _j("data/aud/central_bank.json"), _j("data/aud/regime.json")
    NEW = ("rba_ags_holdings_change_month", "rba_semis_holdings_change_month")
    sp = cfg["blocks"]["central_bank"]["a31_split"]
    if sp.get("order") != "t591u" or not sp.get("origin") or not sp.get("origin_en"):
        fails.append("a31_split sin orden/origin")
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
    ex_financing(fails)
    a31(fails)
    reconciliation_and_vote(fails)
    a31_split(fails)
    for f in fails:
        print("FAIL", f)
    print("tests_aud_t592u: %s" % ("OK" if not fails else "%d fallos" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
