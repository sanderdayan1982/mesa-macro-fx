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


def iso(x):
    if isinstance(x, dt.datetime):
        return x.date().isoformat()
    if isinstance(x, dt.date):
        return x.isoformat()
    if isinstance(x, str):
        s = x.strip()
        for f in ("%d %b %Y", "%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return dt.datetime.strptime(s, f).date().isoformat()
            except ValueError:
                pass
    return None


def num(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def rows(path, sheet):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = list(wb[sheet].iter_rows(values_only=True))
    if len(out) < 6:  # some RBNZ files carry a wrong <dimension>: read them in full mode
        wb = openpyxl.load_workbook(path, data_only=True)
        out = list(wb[sheet].iter_rows(values_only=True))
    return out


def months(a=START, b=END):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while "%04d-%02d" % (y, m) <= b:
        out.append("%04d-%02d" % (y, m))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def prev_month(m):
    y, mo = int(m[:4]), int(m[5:])
    return "%04d-%02d" % (y - 1, 12) if mo == 1 else "%04d-%02d" % (y, mo - 1)


def hist_csv(name):
    p = os.path.join(ROOT, "history", "nzd", name + ".csv")
    out = {}
    with open(p) as f:
        for r in csv.reader(f):
            if r and r[0][:2] in ("19", "20") and len(r) > 1:
                v = num(r[1])
                if v is not None:
                    out[r[0][:10]] = v
    return out


def by_month_last(series):
    out = {}
    for d in sorted(series):
        out[d[:7]] = series[d]
    return out


def corr(a, b):
    n = len(a)
    if n < 3:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return None
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb), 4)


def sgn(x, eps=0.0):
    return 0 if abs(x) <= eps else (1 if x > 0 else -1)


def stats(pred, ref, kind, ms=None, eps=0.5):
    """kind='stock' → niveles + cambios m/m y acierto de dirección del cambio; kind='flow' → flujo mensual y acierto de signo."""
    ms = [m for m in (ms or months()) if m in pred and m in ref]
    P, R = [pred[m] for m in ms], [ref[m] for m in ms]
    err = [p - r for p, r in zip(P, R)]
    out = {"n": len(ms), "desde": ms[0] if ms else None, "hasta": ms[-1] if ms else None,
           "error_medio": round(sum(err) / len(err), 2) if err else None,
           "error_abs_medio": round(sum(abs(e) for e in err) / len(err), 2) if err else None}
    fails = []
    if kind == "stock":
        out["corr_niveles"] = corr(P, R)
        dm = [m for m in ms if prev_month(m) in pred and prev_month(m) in ref]
        dP = [pred[m] - pred[prev_month(m)] for m in dm]
        dR = [ref[m] - ref[prev_month(m)] for m in dm]
        out["corr_cambios"] = corr(dP, dR)
        hit = [sgn(p, eps) == sgn(r, eps) for p, r in zip(dP, dR)]
        out["acierto_direccion_pct"] = round(100 * sum(hit) / len(hit), 1) if hit else None
        out["acierto_direccion"] = "%d/%d" % (sum(hit), len(hit))
        fails = [m for m, h in zip(dm, hit) if not h]
        if R and all(r for r in R):
            out["error_abs_medio_pct"] = round(100 * sum(abs(e) / abs(r) for e, r in zip(err, R)) / len(R), 2)
    else:
        out["corr_flujo"] = corr(P, R)
        hit = [sgn(p, eps) == sgn(r, eps) for p, r in zip(P, R)]
        out["acierto_signo_pct"] = round(100 * sum(hit) / len(hit), 1) if hit else None
        out["acierto_signo"] = "%d/%d" % (sum(hit), len(hit))
        fails = [m for m, h in zip(ms, hit) if not h]
    out["meses_fallo"] = fails
    big = sorted(zip(ms, err), key=lambda t: -abs(t[1]))[:6]
    out["mayores_errores"] = [{"mes": m, "error": round(e, 1)} for m, e in big]
    return out


