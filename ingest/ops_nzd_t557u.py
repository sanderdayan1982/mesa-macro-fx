"""t557u (orden de Sander 05-dic-2026, ORDEN_ENZO_NZD_PROXIES) · lectores de los ficheros primarios del RBNZ y de NZDM y
cálculo de las series diarias / semanales que sustituyen a las métricas lentas del NZD.

Los ficheros salen de logs/nzd/raw (las mismas descargas que ya hace ingest/providers_nzd.py; nada se descarga dos veces):
D12 (settlement cash, calendario de días hábiles de liquidación), D3 (OMO por operación, compras / ventas LSAP, recompras), D10,
B2, B21 y los ficheros de NZDM (tender history de letras y bonos, syndication, non-market issuance, bonds on issue). Lo usan el
bloque (ingest/blocks_nzd_t557u.py) y la validación reproducible (tools/t557u_validacion_nzd.py)."""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import json
import math
import os
import re
import warnings
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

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


def hist_csv(name, hist_dir=None):
    base = hist_dir or os.path.join(ROOT, "history", "nzd")
    p = os.path.join(base, name + ".csv")
    if not os.path.exists(p):
        p = os.path.join(base, "_retiradas", name + ".csv")  # t557u: series retiradas (siguen sirviendo de referencia en la validación)
    if not os.path.exists(p):
        return {}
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
        if bd and d > bd[-1]:  # beyond the D12 calendar: weekdays from d itself (future maturities / settlements)
            x, k = dt.date.fromisoformat(d), n
            if n == 1 and x.weekday() >= 5:
                k = 0
            while x.weekday() >= 5:
                x += dt.timedelta(days=1)
            while k > 0:
                x += dt.timedelta(days=1)
                if x.weekday() < 5:
                    k -= 1
            return x.isoformat()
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
        for r in rows(self.p("nzdm_bonds_on_issue.xlsx"), "Month_end")[6:]:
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




# ═══════════════════════ series vivas (t557u / t559u) ═══════════════════════
def _bd_grid(R: "Raw", since: str) -> List[str]:
    return [d for d in R.bdays() if d >= since]


def _pay_day(R: "Raw", d: str, bdset) -> str:
    """día de pago: el propio día si es hábil de liquidación; si no, el siguiente (más allá de D12: solo se saltan fines de semana)."""
    if d in bdset:
        return d
    bd = R.bdays()
    if bd and d > bd[-1]:
        x = dt.date.fromisoformat(d)
        while x.weekday() >= 5:
            x += dt.timedelta(days=1)
        return x.isoformat()
    return R.bd_add(d, 1)


def week_end(d: str) -> str:
    x = dt.date.fromisoformat(d)
    return (x + dt.timedelta(days=(4 - x.weekday()) % 7)).isoformat()  # viernes de la semana (NZ)


def weekly_sum(daily: Dict[str, float], last_day: str) -> List[Tuple[str, float]]:
    """flujo semanal (sábado → viernes), etiquetado con el viernes; la semana en curso se etiqueta con el último día con dato."""
    acc: Dict[str, float] = defaultdict(float)
    for d, v in daily.items():
        if d <= last_day:
            acc[week_end(d)] += v
    out = []
    for w in sorted(acc):
        out.append((min(w, last_day), round(acc[w], 3)))
    return out


