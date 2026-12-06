"""t557u (orden de Sander 05-dic-2026, ORDEN_ENZO_NZD_PROXIES) · validación reproducible de las aproximaciones del NZD.

Reproduce, con los ficheros primarios guardados en el repo (logs/nzd/raw: D3, D10, D12, R1/R3 vía history/nzd, B2, B21 y los
ficheros de NZDM), cada aproximación de la orden (2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.6 y 5) de enero de 2021 al último dato, y
la compara con su serie oficial mensual: correlación de niveles y de cambios (o del flujo), error medio, error absoluto medio y %
de acierto de dirección o de signo, con los meses en que falla. Escribe validation/nzd_t557u_validacion.json y imprime el resumen.

Uso: python tools/t557u_validacion_nzd.py [--raw logs/nzd/raw] [--out validation/nzd_t557u_validacion.json]
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
import sys
import warnings
from collections import defaultdict

warnings.filterwarnings("ignore")
import openpyxl  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "2021-01", "2026-10"


sys.path.insert(0, ROOT)
from ingest.ops_nzd_t557u import (Raw, by_month_last, corr, hist_csv, iso, month_end_value, monthly_sum, months, num,  # noqa: E402
                                  omo_book, prev_month, rows, sgn, stats)
from ingest import ops_nzd_t557u as O  # noqa: E402


def run(raw_dir):
    R = Raw(raw_dir)
    res = {"orden": "t557u ORDEN_ENZO_NZD_PROXIES (Sander, 05-dic-2026)", "periodo": "%s → %s" % (START, END), "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    D10 = R.d10()
    sc = R.d12()
    days = [d for d in R.bdays() if d >= "2020-10-01"]
    # ── 2.2 libro OMO ──
    ops = R.omo_ops()
    book = omo_book(ops, days)
    bk_me = month_end_value(book)
    res["2.2_omo_book_stock"] = stats(bk_me, D10["rr_stock"], "stock")
    dbk = {m: bk_me[m] - bk_me[prev_month(m)] for m in bk_me if prev_month(m) in bk_me}
    res["2.2_omo_book_neto_vs_d10_net_reverse_repos"] = stats(dbk, D10["net_reverse_repos"], "flow")
    res["2.2_referencia"] = "stock = D10 reverse repo fin de mes (36/36 y 70/70) · efecto neto: |error| 2,6–5,5 m/mes, signo 36/36"
    # ── 2.3 base monetaria aproximada ──
    cic = hist_csv("R3:UGEN.MR7020")
    mb = hist_csv("R3:UGEN.MR7019")
    sc_me = month_end_value(sc)
    cic_m, mb_m = by_month_last(cic), by_month_last(mb)
    approx = {m: sc_me[m] + cic_m[m] for m in sc_me if m in cic_m}
    res["2.3_base_monetaria"] = stats(approx, mb_m, "stock")
    res["2.3_referencia"] = "corr cambios 0,998 · MAE 113 m (0,24 %) · dirección 98,6 % (falla 2024-12)"
    # ── 2.4 nominal LSAP reconstruido ──
    oi = R.onissue()
    lines = sorted({x[1] for x in oi})
    bymy = defaultdict(list)
    for m in lines:
        bymy[dt.date.fromisoformat(m).strftime("%b %Y")].append(m)
    ev = defaultdict(lambda: defaultdict(float))
    unm = set()
    for d, lab, a in R.lsap_purchases():
        lab2 = lab.replace("Sept", "Sep")
        cand = bymy.get(lab2) or bymy.get(lab2[:3] + " " + lab2[-4:])
        if not cand:
            unm.add(lab)
            continue
        ev[cand[0]][d] += a
    sales = R.lsap_sales()
    for d, s, b, f in sales:
        if b in ev:
            ev[b][s] -= f
        else:
            unm.add("venta " + str(b))
    def lsap_at(d):
        tot = 0.0
        for m, e in ev.items():
            if m <= d:
                continue
            tot += sum(v for dd, v in e.items() if dd <= d)
        return tot
    me_days = {m: max(x for x in days if x[:7] == m) for m in months("2020-12", END)}
    lsap_rec = {m: round(lsap_at(d), 1) for m, d in me_days.items()}
    r1 = by_month_last(hist_csv("R1:RBNZ.MRA1222"))
    res["2.4_lsap_vs_R1"] = stats(lsap_rec, r1, "stock")
    res["2.4_lsap_vs_D10_face"] = stats(lsap_rec, D10["lsap_face"], "stock")
    res["2.4_lineas_sin_casar"] = sorted(unm)
    res["2.4_referencia"] = "frente a R1: corr 0,998 · MAE 759 m · dirección 32/35"
    # ── 3.2 emisión de bonos semanal ──
    def settle(d, n):
        return R.bd_add(d, n)
    bt = R.bond_tenders()
    synd = R.syndications()
    nm = R.non_market()
    iss_t = defaultdict(float)
    for d, m, a, k in bt:
        iss_t[settle(d, 3)] += a
    iss_s = defaultdict(float)
    for d, s, m, a, k in synd:
        iss_s[s] += a
    iss_n = defaultdict(float)
    nm_bond = [x for x in nm if "bill" not in x[2].lower()]
    for s, m, t, inst, a in nm_bond:
        iss_n[s] += a
    def msum(dd):
        return monthly_sum(dd)
    T, Sy, Nm = msum(iss_t), msum(iss_s), msum(iss_n)
    allm = set(T) | set(Sy) | set(Nm)
    bonds_m = {m: -(T.get(m, 0) + Sy.get(m, 0) + Nm.get(m, 0)) for m in allm}
    bonds_m_nonm = {m: -(T.get(m, 0) + Sy.get(m, 0)) for m in allm}
    bonds_m_tender_only = {m: -T.get(m, 0) for m in allm}
    ms70 = months()
    for m in ms70:
        bonds_m.setdefault(m, 0.0); bonds_m_nonm.setdefault(m, 0.0); bonds_m_tender_only.setdefault(m, 0.0)
    res["3.2_bonos_emitidos_formula"] = stats(bonds_m, D10["bonds_issued"], "flow")
    res["3.2_bonos_sin_no_mercado"] = stats(bonds_m_nonm, D10["bonds_issued"], "flow")
    res["3.2_bonos_solo_subastas"] = stats(bonds_m_tender_only, D10["bonds_issued"], "flow")
    res["3.2_no_mercado_tipos"] = sorted({(x[2], x[3]) for x in nm_bond if x[0] >= "2021-01-01"})
    res["3.2_referencia"] = "corr flujo 0,992 · signo 100 % · MAE 221 m · sin sindicaciones corr 0,16 o −0,08"
    # ── 3.3 letras ──
    tb = R.tbill_tenders()
    iss_b = defaultdict(float)
    mat_b = defaultdict(float)
    for d, m, a, y in tb:
        s = settle(d, 1)
        days_ = (dt.date.fromisoformat(m) - dt.date.fromisoformat(s)).days
        cash = a / (1 + (y or 0) / 100 * days_ / 365)
        iss_b[s] += cash
        mat_b[m] += a
    tb_iss = {m: -v for m, v in msum(iss_b).items()}
    tb_mat = msum(mat_b)
    for m in ms70:
        tb_iss.setdefault(m, 0.0); tb_mat.setdefault(m, 0.0)
    res["3.3_letras_emision_efectivo"] = stats(tb_iss, D10["tbills_issued"], "flow")
    res["3.3_letras_vencimientos"] = stats(tb_mat, D10["tbills_matured"], "flow")
    res["3.3_sep2026"] = {"aprox": round(-tb_iss.get("2026-09", 0), 2), "D10": -D10["tbills_issued"].get("2026-09", 0)}
    res["3.3_referencia"] = "emisión: |error| 3,6–5,6 m/mes, corr 0,998 (sep-2026 989,86 vs 990) · vencimientos: al millón con D10"
    # ── 3.4 vencimientos de bonos ──
    snaps = sorted({x[0] for x in oi})
    oi_by = defaultdict(dict)
    for me, mat, typ, tot, rb, mk in oi:
        oi_by[me][mat] = (oi_by[me].get(mat, (0, 0, 0))[0] + tot, oi_by[me].get(mat, (0, 0, 0))[1] + rb, oi_by[me].get(mat, (0, 0, 0))[2] + mk)
    rep = R.repurchases()
    mat_lit = defaultdict(float)
    mat_exl = defaultdict(float)
    rows34 = []
    for mat in lines:
        if not (START + "-01" <= mat <= END + "-31"):
            continue
        prior = [s for s in snaps if s < mat]
        if not prior:
            continue
        s0 = prior[-1]
        if mat not in oi_by[s0]:
            continue
        mk = oi_by[s0][mat][2]
        rp = sum(f for d, st, b, f in rep if b == mat and s0 < st <= mat)
        held = sum(v for dd, v in ev.get(mat, {}).items() if dd <= s0) if mat in ev else 0.0
        pay = mat if mat in set(R.bdays()) else R.bd_add(mat, 1)
        mat_lit[pay[:7]] += mk - rp
        mat_exl[pay[:7]] += mk - rp - held
        rows34.append({"vencimiento": mat, "pago": pay, "mercado_fin_mes_previo": mk, "recompras_posteriores": round(rp, 1), "lsap_rbnz": round(held, 1)})
    for m in ms70:
        mat_lit.setdefault(m, 0.0); mat_exl.setdefault(m, 0.0)
    res["3.4_vencimientos_literal"] = stats(dict(mat_lit), D10["bond_maturities"], "flow")
    res["3.4_vencimientos_sin_lsap"] = stats(dict(mat_exl), D10["bond_maturities"], "flow")
    res["3.4_lineas"] = rows34
    res["3.4_abril2025"] = {"literal": round(mat_lit.get("2025-04", 0), 1), "sin_lsap": round(mat_exl.get("2025-04", 0), 1), "D10": D10["bond_maturities"].get("2025-04")}
    res["3.4_referencia"] = "corr 0,959 · MAE 402 m · signo 100 % · abril 2025 real 6.942"
    # ── 3.6 bonos en circulación semanal ──
    tot_me = {s[:7]: sum(v[0] for v in oi_by[s].values()) for s in snaps}
    rep_m = msum({st: f for d, st, b, f in rep})
    rep_m = defaultdict(float)
    for d, st, b, f in rep:
        rep_m[st[:7]] += f
    d30 = by_month_last(hist_csv("D30:ROSI.MAA1.P1"))
    def pred36(mats):
        out = {}
        for m in months("2021-01", END):
            pm = prev_month(m)
            if pm in tot_me:
                out[m] = tot_me[pm] - bonds_m.get(m, 0) - mats.get(m, 0) - rep_m.get(m, 0)
        return out
    p_lit, p_exl = pred36(mat_lit), pred36(mat_exl)
    res["3.6_vs_D30_maturities_literal"] = stats(p_lit, d30, "stock")
    res["3.6_vs_D30_maturities_sin_lsap"] = stats(p_exl, d30, "stock")
    res["3.6_vs_onissue_total"] = stats(p_lit, {m: v for m, v in tot_me.items()}, "stock")
    # perímetro nominal (= D30 ROSI.MAA1.P1 «Nominal bonds», que es el ancla B): mismo cálculo solo con las líneas nominales
    nom_lines = {x[1] for x in oi if x[2].lower().startswith("nom")}
    tot_nom = {s[:7]: sum(v[0] for k, v in oi_by[s].items() if k in nom_lines) for s in snaps}
    iss_nom = defaultdict(float)
    for d, m, a, k in bt:
        if k == "nominal":
            iss_nom[settle(d, 3)[:7]] += a
    for d, s_, m, a, k in synd:
        if k.lower().startswith("nom"):
            iss_nom[s_[:7]] += a
    for s_, m, t, inst, a in nm_bond:
        if m in nom_lines:
            iss_nom[s_[:7]] += a
    mat_nom = defaultdict(float)
    for r in rows34:
        if r["vencimiento"] in nom_lines:
            mat_nom[r["pago"][:7]] += r["mercado_fin_mes_previo"] - r["recompras_posteriores"]
    p_nom = {}
    for m in months("2021-01", END):
        pm = prev_month(m)
        if pm in tot_nom:
            p_nom[m] = tot_nom[pm] + iss_nom.get(m, 0) - mat_nom.get(m, 0) - rep_m.get(m, 0)
    res["3.6_nominal_vs_D30"] = stats(p_nom, d30, "stock")
    res["3.6_referencia"] = "corr cambios 0,988 · MAE 376 m (0,24 %) · dirección 97,1 %"
    # ── 3.1 flujo fiscal implícito (residuo) ──
    dsc = {}
    prev = None
    for d in days:
        if d in sc and prev is not None and prev in sc:
            dsc[d] = sc[d] - sc[prev]
        prev = d
    dbook = {d: book[d] - book[p] for p, d in zip(days, days[1:])}
    debt = defaultdict(float)
    for d, v in iss_t.items():
        debt[d] -= v
    for d, v in iss_s.items():
        debt[d] -= v
    for d, v in iss_n.items():
        debt[d] -= v
    for d, v in iss_b.items():
        debt[d] -= v
    for d, v in mat_b.items():
        pay = d if d in set(R.bdays()) else R.bd_add(d, 1)
        debt[pay] += v
    for r in rows34:
        debt[r["pago"]] += r["mercado_fin_mes_previo"] - r["recompras_posteriores"]
    resid = {d: dsc[d] - dbook.get(d, 0) - debt.get(d, 0) for d in dsc}
    res_m = msum(resid)
    res["3.1_residuo_vs_d10_govt_cash"] = stats(res_m, D10["govt_cash"], "flow")
    resid2 = dict(resid)
    for r in rows34:
        if r["pago"] in resid2:
            resid2[r["pago"]] += r["lsap_rbnz"]
    res["3.1_residuo_vencimientos_sin_lsap"] = stats(msum(resid2), D10["govt_cash"], "flow")
    dsc_m = msum(dsc)
    res["3.1_prohibido_delta_esas_solo"] = stats(dsc_m, D10["govt_cash"], "flow")
    # ventas LSAP: ¿mueven ESAS? cuadre: residuo de los meses con venta frente a D10 «Net Large Scale Asset Purchases»
    res["3.1_ventas_lsap_mes"] = {m: round(v, 1) for m, v in sorted(msum({s: f for d, s, b, f in sales}).items()) if m >= START}
    res["3.1_referencia"] = "signo 84,3 % · corr flujo 0,717 · MAE 2.647 m (n=70)"
    # ── 5 hipoteca especial 2 años ──
    b21 = R.b21_2y()
    sw = R.b2("INM.DS02.NZZC")
    swm = defaultdict(list)
    for d, v in sw.items():
        swm[d[:7]].append(v)
    swm = {m: sum(v) / len(v) for m, v in swm.items()}
    pred5, margin = {}, {}
    for m in months("2022-01", END):
        past, k = [], m
        for _ in range(12):
            k = prev_month(k)
            if k in b21 and k in swm:
                past.append(b21[k] - swm[k])
        if len(past) == 12 and m in swm:
            margin[m] = sum(past) / 12
            pred5[m] = round(swm[m] + margin[m], 4)
    res["5_hipoteca_2y"] = stats(pred5, b21, "stock", months("2022-01", END), eps=0.0)
    res["5_margen_ultimo"] = {"mes": max(margin) if margin else None, "margen_pp": round(margin[max(margin)], 4) if margin else None}
    res["5_cobertura_swap"] = {"desde": min(sw) if sw else None, "hasta": max(sw) if sw else None}
    res["5_referencia"] = "dirección 70,2 % · MAE 0,21 pp (2022-01 → 2026-10, n=58)"
    return res


def decisions_t559u(raw_dir):
    """t559u (Sander, 6-dic-2026): validación con las 5 decisiones aplicadas, calculada con el mismo código que publica el bloque
    (ingest/ops_nzd_t557u.live): 3.4 resta la tenencia LSAP del RBNZ · 3.2 sin emisión fuera de mercado · ventas LGFA drenan ESAS."""
    R = Raw(raw_dir)
    D10 = R.d10()
    tr = []
    side = os.path.join(ROOT, "history", "nzd", "_side.json")
    if os.path.exists(side):
        tr = json.load(open(side)).get("tender_rows") or []
    o = O.live(raw_dir, os.path.join(ROOT, "history", "nzd"), tr, {"bond_maturities_subtract_lsap": True, "bonds_issued_include_non_market": False})
    ms = months()
    msum_ = lambda ser: {m: v for m, v in monthly_sum(dict(ser)).items()}
    res = {}
    bi = {m: -v for m, v in msum_(o["bonds_issued_daily"]).items()}
    for m in ms:
        bi.setdefault(m, 0.0)
    res["3.2_emision_sin_fuera_de_mercado"] = stats(bi, D10["bonds_issued"], "flow")
    bm = defaultdict(float)
    for r in o["bond_maturities"]:
        bm[r["pay"][:7]] += r["amount"]
    for m in ms:
        bm.setdefault(m, 0.0)
    res["3.4_vencimientos_restando_lsap"] = stats(dict(bm), D10["bond_maturities"], "flow")
    res["3.4_abril2025"] = {"aproximacion": round(bm.get("2025-04", 0.0), 1), "D10_real": D10["bond_maturities"].get("2025-04"),
                            "lineas": [r for r in o["bond_maturities"] if r["pay"][:7] == "2025-04"]}
    res["3.1_residuo_con_decisiones"] = stats(msum_(o["residual_daily"]), D10["govt_cash"], "flow")
    d30 = by_month_last(hist_csv("D30:ROSI.MAA1.P1"))
    w = {}
    for d, v in o["nzgb_outstanding_weekly"]:
        w[d[:7]] = v  # último dato semanal del mes
    me_val = {}
    days = R.bdays()
    for m in ms:
        md = [d for d in days if d[:7] == m]
        if not md:
            continue
        # nivel a fin de mes con la misma fórmula (semana que contiene el último día hábil del mes, recortada a ese día)
        me_val[m] = w.get(m)
    res["3.6_nzgb_nominales_vs_D30"] = stats({m: v for m, v in me_val.items() if v is not None}, d30, "stock")
    res["ventas_lgfa"] = [{"operacion": d, "liquidacion": s_, "bono": b, "nominal": f} for d, s_, b, f in o["lsap_sales_lgfa"]]
    nm_types = sorted({(x[2], x[3]) for x in o["non_market"] if x[0] >= "2021-01-01"})
    res["fuera_de_mercado_excluido"] = {"fuente": "NZDM non-market issuance (https://debtmanagement.treasury.govt.nz/investor-resources/data)",
                                        "tipos_desde_2021": nm_types,
                                        "importe_bonos_2021_2026": round(sum(x[4] for x in o["non_market"] if x[0] >= "2021-01-01" and "bill" not in x[2].lower()), 1)}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(ROOT, "logs", "nzd", "raw"))
    ap.add_argument("--out", default=os.path.join(ROOT, "validation", "nzd_t557u_validacion.json"))
    a = ap.parse_args()
    res = run(a.raw)
    res["decisiones_t559u"] = decisions_t559u(a.raw)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    for k, v in list(res.items()) + [("t559u." + x, y) for x, y in res["decisiones_t559u"].items()]:
        if isinstance(v, dict) and "n" in v:
            print(k, {x: v[x] for x in v if x not in ("mayores_errores",)})
        elif k.endswith("referencia") or k.endswith("2025") or k.endswith("2026") or "margen" in k or "cobertura" in k or "sin_casar" in k:
            print(k, v)


if __name__ == "__main__":
    sys.exit(main())
