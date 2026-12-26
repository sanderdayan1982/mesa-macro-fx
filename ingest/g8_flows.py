"""Lote 2 y 3 (orden de Sander, 26-dic-2026) · data/mesa/g8_flows.json: la tabla principal de /mesa/, en inglés.

MMT/Mosler, efecto sobre las reservas (+ inyecta, − drena), moneda local (bn) y % del PIB:
  spending − taxes            activos financieros netos del sector privado (los CREA el gasto)
+ debt management             amortizaciones − emisión: un canje de reservas por deuda, no quita riqueza
= Treasury effect             −Δ caja del Tesoro
+ central-bank operations     medidas en su balance o en sus operaciones
+ other factors               billetes, cuentas extranjeras… = RESIDUO, siempre a la vista
= Δ reserves
Las ocho en la semana que acaba en su última fecha de reservas con dato del Tesoro. Lo que no se mide dice por qué: nunca un 0 inventado.
No vota, no cambia ningún régimen y no usa datos nuevos: solo lo ya archivado por la mesa."""
from __future__ import annotations

import csv
import json
import os
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCYS = ("usd", "eur", "gbp", "jpy", "chf", "cad", "aud", "nzd")
Series = Dict[str, float]


def _json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _shift(d: str, days: int) -> str:
    return (date.fromisoformat(d) + timedelta(days=days)).isoformat()


class Desk:
    """Series archivadas de una divisa, en bn de moneda local."""

    def __init__(self, ccy: str, root: str):
        self.ccy, self.root = ccy, root
        self.blk = {b: _json(os.path.join(root, "data", ccy, b + ".json")) for b in ("central_bank", "fiscal")}
        self.div = 10.0 if ccy == "jpy" else 1000.0  # JPY en 100 m; las demás en millones

    def entry(self, block: str, key: str) -> dict:
        for sec in ("derived", "series"):
            e = (self.blk[block].get(sec) or {}).get(key)
            if isinstance(e, dict):
                return e
        return {}

    def js(self, block: str, key: str) -> Series:
        h = self.entry(block, key).get("history") or {}
        return {d: v / self.div for d, v in zip(h.get("dates") or [], h.get("values") or []) if isinstance(v, (int, float))}

    def csv(self, name: str) -> Series:
        out: Series = {}
        try:
            with open(os.path.join(self.root, "history", self.ccy, name + ".csv"), encoding="utf-8") as fh:
                for row in csv.reader(fh):
                    try:
                        date.fromisoformat(row[0])
                        out[row[0]] = float(row[1]) / self.div
                    except (ValueError, IndexError):
                        continue
        except OSError:
            pass
        return out


# ── tres formas de medir una ventana (start, end] ──
def level(s: Series, start: str, end: str) -> Optional[float]:
    """Δ de un saldo: última observación en cada extremo, con 4 días de margen por festivos."""
    def at(d: str) -> Optional[float]:
        for k in range(5):
            if _shift(d, -k) in s:
                return s[_shift(d, -k)]
        return None
    a, b = at(start), at(end)
    return None if a is None or b is None else b - a


def daily(s: Series, start: str, end: str) -> Optional[float]:
    """Suma de un flujo diario; la serie debe cubrir la ventana por los dos lados."""
    if not s or min(s) > _shift(start, 4) or max(s) < _shift(end, -4):
        return None
    return sum(v for d, v in s.items() if start < d <= end)


def weekly(s: Series, start: str, end: str) -> Optional[float]:
    """Suma de semanas completas; si falta una, no hay suma."""
    n = round((date.fromisoformat(end) - date.fromisoformat(start)).days / 7)
    vals = [v for d, v in s.items() if start < d <= end]
    return sum(vals) if len(vals) == n and end in s else None


def _sum(*parts: Optional[float]) -> Optional[float]:
    return None if any(p is None for p in parts) else sum(parts)


def _minus(s: Series) -> Series:
    return {d: -v for d, v in s.items()}