def fiscal_weeks(daily: Dict[str, float], days: List[str], cfg: dict) -> List[dict]:
    """Fixed NZ settlement weeks, with coverage measured against expected sessions."""
    spec = cfg["t565u"]["fiscal_week"]
    start, end = spec["start_weekday"], spec["end_weekday"]
    span = (end - start) % 7 + 1
    grid = set(days)
    prefix = spec["holidays_key"]
    holidays = {key.removeprefix(prefix + "_"): set(values) for key, values in cfg["calendar"].items()
                if key.startswith(prefix + "_")}
    buckets = defaultdict(dict)
    for day, value in daily.items():
        d = dt.date.fromisoformat(day)
        if day in grid and d.weekday() in spec["session_weekdays"]:
            buckets[d - dt.timedelta(days=(d.weekday() - start) % 7)][day] = value
    weeks = []
    for start_date, points in sorted(buckets.items()):
        end_date = start_date + dt.timedelta(days=span - 1)
        expected = []
        for offset in range(span):
            d = start_date + dt.timedelta(days=offset)
            day = d.isoformat()
            if d.weekday() not in spec["session_weekdays"]:
                continue
            annual = holidays.get(str(d.year))
            if annual is not None and day in annual:
                continue
            if annual is None and end_date.isoformat() < days[-1] and day not in grid:
                continue
            expected.append(day)
        sessions = sum(day in points for day in expected)
        partial = sessions < len(expected)
        weeks.append({"date": max(points) if partial else end_date.isoformat(),
                      "value": round(sum(points[d] for d in expected if d in points), 3),
                      "partial_week": partial, "sessions": sessions, "sessions_expected": len(expected),
                      "votes": not partial or spec["partial_votes"]})
    return weeks


def tenders(R: "Raw", tender_rows: Optional[List[dict]]) -> Dict[str, list]:
    """subastas: histórico XLSX de NZDM (bonos nominales + indexados; letras) + filas HTML del día posteriores al último XLSX."""
    bt = [(d, m, a, k, None) for d, m, a, k in R.bond_tenders()] if os.path.exists(R.p("nzdm_bond_history.xlsx")) else []
    tb = [(d, m, a, y, None) for d, m, a, y in R.tbill_tenders()] if os.path.exists(R.p("nzdm_tbill_history.xlsx")) else []
    lb = max([x[0] for x in bt] or [""])
    lt = max([x[0] for x in tb] or [""])
    for r in tender_rows or []:
        if r.get("source") != "html" or not r.get("accepted") or not r.get("maturity"):
            continue
        if r["kind"] == "bond" and r["tender_date"] > lb:
            bt.append((r["tender_date"], r["maturity"], float(r["accepted"]), "html", r.get("settlement_date")))
        if r["kind"] == "tbill" and r["tender_date"] > lt:
            tb.append((r["tender_date"], r["maturity"], float(r["accepted"]), r.get("wavg"), r.get("settlement_date")))
    return {"bonds": sorted(set(bt)), "tbills": sorted(set(tb))}