class Raw:
    def __init__(self, raw):
        self.raw = raw
        self._bd = None

    def p(self, name):
        return os.path.join(self.raw, name)

    # D12 settlement cash, daily (also the NZ business-day calendar: D12 publishes every settlement day)
    def d12(self):
        out = {}
        for r in rows(self.p("D12.xlsx"), "Standing Facilities")[5:]:
            d, v = iso(r[0]), num(r[1])
            if d and v is not None:
                out[d] = v
        return out

    def bdays(self):
        if self._bd is None:
            self._bd = sorted(self.d12())
        return self._bd

    def bd_add(self, d, n):
        bd = self.bdays()
        i = bisect.bisect_right(bd, d) - 1 if n >= 0 else bisect.bisect_left(bd, d)
        j = i + n
        if 0 <= j < len(bd):
            return bd[j]
        x = dt.date.fromisoformat(bd[-1] if j >= len(bd) else bd[0])
        k = j - (len(bd) - 1) if j >= len(bd) else j
        step = 1 if k > 0 else -1
        while k != 0:
            x += dt.timedelta(days=step)
            if x.weekday() < 5:
                k -= step
        return x.isoformat()

    def omo_ops(self):
        ops = []
        for r in rows(self.p("D3.xlsx"), "RR - OMO up to 01 Apr 26")[4:]:
            d, m, a = iso(r[0]), iso(r[1]), num(r[5])
            if d and m and a:
                ops.append((d, m, a))
        for r in rows(self.p("D3.xlsx"), "Reverse Repo - OMO")[4:]:
            d, m, a = iso(r[0]), iso(r[1]), num(r[2])
            if d and m and a:
                ops.append((d, m, a))
        return ops

    def d10(self):
        rr = rows(self.p("D10.xlsx"), "History_D10 (Jan 08 onwards)")
        col = {"govt_cash": 2, "rbnz_tx": 3, "bonds_issued": 4, "bond_maturities": 5, "tbills_issued": 6, "tbills_matured": 7, "debt_other": 8,
               "fx": 9, "net_reverse_repos": 11, "net_fx_swaps": 13, "net_orrf": 15, "net_blf": 17, "cash_end": 22, "rr_stock": 24, "lsap_face": 32}
        out = defaultdict(dict)
        for r in rr[5:]:
            d = iso(r[0])
            if not d:
                continue
            for k, c in col.items():
                v = num(r[c]) if c < len(r) else None
                if v is not None:
                    out[k][d[:7]] = v
        return out

    def lsap_purchases(self):
        out = []
        for r in rows(self.p("D3.xlsx"), "LSAP - NZGBs")[4:]:
            d, a = iso(r[0]), num(r[5])
            if d and a:
                out.append((d, str(r[1]).strip(), a))
        return out

    def lsap_sales(self, sheet="LSAP bond sales - NZGBs"):
        out = []
        for r in rows(self.p("D3.xlsx"), sheet)[4:]:
            d, s, b, f = iso(r[0]), iso(r[1]), iso(r[2]), num(r[3])
            if d and f:
                out.append((d, s or d, b, f / 1e6))
        return out

    def repurchases(self):
        out = []
        for r in rows(self.p("D3.xlsx"), "Govt Bond Repurchases")[4:]:
            d, s, b, f = iso(r[0]), iso(r[1]), iso(r[2]), num(r[3])
            if d and f:
                out.append((d, s or d, b, f / 1e6))
        return out

    def onissue(self):
        """[(month_end, maturity, type, total, rbnz, market)]"""
        out = []
        for r in rows(self.p("nzdm_bonds_on_issue_history.xlsx"), "Month_end")[6:]:
            me, mat = iso(r[0]), iso(r[4])
            if me and mat:
                out.append((me, mat, str(r[5] or ""), num(r[6]) or 0.0, num(r[7]) or 0.0, num(r[10]) or 0.0))
        return out

    def bond_tenders(self):
        out = []
        for r in rows(self.p("nzdm_bond_history.xlsx"), "Nominals")[5:]:
            d, m, a = iso(r[0]), iso(r[1]), num(r[9])
            if d and m and a:
                out.append((d, m, a, "nominal"))
        for r in rows(self.p("nzdm_bond_history.xlsx"), "IIBs")[5:]:
            d, m, a = iso(r[0]), iso(r[2]), num(r[10])
            if d and m and a:
                out.append((d, m, a, "iib"))
        return out

    def syndications(self):
        out = []
        for sh in ("Syndication", "Syndicated Tap"):
            for r in rows(self.p("nzdm_syndication.xlsx"), sh)[5:]:
                d, s, m, a = iso(r[0]), iso(r[1]), iso(r[2]), num(r[5])
                if d and s and a:
                    out.append((d, s, m, a, str(r[4])))
        return sorted(set(out))

    def non_market(self):
        out = []
        for r in rows(self.p("nzdm_non_market_issuance.xlsx"), "Sheet1")[7:]:
            s, m, t, inst, a = iso(r[0]), iso(r[1]), str(r[2] or ""), str(r[3] or ""), num(r[4])
            if s and a is not None:
                out.append((s, m, t, inst, a))
        return out

    def tbill_tenders(self):
        out = []
        for r in rows(self.p("nzdm_tbill_history.xlsx"), "Sheet1")[5:]:
            d, m, a, y = iso(r[0]), iso(r[1]), num(r[7]), num(r[11])
            if d and m and a:
                out.append((d, m, a, y))
        return out

    def b21_2y(self):
        out = {}
        for r in rows(self.p("B21.xlsx"), "Data")[5:]:
            d, v = iso(r[0]), num(r[4])
            if d and v is not None:
                out[d[:7]] = v
        return out

    def b2(self, sid):
        rr = rows(self.p("B2.xlsx"), "Data")
        ids = list(rr[4])
        c = ids.index(sid)
        out = {}
        for r in rr[5:]:
            d, v = iso(r[0]), num(r[c]) if c < len(r) else None
            if d and v is not None:
                out[d] = v
        return out


def omo_book(ops, days):
    """libro de repos inversos de OMO: Σ adjudicado con liquidación (= fecha de operación, D3 no publica otra) ≤ día < vencimiento"""
    ev = defaultdict(float)
    for d, m, a in ops:
        ev[d] += a
        ev[m] -= a
    out, lvl, keys, i = {}, 0.0, sorted(ev), 0
    for d in days:
        while i < len(keys) and keys[i] <= d:
            lvl += ev[keys[i]]
            i += 1
        out[d] = round(lvl, 3)
    return out


def month_end_value(daily):
    return by_month_last(daily)


def monthly_sum(daily):
    out = defaultdict(float)
    for d, v in daily.items():
        out[d[:7]] += v
    return dict(out)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(ROOT, "logs", "nzd", "raw"))
    ap.add_argument("--out", default=os.path.join(ROOT, "validation", "nzd_t557u_validacion.json"))
    a = ap.parse_args()
    res = run(a.raw)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    for k, v in res.items():
        if isinstance(v, dict) and "n" in v:
            print(k, {x: v[x] for x in v if x not in ("mayores_errores",)})
        elif k.endswith("referencia") or k.endswith("2025") or k.endswith("2026") or "margen" in k or "cobertura" in k or "sin_casar" in k:
            print(k, v)


if __name__ == "__main__":
    sys.exit(main())