def _combine(a: Series, b: Series, sign: float) -> Series:
    return {d: a[d] + sign * b[d] for d in a if d in b}


Fn = Callable[[str, str], Optional[float]]


def _legs(ccy: str, D: Desk) -> dict:
    """reserves (saldo) · net (gasto − impuestos) · debt · treasury (−Δ caja) · cb. Cada pata es una función de (start, end)."""
    C, F = "central_bank", "fiscal"
    none: Fn = lambda a, b: None
    if ccy == "usd":
        wd, dep = D.csv("DTS:tot_wd_tx"), D.csv("DTS:tot_dep_tx")
        iss, red = D.csv("DTS:debt_issues"), D.csv("DTS:debt_redemptions")
        debt = _combine(red, iss, -1.0)
        opn, cls = D.csv("DTS:tga_open"), D.csv("DTS:tga_close")
        tre = _combine(opn, cls, -1.0)
        net = _combine(tre, debt, -1.0)
        soma, mbs, rrp = D.csv("TREAST"), D.csv("WSHOMCB"), D.csv("RRPONTTLD")
        return {"reserves": D.csv("WRBWFRBL"), "net": lambda a, b: daily(net, a, b), "debt": lambda a, b: daily(debt, a, b),
                "treasury": lambda a, b: daily(tre, a, b), "through": max(tre, default=None),
                "cb": lambda a, b: _sum(level(soma, a, b), level(mbs, a, b), level(_minus(rrp), a, b)), "cb_what": "Treasuries + MBS held, less ON RRP"}
    if ccy == "eur":
        gov, bonds = D.csv("ILM.W.U2.C.L050100.U2.EUR"), D.csv("ILM.W.U2.C.A070100.U2.EUR")
        mro, ltro = D.csv("ILM.W.U2.C.A050100.U2.EUR"), D.csv("ILM.W.U2.C.A050200.U2.EUR")
        ni = D.csv("net_issuance_private_weekly")
        return {"reserves": D.csv("ILM.D.U2.C.EXLIQ.U2.EUR"), "net": none, "debt": lambda a, b: weekly(ni, a, b),
                "treasury": lambda a, b: level(_minus(gov), a, b), "through": max(gov, default=None),
                "cb": lambda a, b: _sum(level(bonds, a, b), level(mro, a, b), level(ltro, a, b)), "cb_what": "APP + PEPP bonds, MRO, LTRO",
                "net_why": "NOT APPLICABLE: no single euro Treasury", "debt_apart": True}
    if ccy == "gbp":
        res, fx = D.csv("exchequer_residual_weekly"), D.js(F, "fiscal_flow_ex_financing_weekly")
        parts = [D.js(C, k) for k in ("str_lending", "iltr", "apf_loan", "tfsme")]
        return {"reserves": D.js(C, "reserves"), "net": lambda a, b: weekly(fx, a, b), "treasury": lambda a, b: weekly(res, a, b),
                "debt": None, "through": max(fx, default=None), "est": True, "est_why": "Exchequer flow = residual of the BoE balance sheet",
                "cb": lambda a, b: _sum(*[level(p, a, b) for p in parts]), "cb_what": "STR, ILTR, APF loan, TFSME"}
    if ccy == "jpy":
        t, p1 = D.js(F, "fiscal_flow_daily"), D.js(F, "treasury_ex_issuance_daily")
        ops = D.js(C, "ops_subtotal_daily")
        return {"reserves": D.js(C, "cab_daily"), "net": lambda a, b: daily(p1, a, b), "debt": None, "treasury": lambda a, b: daily(t, a, b),
                "through": max(t, default=None), "est": True, "est_why": "Treasury flow less debt sales: also holds other official accounts", "cb": lambda a, b: daily(ops, a, b), "cb_what": "BoJ market operations, excl. Loan Support Program"}
    if ccy == "chf":
        ni, ops = D.csv("net_issuance_private_daily"), D.csv("ops_net_daily")
        sight = D.csv("snbgwdchfsgw:GI")
        return {"reserves": sight, "net": none, "debt": lambda a, b: daily(ni, a, b), "treasury": none, "through": max(sight, default=None),
                "cb": lambda a, b: daily(ops, a, b), "cb_what": "SNB repos and SNB Bills", "debt_apart": True,
                "net_why": "NOT PUBLISHED WEEKLY: Confederation cash is monthly", "cb_why": "SNB operations are published about a month late"}
    if ccy == "cad":
        t, pr = D.js(F, "fiscal_flow_weekly_valet"), D.js(F, "net_issuance_principal_5d")
        parts = [D.js(C, k) for k in ("liquidity_repos", "sovereign_bonds", "mortgage_bonds")] + [_minus(D.js(C, "reverse_repo"))]
        debt = {d: pr[d] for d in t if d in pr}
        return {"reserves": D.js(C, "reserves"), "net": None, "debt": lambda a, b: weekly(debt, a, b), "treasury": lambda a, b: weekly(t, a, b),
                "through": max(debt, default=None), "cb": lambda a, b: _sum(*[level(p, a, b) for p in parts]), "cb_what": "repos, GoC and mortgage bonds, less reverse repo"}
    if ccy == "aud":
        t, p1 = D.js(F, "fiscal_flow_weekly"), D.js(F, "fiscal_flow_net_approx")
        inv = D.js(C, "aud_investments")
        return {"reserves": D.js(C, "reserves"), "net": lambda a, b: weekly(p1, a, b), "debt": None, "treasury": lambda a, b: weekly(t, a, b),
                "through": max(p1, default=None), "cb": lambda a, b: level(inv, a, b), "cb_what": "bonds held outright and repo"}
    if ccy == "nzd":
        res, ni = D.js(F, "govt_cash_influence_residual"), D.csv("net_issuance_private_daily")
        done = D.entry(F, "govt_cash_influence_residual_4w").get("date") or ""  # solo semanas completas
        res = {d: v for d, v in res.items() if d <= done}
        omo, fxs = D.js(C, "omo_outstanding"), D.js(C, "fx_swap_active")
        return {"reserves": D.js(C, "settlement_cash_daily"), "net": lambda a, b: weekly(res, a, b), "debt": lambda a, b: daily(ni, a, b),
                "treasury": None, "through": max(res, default=None), "est": True, "est_why": "Crown flow implied from settlement cash",
                "cb": lambda a, b: _sum(level(omo, a, b), level(fxs, a, b)), "cb_what": "OMO and FX swaps"}
    raise ValueError(ccy)