def live(raw_dir: str, hist_dir: str, tender_rows: Optional[List[dict]], sw: dict, cfg: Optional[dict] = None) -> dict:
    """todas las series nuevas del NZD. sw = config blocks.*.t557u (decisiones de Sander, t559u)."""
    if cfg is None:
        with open(os.path.join(ROOT, "config", "nzd.json"), encoding="utf-8") as f:
            cfg = json.load(f)
    R = Raw(raw_dir)
    out: dict = {"errors": []}
    days = _bd_grid(R, "2020-10-01")
    bdset = set(R.bdays())
    last = days[-1]
    sc = R.d12()
    out["last_day"] = last
    # 2.2 libro OMO y su efecto neto
    book = omo_book(R.omo_ops(), days)
    out["omo_book"] = sorted(book.items())
    out["omo_net"] = [(d, round(book[d] - book[p], 3)) for p, d in zip(days, days[1:])]
    # 2.3 base monetaria aproximada = settlement cash del día + efectivo del último R3 publicado (mes M disponible desde el día 14 de M+1)
    cic = sorted(hist_csv("R3:UGEN.MR7020", hist_dir).items())
    pub_day = int(sw.get("r3_publication_day", 14))
    mb = []
    for d in days:
        y, m = int(d[:4]), int(d[5:7])
        ok = [v for dd, v in cic if (int(dd[:4]) * 12 + int(dd[5:7])) < (y * 12 + m - (0 if int(d[8:]) >= pub_day else 1))]
        if ok and d in sc:
            mb.append((d, round(sc[d] + ok[-1], 1)))
    out["monetary_base_approx"] = mb
    out["cic_used"] = cic[-1] if cic else None
    # 2.1 ventas LSAP a la NZDM (no drenan ESAS) y ventas LGFA (sí drenan, t559u punto 3)
    out["lsap_sales_nzdm"] = R.lsap_sales("LSAP bond sales - NZGBs")
    try:
        out["lsap_sales_lgfa"] = R.lsap_sales("LSAP bond sales - LGFAs")
    except Exception as e:  # noqa
        out["lsap_sales_lgfa"] = []
        out["errors"].append("lgfa_sales: %s" % e)
    lgfa_daily: Dict[str, float] = defaultdict(float)
    for d, s, b, f in out["lsap_sales_lgfa"]:
        lgfa_daily[_pay_day(R, s, bdset)] -= f  # drena ESAS en la liquidación
    out["lgfa_sales_daily"] = sorted(lgfa_daily.items())
    # 2.4 nominal LSAP reconstruido (referencia B, no activo · t559u punto 2)
    oi = R.onissue() if os.path.exists(R.p("nzdm_bonds_on_issue.xlsx")) else []
    lines = sorted({x[1] for x in oi})
    bymy = defaultdict(list)
    for m in lines:
        bymy[dt.date.fromisoformat(m).strftime("%b %Y")].append(m)
    ev = defaultdict(lambda: defaultdict(float))
    for d, lab, a in R.lsap_purchases():
        lab2 = lab.replace("Sept", "Sep")
        cand = bymy.get(lab2) or bymy.get(lab2[:3] + " " + lab2[-4:])
        if cand:
            ev[cand[0]][d] += a
    for d, s, b, f in out["lsap_sales_nzdm"]:
        if b in ev:
            ev[b][s] -= f

    def lsap_at(d, line=None):
        tot = 0.0
        for m, e in ev.items():
            if (line is None and m <= d) or (line is not None and m != line):
                continue
            tot += sum(v for dd, v in e.items() if dd <= d)
        return tot
    out["lsap_nominal_reconstructed"] = [(d, round(lsap_at(d), 1)) for d in days if d[8:] in ("28", "29", "30", "31") or d == last][-60:]
    # 3.2 emisión de bonos: subastas (T+3) + sindicaciones, SIN emisión fuera de mercado (t559u punto 5)
    T = tenders(R, tender_rows)
    iss_bond: Dict[str, float] = defaultdict(float)
    for d, m, a, k, st in T["bonds"]:
        iss_bond[st or R.bd_add(d, 3)] += a
    synd = R.syndications() if os.path.exists(R.p("nzdm_syndication.xlsx")) else []
    for d, s, m, a, k in synd:
        iss_bond[s] += a
    nm = R.non_market() if os.path.exists(R.p("nzdm_non_market_issuance.xlsx")) else []
    out["non_market"] = nm
    if sw.get("bonds_issued_include_non_market"):
        for s, m, t, inst, a in nm:
            if "bill" not in t.lower():
                iss_bond[s] += a
    out["bonds_issued_daily"] = sorted(iss_bond.items())
    out["syndications"] = synd
    # 3.3 letras: efectivo de liquidación (T+1) y vencimientos por fecha (todas las reaperturas)
    iss_b: Dict[str, float] = defaultdict(float)
    mat_b: Dict[str, float] = defaultdict(float)
    for d, m, a, y, st in T["tbills"]:
        s = st or R.bd_add(d, 1)
        n_d = (dt.date.fromisoformat(m) - dt.date.fromisoformat(s)).days
        iss_b[s] += a / (1 + (y or 0) / 100 * n_d / 365)
        mat_b[m] += a
    out["tbills_issued_daily"] = sorted((d, round(v, 3)) for d, v in iss_b.items())
    out["tbills_maturing"] = sorted(mat_b.items())
    # 3.4 vencimientos de bonos: stock de mercado del fin de mes previo − recompras posteriores − tenencia LSAP del RBNZ (t559u punto 1)
    snaps = sorted({x[0] for x in oi})
    oi_by = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))
    nom_lines = {x[1] for x in oi if x[2].lower().startswith("nom")}
    for me, mat, typ, tot, rb, mk in oi:
        v = oi_by[me][mat]
        v[0] += tot; v[1] += rb; v[2] += mk
    rep = R.repurchases()
    out["repurchases"] = rep
    sub_lsap = bool(sw.get("bond_maturities_subtract_lsap", True))
    mats = []
    for mat in lines:
        prior = [s for s in snaps if s < mat]
        if not prior or mat not in oi_by[prior[-1]]:
            continue
        s0 = prior[-1]
        mk = oi_by[s0][mat][2]
        rp = sum(f for d, st, b, f in rep if b == mat and s0 < st <= mat)
        held = sum(v for dd, v in ev.get(mat, {}).items() if dd <= mat) if mat in ev else 0.0
        amt = mk - rp - (held if sub_lsap else 0.0)
        pay = _pay_day(R, mat, bdset)
        mats.append({"maturity": mat, "pay": pay, "market_prev_month_end": mk, "snapshot": s0, "repurchases_after": round(rp, 1),
                     "rbnz_lsap": round(held, 1), "amount": round(amt, 1), "nominal": mat in nom_lines})
    out["bond_maturities"] = mats
    # 3.1 flujo fiscal implícito (residuo), por fecha de liquidación
    dsc = {d: sc[d] - sc[p] for p, d in zip(days, days[1:]) if d in sc and p in sc}
    debt: Dict[str, float] = defaultdict(float)
    for d, v in iss_bond.items():
        debt[d] -= v
    for d, v in iss_b.items():
        debt[d] -= v
    for d, v in mat_b.items():
        debt[_pay_day(R, d, bdset)] += v
    for r in mats:
        debt[r["pay"]] += r["amount"]
    repurchases_daily: Dict[str, float] = defaultdict(float)
    for _, settlement, _, amount in rep:
        repurchases_daily[settlement] += amount
    out["repurchases_daily"] = sorted(repurchases_daily.items())
    resid = {d: dsc[d] - (book[d] - book[p]) - debt.get(d, 0.0)
             - lgfa_daily.get(d, 0.0) - repurchases_daily.get(d, 0.0)
             for p, d in zip(days, days[1:]) if d in dsc}
    out["residual_daily"] = sorted((d, round(v, 3)) for d, v in resid.items())
    out["residual_weeks"] = fiscal_weeks(resid, days, cfg)
    out["residual_weekly"] = [(w["date"], w["value"]) for w in out["residual_weeks"]]
    out["residual_voting_weeks"] = [(w["date"], w["value"]) for w in out["residual_weeks"] if w["votes"]]
    out["debt_daily"] = sorted(debt.items())
    # 3.3 contribución neta de las letras = vencimientos − emisión (diaria y semanal)
    tn: Dict[str, float] = defaultdict(float)
    for d, v in mat_b.items():
        tn[_pay_day(R, d, bdset)] += v
    for d, v in iss_b.items():
        tn[d] -= v
    out["tbill_net_daily"] = sorted((d, round(v, 3)) for d, v in tn.items() if d <= last)
    # 3.6 NZGB nominales en circulación (perímetro D30 P1): último fin de mes + emisión − vencimientos − recompras, semanal
    nom_iss: Dict[str, float] = defaultdict(float)
    for d, m, a, k, st in T["bonds"]:
        if k == "nominal" or (k == "html" and m in nom_lines):
            nom_iss[st or R.bd_add(d, 3)] += a
    for d, s, m, a, k in synd:
        if k.lower().startswith("nom"):
            nom_iss[s] += a
    nom_mat: Dict[str, float] = defaultdict(float)
    for r in mats:
        if r["nominal"]:
            nom_mat[r["pay"]] += r["market_prev_month_end"] - r["repurchases_after"]  # stock: todo el nominal vencido sale (también la parte del RBNZ)
    rep_d: Dict[str, float] = defaultdict(float)
    for d, st, b, f in rep:
        if b in nom_lines:
            rep_d[st] += f
    out_w = []
    if snaps:
        tot_nom = {s: sum(v[0] for k, v in oi_by[s].items() if k in nom_lines) for s in snaps}
        weeks = sorted({min(week_end(d), last) for d in days if d >= "2021-01-01"})
        for w in weeks:
            base = [s for s in snaps if s < w]
            if not base:
                continue
            s0 = base[-1]
            lvl = tot_nom[s0] + sum(v for d, v in nom_iss.items() if s0 < d <= w) - sum(v for d, v in nom_mat.items() if s0 < d <= w) \
                - sum(v for d, v in rep_d.items() if s0 < d <= w)
            out_w.append((w, round(lvl, 1)))
        out["onissue_last_snapshot"] = snaps[-1]
    out["nzgb_outstanding_weekly"] = out_w
    # 5 hipoteca especial 2 años aproximada (diaria): swap 2A del día + media de (B21 2A − media mensual swap 2A) de los 12 meses anteriores
    try:
        b21 = R.b21_2y() if os.path.exists(R.p("B21.xlsx")) else {}
        swd = R.b2("INM.DS02.NZZC")
    except Exception as e:  # noqa
        b21, swd = {}, {}
        out["errors"].append("mortgage: %s" % e)
    swm = defaultdict(list)
    for d, v in swd.items():
        swm[d[:7]].append(v)
    swm = {m: sum(v) / len(v) for m, v in swm.items()}
    mort, margins = [], {}
    for d in sorted(swd):
        if d < "2022-01-01":
            continue
        m = d[:7]
        if m not in margins:
            # los 12 últimos meses PASADOS con B21 publicado (si el B21 del mes anterior aún no ha salido, la ventana empieza un mes antes)
            past, k = [], m
            for _ in range(15):
                k = prev_month(k)
                if k in b21 and k in swm:
                    past.append(b21[k] - swm[k])
                if len(past) == 12:
                    break
            margins[m] = sum(past) / 12 if len(past) == 12 else None
        if margins[m] is not None:
            mort.append((d, round(swd[d] + margins[m], 4)))
    out["mortgage_2y_approx"] = mort
    out["mortgage_margin"] = {m: round(v, 4) for m, v in margins.items() if v is not None}
    out["b21_2y"] = sorted(b21.items())
    return out


