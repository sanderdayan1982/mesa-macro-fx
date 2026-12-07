"""t592u · orden de Sander 7-dic-2026 (AUD): fiscal_flow_net_approx redefinida como flujo fiscal sin financiación.
· fiscal_flow_net_approx = −ΔARBALDOGIAGW − emisión neta v2 de la semana (ventana (miércoles−7, miércoles]); 4 y 13 semanas = suma de esa serie.
· Semana al 2-dic-2026: −8.190 = saldo fiscal puro −11.754 + gestión de deuda +3.564, con 0 sin explicar.
· Etiqueta «Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)» y su *_es; votes: false; no vota.
· Boletín del AUD (ES y EN): la línea del Tesoro lleva el desglose con las cifras del JSON.
· A3.1 AGS / semis: votes: false.
· Calendario: «published» de las series de la A3.1 = fila «Publication date» del fichero A3.1 del RBA (no una regla de fin de mes).
Nota: ingest/tests_aud_t591u.py fija la fórmula anterior (+ emisión neta, −4.626). No se modifica sin orden de Sander."""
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
    if "· saldo fiscal puro −11,75 mm · gestión de deuda +3,56 mm (semana al 2-dic)" not in es:
        fails.append("boletín ES sin el desglose: %s" % es[-160:])
    if "· pure fiscal balance −11.75 bn · debt management +3.56 bn (week to 2-Dec)" not in en:
        fails.append("boletín EN sin el desglose: %s" % en[-160:])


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


def main() -> int:
    fails: list = []
    ex_financing(fails)
    a31(fails)
    for f in fails:
        print("FAIL", f)
    print("tests_aud_t592u: %s" % ("OK" if not fails else "%d fallos" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