def _window(L: dict, start: str, end: str) -> dict:
    """Las cinco columnas en una ventana. La pata que falte de la identidad (net, debt o treasury = None) sale de las otras dos."""
    v = {k: (L[k](start, end) if L.get(k) else None) for k in ("net", "debt", "treasury", "cb")}
    if L.get("net") is None:
        v["net"] = _sum(v["treasury"], None if v["debt"] is None else -v["debt"])
    elif L.get("debt") is None:
        v["debt"] = _sum(v["treasury"], None if v["net"] is None else -v["net"])
    elif L.get("treasury") is None:
        v["treasury"] = _sum(v["net"], v["debt"])
    v["reserves"] = level(L["reserves"], start, end)
    v["other"] = _sum(v["reserves"], None if v["treasury"] is None else -v["treasury"], None if v["cb"] is None else -v["cb"])
    return v


def _cell(v: Optional[float], gdp: float) -> Optional[dict]:
    return None if v is None else {"bn": round(v, 3), "gdp": round(v / gdp * 100.0, 3)}


def flows(ccy: str, root: str, gdp: float) -> dict:
    D = Desk(ccy, root)
    L = _legs(ccy, D)
    ends = [x for x in (max(L["reserves"], default=None), L["through"]) if x]
    if len(ends) < 2:
        return {"ccy": ccy.upper(), "status": "NO DATA"}
    limit = min(ends)
    end = max((d for d in L["reserves"] if d <= limit), default=None)
    if not end or (date.fromisoformat(limit) - date.fromisoformat(end)).days > 4:
        return {"ccy": ccy.upper(), "status": "NO DATA"}
    if ccy in ("nzd", "gbp", "cad", "aud") and end != limit:  # semanas publicadas con su propia fecha
        end = limit
    wk = _window(L, _shift(end, -7), end)
    q = _window(L, _shift(end, -91), end)
    out = {"ccy": ccy.upper(), "status": "OK", "from": _shift(end, -7), "to": end, "week": {k: _cell(v, gdp) for k, v in wk.items()},
           "quarter": {k: _cell(q[k], gdp) for k in ("net", "treasury", "reserves")}, "cb_what": L["cb_what"], "est": bool(L.get("est")), "est_why": L.get("est_why")}
    if L.get("debt_apart"):
        out["debt_apart"] = True
    why = {k: L.get(k + "_why") for k in ("net", "cb") if wk[k] is None and L.get(k + "_why")}
    if why:
        out["why"] = why
    if ccy == "eur":
        miss = [x["label"] for x in (_json(os.path.join(root, "data", "eur", "quality.json")).get("series_freshness") or {}).get("late_series", [])
                if str(x.get("key", "")).startswith("issuance_")]
        if miss:
            out["debt_partial"] = "PARTIAL: missing " + ", ".join(miss)
    return out