# ═══════════════════════ The Treasury · residual cash del núcleo de la Corona (referencia B) ═══════════════════════
TREASURY_FSG_PAGE = "https://www.treasury.govt.nz/publications/financial-statements-government"
_MONTHS_EN = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}


def treasury_statement_links(html: str) -> List[Tuple[str, str]]:
    """[(fin del periodo ISO, url de la página)] de los estados financieros mensuales (interim) listados en la página de la Treasury."""
    out = []
    for h in sorted(set(re.findall(r'href="(/publications/month-end/interim-financial-statements-government-new-zealand-[^"]+)"', html))):
        m = re.search(r"ended-(\d{1,2})-([a-z]+)-(\d{4})$", h)
        if m and m.group(2) in _MONTHS_EN:
            out.append(("%s-%02d-%02d" % (m.group(3), _MONTHS_EN[m.group(2)], int(m.group(1))), "https://www.treasury.govt.nz" + h))
    return sorted(out)


def treasury_xlsx_link(html: str) -> Optional[str]:
    m = re.search(r'href="(/sites/default/files/[^"]+fsgnz[^"]+\.xlsx)"', html)
    return "https://www.treasury.govt.nz" + m.group(1) if m else None


def parse_residual_cash_xlsx(path: str) -> Optional[float]:
    """«FI Residual Cash»: primera cifra de la fila «Core Crown residual cash surplus / (deficit)» = real acumulado del año fiscal (NZ$m)."""
    wb = openpyxl.load_workbook(path, data_only=True)
    if "FI Residual Cash" not in wb.sheetnames:
        return None
    for r in wb["FI Residual Cash"].iter_rows(values_only=True):
        cells = list(r)
        for i, c in enumerate(cells):
            if isinstance(c, str) and c.strip().lower().startswith("core crown residual cash surplus"):
                for x in cells[i + 1:]:
                    v = num(x)
                    if v is not None:
                        return v
    return None


def residual_cash_monthly(ytd: Dict[str, float]) -> List[Tuple[str, float]]:
    """flujo del mes = acumulado del año fiscal (julio–junio) − acumulado del mes anterior; julio = su propio acumulado."""
    out = []
    for d in sorted(ytd):
        if d[5:7] == "07":
            out.append((d, ytd[d]))
            continue
        pm = prev_month(d[:7])
        prev = [v for dd, v in ytd.items() if dd[:7] == pm]
        if prev:
            out.append((d, round(ytd[d] - prev[0], 1)))
    return out