# ── por qué el régimen dice lo que dice ──
def reason(r: dict) -> str:
    """Una frase: puntuación, cortes que valen ahora y distancia al más cercano. Lee regime.json; no calcula ningún voto."""
    st, cuts = r.get("state") or {}, r.get("cuts") or {}
    s, reg = st.get("effective_score"), r.get("confirmed") or r.get("regime")
    if reg == "NO SIGNAL":
        return "NO SIGNAL: " + (r.get("coverage_note") or "not enough data to vote")
    need = ("injection_enter", "injection_exit", "drain_enter", "drain_exit")
    if not isinstance(s, (int, float)) or any(not isinstance(cuts.get(k), (int, float)) for k in need):
        return "score not published"
    if st.get("confirmed") and st["confirmed"] != reg:
        return "%s: the score (%+.2f) falls in the %s band, but the measured flow has the opposite sign, so it does not vote" % (reg, s, st["confirmed"])
    if reg == "NEUTRAL":
        up, dn = cuts["injection_enter"] - s, s - cuts["drain_enter"]
        near = ("%.2f below INJECTION" % up) if up <= dn else ("%.2f above DRAIN" % dn)
        tail = " · waiting for confirmation of " + str(st["candidate"]) if st.get("candidate") and st["candidate"] != "NEUTRAL" else ""
        return "NEUTRAL: score %+.2f, between DRAIN (%+.2f) and INJECTION (%+.2f); %s%s" % (s, cuts["drain_enter"], cuts["injection_enter"], near, tail)
    lo = cuts["injection_exit"] if reg == "INJECTION" else cuts["drain_exit"]
    return "%s: score %+.2f; back to NEUTRAL %s %+.2f" % (reg, s, "below" if reg == "INJECTION" else "above", lo)


def reasons(ccy: str, root: str) -> dict:
    R = _json(os.path.join(root, "data", ccy, "regime.json")).get("regimes") or {}
    return {k: reason(R[k]) for k in ("central_bank", "fiscal") if isinstance(R.get(k), dict)}


# ── intereses que el Tesoro paga al sector privado ──
INTEREST = {
    "usd": ("csv", "DTS:W_Interest_on_Treasury_Securities", False, "DTS cash: interest on Treasury securities"),
    "eur": ("csv", "coupons_paid_all", True, "DE and EU bonds only"),
    "gbp": ("csv", "coupons_private_paid", True, "gilt coupons, excluding gilts held by the BoE"),
    "jpy": ("js", "coupons_jgb_net", True, "JGB coupons, excluding JGBs held by the BoJ"),
    "chf": ("js", "coupons_market_paid", True, "Confederation bond coupons to market holders"),
    "cad": ("csv", "bond_coupons_net_daily", True, "GoC coupons, excluding bonds held by the BoC"),
    "aud": ("csv", "tb_coupons_net_daily", True, "Treasury Bond coupons, excluding bonds held by the RBA"),
}


def interest(ccy: str, root: str, gdp: float, today: str) -> dict:
    row = {"ccy": ccy.upper()}
    if ccy not in INTEREST:
        return dict(row, status="NOT MEASURED", what="the desk does not archive NZGB coupons already paid")
    kind, key, est, what = INTEREST[ccy]
    D = Desk(ccy, root)
    s = {d: v for d, v in (D.csv(key) if kind == "csv" else D.js("fiscal", key)).items() if d <= today}
    row.update(est=est, what=what, partial=ccy == "eur")
    for name, days in (("w13", 91), ("w52", 364)):
        start = _shift(today, -days)
        covered = bool(s) and min(s) <= _shift(start, 7)
        v = sum(x for d, x in s.items() if d > start) if covered else None
        row[name] = _cell(v, gdp) if ccy != "eur" else (None if v is None else {"bn": round(v, 3), "gdp": None})
    row["since"] = min(s, default=None)
    row["status"] = "OK" if row["w13"] or row["w52"] else "NOT MEASURED"
    return row


# ── ¿depende el ranking de las fechas? ──
def date_check(root: str) -> dict:
    """Mismo Δ13 semanas con las ocho cortadas en la fecha más antigua del ranking. Solo avisa; el ranking no cambia."""
    J = _json(os.path.join(root, "data", "mesa", "jefe.json"))
    rk = [x for x in J.get("ranking") or [] if x.get("as_of")]
    if len(rk) < 2:
        return {"status": "NO DATA"}
    from . import jefe as JF
    _, S = JF.load_series(root)
    common = min(x["as_of"] for x in rk)
    growth = {}
    for x in rk:
        s = S.get(x["ccy"].lower()) or []
        a, b = JF._asof(s, _shift(common, -91), 10), JF._asof(s, common, 10)
        if a and b is not None:
            growth[x["ccy"]] = (b - a) / abs(a) * 100.0
    order = sorted(growth, key=lambda c: -growth[c])
    moved = [{"ccy": x["ccy"], "rank": x["rank"], "same_date": order.index(x["ccy"]) + 1} for x in rk
             if x["ccy"] in order and abs(order.index(x["ccy"]) + 1 - x["rank"]) >= 2]
    return {"status": "OK", "oldest": common, "newest": max(x["as_of"] for x in rk), "moved": moved}


def build(root: str = ROOT, today: Optional[str] = None) -> dict:
    today = today or datetime.now(timezone.utc).date().isoformat()
    G = _json(os.path.join(root, "config", "gdp.json"))
    if not G:
        G = _json(os.path.join(ROOT, "config", "gdp.json"))
    gdp = G["bn"]
    rows, ints, why = [], [], {}
    for c in CCYS:
        try:
            rows.append(flows(c, root, gdp[c]))
        except Exception as e:  # una divisa rota no borra las otras siete
            rows.append({"ccy": c.upper(), "status": "NO DATA", "error": str(e)[:160]})
        try:
            ints.append(interest(c, root, gdp[c], today))
        except Exception as e:
            ints.append({"ccy": c.upper(), "status": "NOT MEASURED", "error": str(e)[:160]})
        why[c.upper()] = reasons(c, root)
    try:
        dates = date_check(root)
    except Exception as e:
        dates = {"status": "NO DATA", "error": str(e)[:160]}
    return {"schema": "g8_flows/1", "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "gdp_year": G["year"],
            "rows": rows, "reasons": why, "interest": ints, "ranking_dates": dates}


def write(root: str = ROOT) -> dict:
    out = build(root)
    p = os.path.join(root, "data", "mesa", "g8_flows.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return out


if __name__ == "__main__":
    write()
