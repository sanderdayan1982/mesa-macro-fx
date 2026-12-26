"""Tabla de las ocho de /mesa/ (data/g8/flows.json), en inglés. Orden de Sander, 26-dic-2026; auditoría de Astra del mismo día.

MMT/Mosler, efecto sobre las reservas (+ inyecta, − drena), moneda local (bn) y % del PIB:
  net fiscal cash flow        gasto − impuestos en caja: aproxima los activos financieros netos del sector NO gubernamental (incluye al exterior)
+ debt management             amortizaciones − emisión: un canje de reservas por deuda
= Treasury effect             −Δ caja del Tesoro
+ central-bank operations     medidas en su balance o en sus operaciones
+ other factors               cierra la suma; se dice qué parte está identificada y cuál no
= Δ reserves
Tres relojes separados: semana contable de cada divisa · última caja diaria · corte común de las ocho (la única base de «vs G8»).
Cada celda dice si es OBSERVED, DERIVED, ESTIMATED o CIRCULAR (estimada desde las propias reservas) y su estado. Un hueco nunca se suma como 0: la celda queda sin cifra y con el motivo.
No vota, no cambia ningún régimen y no da dirección a ninguna divisa. Lo genera UN solo proceso: .github/workflows/mesa-g8.yml."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Set

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCYS = ("usd", "eur", "gbp", "jpy", "chf", "cad", "aud", "nzd")
Series = Dict[str, float]
OBS, DER, EST, CIR = "OBSERVED", "DERIVED", "ESTIMATED", "CIRCULAR"
MAX_LAG = 7  # días: una semana de publicación; más viejo no entra en la comparación de las ocho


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


# ── medir una ventana (start, end] ──
def _cell(v: Optional[float], kind: str, status: str = "COMPLETE", why: str = "") -> dict:
    out = {"bn": None if v is None else round(v, 3), "kind": kind, "status": status}
    if why:
        out["why"] = why
    return out


def _na(kind: str, why: str, status: str = "NA") -> dict:
    return _cell(None, kind, status, why)


def _at(s: Series, d: str) -> Optional[str]:
    """Última observación en d o hasta 4 días antes (festivos)."""
    return next((_shift(d, -k) for k in range(5) if _shift(d, -k) in s), None)


def level(s: Series, start: str, end: str, kind: str = OBS) -> dict:
    """Δ de un saldo entre los dos extremos."""
    if not s:
        return _na(kind, "no data")
    a, b = _at(s, start), _at(s, end)
    if b is None:
        return _na(kind, "last value " + max(s), "STALE") if max(s) < end else _na(kind, "no value near " + end, "PARTIAL")
    if a is None:
        return _na(kind, "archive starts " + min(s)) if min(s) > start else _na(kind, "no value near " + start, "PARTIAL")
    return _cell(s[b] - s[a], kind)


def daily(s: Series, start: str, end: str, closed: Set[str] = frozenset(), kind: str = OBS) -> dict:
    """Suma de un flujo diario. Se espera un dato por día laborable que no esté en `closed`; si falta uno, no hay suma."""
    if not s:
        return _na(kind, "no data")
    days = [_shift(start, k) for k in range(1, (date.fromisoformat(end) - date.fromisoformat(start)).days + 1)]
    want = [d for d in days if date.fromisoformat(d).weekday() < 5 and d not in closed]
    miss = [d for d in want if d not in s]
    if miss and min(s) > want[0]:
        return _na(kind, "archive starts " + min(s))
    if miss and miss == [d for d in want if d > max(s)]:
        return _na(kind, "last value " + max(s), "STALE")
    if miss:
        return _na(kind, "%d of %d sessions missing: %s" % (len(miss), len(want), ", ".join(miss[:3])), "PARTIAL")
    return _cell(sum(v for d, v in s.items() if start < d <= end), kind)


def weekly(s: Series, start: str, end: str, kind: str = OBS) -> dict:
    """Suma de semanas completas; si falta una, no hay suma."""
    if not s:
        return _na(kind, "no data")
    n = round((date.fromisoformat(end) - date.fromisoformat(start)).days / 7)
    want = [_shift(end, -7 * k) for k in range(n)]
    miss = [d for d in want if d not in s]
    if not miss:
        return _cell(sum(s[d] for d in want), kind)
    if min(s) > want[-1] and all(d < min(s) for d in miss):
        return _na(kind, "archive starts " + min(s))
    if max(s) < end:
        return _na(kind, "last value " + max(s), "STALE")
    return _na(kind, "%d of %d weeks missing: %s" % (len(miss), n, ", ".join(sorted(miss)[:3])), "PARTIAL")


def add(kind: str, *cells: dict) -> dict:
    """Suma de celdas (signo ya puesto). Si una falta, falta el total y se dice por qué."""
    bad = next((c for c in cells if c["bn"] is None), None)
    if bad:
        return _na(kind, bad.get("why", ""), bad["status"])
    return _cell(sum(c["bn"] for c in cells), kind)


def neg(c: dict) -> dict:
    return dict(c, bn=None if c["bn"] is None else -c["bn"])


def _minus(s: Series) -> Series:
    return {d: -v for d, v in s.items()}


def _combine(a: Series, b: Series, sign: float) -> Series:
    return {d: a[d] + sign * b[d] for d in a if d in b}


def fed_holidays(year: int) -> Set[str]:
    """Festivos de la Reserva Federal (https://www.federalreserve.gov/aboutthefed/k8.htm): si cae en sábado no se traslada; en domingo pasa al lunes."""
    def nth(month: int, weekday: int, n: int) -> date:
        d = date(year, month, 1)
        return d + timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    may = date(year, 5, 31)
    fixed = [d + timedelta(days=1) if d.weekday() == 6 else d for d in (date(year, 1, 1), date(year, 6, 19), date(year, 7, 4), date(year, 11, 11), date(year, 12, 25))]
    moving = [nth(1, 0, 3), nth(2, 0, 3), may - timedelta(days=may.weekday()), nth(9, 0, 1), nth(10, 0, 2), nth(11, 3, 4)]
    return {d.isoformat() for d in fixed + moving}


def us_closed(opn: Series, cls: Series) -> Set[str]:
    """Días sin sesión del Tesoro: han de ser festivo federal Y además enlazar los saldos. Que dos saldos coincidan no prueba por sí solo que no hubo actividad."""
    linked = chain_closed(opn, cls)
    return {d for y in {int(x[:4]) for x in linked} for d in fed_holidays(y)} & linked


def chain_closed(opn: Series, cls: Series) -> Set[str]:
    """Días entre dos sesiones cuyo saldo final e inicial coinciden. Condición necesaria, no suficiente: ver us_closed()."""
    ds, out = sorted(set(opn) & set(cls)), set()
    for a, b in zip(ds, ds[1:]):
        if abs(cls[a] - opn[b]) < 0.0015:
            d = _shift(a, 1)
            while d < b:
                out.add(d)
                d = _shift(d, 1)
    return out


def jp_closed(root: str) -> Set[str]:
    c = _json(os.path.join(root, "config", "jpy.json")).get("calendar") or {}
    return {d for k, v in c.items() if k.startswith("jp_holidays_") and isinstance(v, list) for d in v}


# ── las patas de cada divisa ──
def _legs(ccy: str, D: Desk) -> dict:
    """reserves (saldo) y, como funciones de (start, end), net · debt · treasury · cb · factors. La pata ausente sale de las otras dos."""
    C, F = "central_bank", "fiscal"
    if ccy == "usd":
        opn, cls = D.csv("DTS:tga_open"), D.csv("DTS:tga_close")
        off = us_closed(opn, cls)
        debt, tre = _combine(D.csv("DTS:debt_redemptions"), D.csv("DTS:debt_issues"), -1.0), _combine(opn, cls, -1.0)
        soma, mbs, rrp = D.csv("TREAST"), D.csv("WSHOMCB"), _minus(D.csv("RRPONTTLD"))
        notes, frepo = _minus(D.csv("WLFN")), _minus(D.csv("WLRRAFOIAL"))
        return {"instrument": "reserve balances, Wednesday level", "reserves": D.csv("WRBWFRBL"), "through": max(tre, default=None), "from_columns": ["net"], "sessions": sorted(tre),
                "debt": lambda a, b: daily(debt, a, b, off, DER), "treasury": lambda a, b: daily(tre, a, b, off),
                "cb": lambda a, b: add(DER, level(soma, a, b), level(mbs, a, b), level(rrp, a, b)), "cb_what": "Treasuries + MBS held, less ON RRP",
                "factors": [("banknotes", lambda a, b: level(notes, a, b)), ("foreign official repo", lambda a, b: level(frepo, a, b))]}
    if ccy == "eur":
        W = lambda k: D.csv("ILM.W.U2.C.%s.EUR" % k)
        gov, bonds, mro, ltro, ni = _minus(W("L050100.U2")), W("A070100.U2"), W("A050100.U2"), W("A050200.U2"), D.csv("net_issuance_private_weekly")
        notes, fgn = _minus(W("L010000.Z5")), _minus(W("L060000.U4"))
        no = "NOT APPLICABLE: no single euro Treasury"
        return {"instrument": "excess liquidity (current accounts + deposit facility − minimum reserves)", "reserves": D.csv("ILM.D.U2.C.EXLIQ.U2.EUR"),
                "through": max(gov, default=None), "net": lambda a, b: _na(DER, no), "debt": lambda a, b: weekly(ni, a, b, DER),
                "treasury": lambda a, b: level(gov, a, b), "debt_apart": True,
                "cb": lambda a, b: add(DER, level(bonds, a, b), level(mro, a, b), level(ltro, a, b)), "cb_what": "APP + PEPP bonds, MRO, LTRO",
                "factors": [("deposits of non-euro residents", lambda a, b: level(fgn, a, b)), ("banknotes", lambda a, b: level(notes, a, b))]}
    if ccy == "gbp":
        res, fx, notes = D.csv("exchequer_residual_weekly"), D.js(F, "fiscal_flow_ex_financing_weekly"), _minus(D.js(C, "notes_in_circulation"))
        parts = [D.js(C, k) for k in ("str_lending", "iltr", "apf_loan", "tfsme")]
        return {"instrument": "reserve balances at the BoE", "reserves": D.js(C, "reserves"), "through": max(fx, default=None),
                "net": lambda a, b: weekly(fx, a, b, CIR), "treasury": lambda a, b: weekly(res, a, b, CIR),
                "est_why": "the BoE does not publish the Exchequer balance weekly: it is what is left of its balance sheet",
                "cb": lambda a, b: add(DER, *[level(p, a, b) for p in parts]), "cb_what": "STR, ILTR, APF loan, TFSME",
                "factors": [("banknotes", lambda a, b: level(notes, a, b))]}
    if ccy == "jpy":
        off = jp_closed(D.root) or jp_closed(ROOT)
        t, p1, ops, notes = D.js(F, "fiscal_flow_daily"), D.js(F, "treasury_ex_issuance_daily"), D.js(C, "ops_subtotal_daily"), D.js(C, "banknotes_factor_daily")
        return {"instrument": "current account balances at the BoJ", "reserves": D.js(C, "cab_daily"), "through": max(t, default=None), "from_columns": ["net"],
                "net": lambda a, b: daily(p1, a, b, off, EST), "treasury": lambda a, b: daily(t, a, b, off),
                "est_why": "Treasury effect less auction settlements: it also holds FX intervention, other official accounts and debt sold outside auctions",
                "cb": lambda a, b: daily(ops, a, b, off, DER), "cb_what": "BoJ market operations, excl. Loan Support Program",
                "factors": [("banknotes", lambda a, b: daily(notes, a, b, off))]}
    if ccy == "chf":
        ni, ops, sight = D.csv("net_issuance_private_daily"), D.csv("ops_net_daily"), D.csv("snbgwdchfsgw:GI")
        no = "NOT PUBLISHED WEEKLY: Confederation cash is monthly"
        return {"instrument": "sight deposits of domestic banks, weekly average", "reserves": sight, "through": max(sight, default=None), "debt_apart": True,
                "net": lambda a, b: _na(DER, no), "treasury": lambda a, b: _na(OBS, no), "debt": lambda a, b: daily(ni, a, b, frozenset(), DER),
                "cb": lambda a, b: daily(ops, a, b, frozenset(), DER), "cb_what": "SNB repos and SNB Bills", "cb_why": "SNB operations are published about a month late"}
    if ccy == "cad":
        t, pr, notes = D.js(F, "fiscal_flow_weekly_valet"), D.js(F, "net_issuance_principal_5d"), _minus(D.js(C, "notes_in_circulation"))
        parts = [D.js(C, k) for k in ("liquidity_repos", "sovereign_bonds", "mortgage_bonds")] + [_minus(D.js(C, "reverse_repo"))]
        debt = {d: pr[d] for d in t if d in pr}
        return {"instrument": "settlement balances of Payments Canada members", "reserves": D.js(C, "reserves"), "through": max(debt, default=None), "net_kind": EST, "from_columns": ["net"],
                "debt": lambda a, b: weekly(debt, a, b, DER), "treasury": lambda a, b: weekly(t, a, b),
                "est_why": "change in the Government's BoC balance less auction settlements; cash held at commercial banks is not in it",
                "cb": lambda a, b: add(DER, *[level(p, a, b) for p in parts]), "cb_what": "repos, GoC and mortgage bonds, less reverse repo",
                "factors": [("banknotes", lambda a, b: level(notes, a, b))]}
    if ccy == "aud":
        t, p1, inv = D.js(F, "fiscal_flow_weekly"), D.js(F, "fiscal_flow_net_approx"), D.js(C, "aud_investments")
        notes, ovs, st = [_minus(D.js(C, k)) for k in ("notes_in_circulation", "overseas_deposits", "state_deposits")]
        return {"instrument": "exchange settlement balances at the RBA", "reserves": D.js(C, "reserves"), "through": max(p1, default=None), "from_columns": ["net"],
                "net": lambda a, b: weekly(p1, a, b, EST), "treasury": lambda a, b: weekly(t, a, b),
                "est_why": "change in the Government's RBA deposits less AOFM settlements",
                "cb": lambda a, b: level(inv, a, b), "cb_what": "bonds held outright and repo",
                "factors": [("banknotes", lambda a, b: level(notes, a, b)), ("overseas deposits", lambda a, b: level(ovs, a, b)), ("state deposits", lambda a, b: level(st, a, b))]}
    if ccy == "nzd":
        res, ni = D.js(F, "govt_cash_influence_residual"), D.csv("net_issuance_private_daily")
        done = D.entry(F, "govt_cash_influence_residual_4w").get("date") or ""  # solo semanas completas
        res = {d: v for d, v in res.items() if d <= done}
        omo, fxs = D.js(C, "omo_outstanding"), D.js(C, "fx_swap_active")
        return {"instrument": "settlement cash at the RBNZ", "reserves": D.js(C, "settlement_cash_daily"), "through": max(res, default=None), "from_columns": ["treasury"],
                "net": lambda a, b: weekly(res, a, b, CIR), "debt": lambda a, b: daily(ni, a, b, frozenset(), DER),
                "est_why": "the Crown flow is worked out from settlement cash itself",
                "cb": lambda a, b: add(DER, level(omo, a, b), level(fxs, a, b)), "cb_what": "OMO and FX swaps"}
    raise ValueError(ccy)


def _window(L: dict, start: str, end: str) -> dict:
    v = {k: L[k](start, end) for k in ("net", "debt", "treasury", "cb") if k in L}
    if "net" not in v:
        v["net"] = add(L.get("net_kind", DER), v["treasury"], neg(v["debt"]))
    elif "debt" not in v:
        v["debt"] = add(DER, v["treasury"], neg(v["net"]))
    elif "treasury" not in v:
        v["treasury"] = add(CIR, v["net"], v["debt"])
    if v["cb"]["bn"] is None and L.get("cb_why"):
        v["cb"]["why"] = L["cb_why"]
    v["reserves"] = level(L["reserves"], start, end)
    v["other"] = add(DER, v["reserves"], neg(v["treasury"]), neg(v["cb"]))
    return v


def _gdp(v: dict, gdp: float) -> dict:
    return {k: dict(c, gdp=None if c["bn"] is None else round(c["bn"] / gdp * 100.0, 3)) for k, c in v.items()}


def _factors(L: dict, other: dict, start: str, end: str) -> dict:
    """Qué hay dentro de «other factors»: lo identificado con dato propio y lo que queda sin explicar."""
    known = [{"what": n, "bn": c["bn"]} for n, c in ((n, f(start, end)) for n, f in L.get("factors") or []) if c["bn"] is not None]
    left = None if other["bn"] is None else round(other["bn"] - sum(x["bn"] for x in known), 3)
    return {"identified": known, "unexplained": left}


def _coverage(wk: dict, from_columns: List[str]) -> dict:
    """Dos controles que no se confunden: la suma cierra por construcción; aparte, cuántas columnas tienen fuente propia.
    No cuentan ni la que sale de restar las otras (from_columns) ni la reconstruida desde las propias reservas (CIRCULAR)."""
    legs = [k for k in ("net", "debt", "treasury", "cb", "reserves") if wk[k]["bn"] is not None]
    cir = [k for k in legs if wk[k]["kind"] == CIR]
    calc = [k for k in legs if k in from_columns and k not in cir]
    return {"identity": "CLOSES BY CONSTRUCTION" if wk["other"]["bn"] is not None else "OPEN: a leg is missing",
            "own": [k for k in legs if k not in cir and k not in calc], "from_columns": calc, "circular": cir, "legs": 5}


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
    wk, q = _window(L, _shift(end, -7), end), _window(L, _shift(end, -91), end)
    out = {"ccy": ccy.upper(), "status": "OK", "from": _shift(end, -7), "to": end, "instrument": L["instrument"], "week": _gdp(wk, gdp),
           "quarter": _gdp({k: q[k] for k in ("net", "treasury", "reserves")}, gdp), "cb_what": L["cb_what"], "est_why": L.get("est_why"),
           "factors": _factors(L, wk["other"], _shift(end, -7), end), "coverage": _coverage(wk, L.get("from_columns") or [])}
    if L.get("debt_apart"):
        out["debt_apart"] = True
    if L.get("sessions") and L["through"] > end:  # la caja diaria va por delante de la semana contable: reloj aparte
        out["latest"] = latest(L, gdp)
    if ccy == "eur":
        miss = [x["label"] for x in (_json(os.path.join(root, "data", "eur", "quality.json")).get("series_freshness") or {}).get("late_series", [])
                if str(x.get("key", "")).startswith("issuance_")]
        if miss:
            out["week"]["debt"].update(status="PARTIAL", why="missing " + ", ".join(miss))
    out["pace"] = pace(L, end, gdp)
    if ccy == "jpy":
        out["check"] = jpy_check(D)
    return out


def latest(L: dict, gdp: float) -> dict:
    """Última caja diaria: 5, 20 y 60 sesiones PUBLICADAS (un flujo de 0 es una sesión). Si entre ellas falta un día que no es festivo, no hay cifra."""
    days, rows = L["sessions"], []
    for n in (5, 20, 60):
        if len(days) <= n:
            break
        start, end = days[-n - 1], days[-1]
        w = {k: L[k](start, end) for k in ("debt", "treasury")}
        w["net"] = add(DER, w["treasury"], neg(w["debt"]))
        rows.append(dict(_gdp(w, gdp), sessions=n, start=start))
    return {"to": days[-1], "rows": rows}


def pace(L: dict, end: str, gdp: float) -> dict:
    """Flujo fiscal neto de 13 semanas frente a las 13 anteriores y a las mismas de hace un año. Descriptivo: ni corte ni voto."""
    def w(back: int) -> dict:
        e = _shift(end, -back)
        return _window(L, _shift(e, -91), e)["net"]
    return _gdp({"now": w(0), "previous": w(91), "year_ago": w(364)}, gdp)


def jpy_check(D: Desk) -> dict:
    """Error de la estimación japonesa frente a los pagos fiscales netos mensuales del BoJ. LOW si el error medio supera a lo que se mide."""
    off, day = D.js("fiscal", "net_fiscal_payments_monthly"), D.js("fiscal", "treasury_ex_issuance_daily")
    months = []
    for d in sorted(off):
        if day and min(day)[:7] < d[:7] < max(day)[:7]:
            months.append({"month": d[:7], "desk": round(sum(v for x, v in day.items() if x[:7] == d[:7]), 1), "official": round(off[d], 1)})
    if len(months) < 3:
        return {"confidence": "NOT TESTED", "months": months}
    err = sum(abs(m["desk"] - m["official"]) for m in months) / len(months)
    size = sum(abs(m["official"]) for m in months) / len(months)
    return {"confidence": "LOW" if err > size else "MEDIUM", "months": months, "mean_abs_error": round(err, 1), "mean_abs_official": round(size, 1),
            "official_3m": round(sum(m["official"] for m in months[-3:]), 1), "official_3m_span": months[-3]["month"] + " to " + months[-1]["month"]}


# ── las ocho con la misma fecha límite ──
def common_cut(root: str, rows: List[dict], gdp: dict) -> dict:
    """Δ reservas de las ocho cortadas en la fecha más antigua. «vs G8» solo existe con 8/8; con menos es PARTIAL UNIVERSE y no hay media."""
    tos = [r["to"] for r in rows if r.get("to")]
    if not tos:
        return {"status": "NO DATA", "n": {"week": 0, "quarter": 0}, "rows": []}
    alive = [t for t in tos if t >= _shift(max(tos), -2 * MAX_LAG)]  # una divisa parada no arrastra a las demás hacia atrás
    cut, out = min(alive), []
    for c in CCYS:
        s = _legs(c, Desk(c, root))["reserves"]
        d = max((x for x in s if x <= cut), default=None)
        lag = None if d is None else (date.fromisoformat(cut) - date.fromisoformat(d)).days
        row = {"ccy": c.upper(), "date": d, "lag": lag}
        for k, days in (("week", 7), ("quarter", 91)):
            v = level(s, _shift(d, -days), d) if d and lag <= MAX_LAG else _na(OBS, "too old: last value %s" % d, "STALE")
            row[k] = _gdp({"x": v}, gdp[c])["x"]
        out.append(row)
    n = {}
    for k in ("week", "quarter"):
        got = [r[k]["gdp"] for r in out if r[k]["gdp"] is not None]
        n[k] = len(got)
        if len(got) == len(CCYS):
            m = sum(got) / len(got)
            for r in out:
                r[k]["vs_g8"] = round(r[k]["gdp"] - m, 3)
    return {"status": "COMPLETE" if min(n.values()) == len(CCYS) else "PARTIAL UNIVERSE", "cut": cut, "n": n, "of": len(CCYS), "rows": out}


def peers(rows: List[dict]) -> dict:
    """Flujo fiscal de 13 semanas frente a las divisas con medida suficiente; las de confianza LOW o sin dato no entran. Nunca se llama «G8»."""
    use = {r["ccy"]: r["pace"]["now"]["gdp"] for r in rows if r.get("pace") and r["pace"]["now"]["gdp"] is not None and (r.get("check") or {}).get("confidence") != "LOW"}
    if len(use) < 3:
        return {"members": sorted(use), "vs": {}}
    m = sum(use.values()) / len(use)
    return {"members": list(use), "vs": {c: round(v - m, 3) for c, v in use.items()}}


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
    return {k: {"text": reason(R[k]), "as_of": R[k].get("as_of")} for k in ("central_bank", "fiscal") if isinstance(R.get(k), dict)}


# ── intereses que paga el Estado ──
INTEREST = {  # fuente, clave, tipo de serie, kind, perímetro, qué cuenta
    "usd": ("csv", "DTS:W_Interest_on_Treasury_Securities", "cash", OBS, "GROSS CASH", "Treasury cash interest to every holder, the Fed included"),
    "eur": ("csv", "coupons_paid_all", "events", EST, "GROSS, PARTIAL", "Germany and EU bonds only, central banks included"),
    "gbp": ("csv", "coupons_private_paid", "events", EST, "COUPONS EX CENTRAL BANK", "gilt coupons, excluding gilts held by the BoE"),
    "jpy": ("js", "coupons_jgb_net", "events", EST, "COUPONS EX CENTRAL BANK", "JGB coupons, excluding JGBs held by the BoJ"),
    "chf": ("js", "coupons_market_paid", "events", EST, "COUPONS TO THE MARKET", "Confederation bond coupons to market holders"),
    "cad": ("csv", "bond_coupons_net_daily", "dense", EST, "COUPONS EX CENTRAL BANK", "GoC coupons, excluding bonds held by the BoC"),
    "aud": ("csv", "tb_coupons_net_daily", "dense", EST, "COUPONS EX CENTRAL BANK", "Treasury Bond coupons, excluding bonds held by the RBA"),
}


def interest(ccy: str, root: str, gdp: float, today: str) -> dict:
    row = {"ccy": ccy.upper()}
    if ccy not in INTEREST:
        return dict(row, status="NOT MEASURED", what="the desk does not archive NZGB coupons already paid")
    src, key, shape, kind, scope, what = INTEREST[ccy]
    D = Desk(ccy, root)
    s = {d: v for d, v in (D.csv(key) if src == "csv" else D.js("fiscal", key)).items() if d <= today}
    built = str(D.blk["fiscal"].get("generated_at") or "")[:10]  # los cupones se calculan en cada refresco: hasta ahí llegan
    end = max(s, default="") if shape == "cash" else min(today, built or today)
    row.update(kind=kind, scope=scope, what=what, to=end or None, since=min(s, default=None))
    if not s or (date.fromisoformat(today) - date.fromisoformat(end)).days > 10:
        return dict(row, status="STALE" if s else "NOT MEASURED", w13=None, w52=None)
    off = us_closed(D.csv("DTS:tga_open"), D.csv("DTS:tga_close")) if shape == "cash" else frozenset()
    for name, days in (("w13", 91), ("w52", 364)):
        start = _shift(end, -days)
        if shape == "events":  # solo hay fila el día que se paga; un hueco no se distingue de un día sin cupón
            c = _na(kind, "archive starts " + min(s)) if min(s) > _shift(start, 31) else _cell(sum(v for d, v in s.items() if start < d <= end), kind)
        else:
            c = daily(s, start, max(d for d in s if d <= end), off, kind)
        row[name] = _gdp({"x": c}, gdp)["x"]
        if "PARTIAL" in scope:
            row[name]["gdp"] = None
    row["status"] = "OK" if row["w13"]["bn"] is not None or row["w52"]["bn"] is not None else "NOT MEASURED"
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
    return {"status": "OK", "oldest": common, "newest": max(x["as_of"] for x in rk), "moved": moved, "same_date_order": order}


class Regression(RuntimeError):
    """El checkout es más viejo que la tabla publicada: no se escribe."""


def _version(root: str) -> Optional[str]:
    try:
        return subprocess.run(["git", "-C", root, "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def build(root: str = ROOT, today: Optional[str] = None) -> dict:
    today = today or datetime.now(timezone.utc).date().isoformat()
    G = _json(os.path.join(root, "config", "gdp.json")) or _json(os.path.join(ROOT, "config", "gdp.json"))
    gdp = G["bn"]
    rows, ints, why, inputs = [], [], {}, {}
    for c in CCYS:
        try:
            rows.append(flows(c, root, gdp[c]))
        except Exception as e:  # una divisa rota no borra las otras siete, y se ve
            rows.append({"ccy": c.upper(), "status": "NO DATA", "error": str(e)[:160]})
        try:
            ints.append(interest(c, root, gdp[c], today))
        except Exception as e:
            ints.append({"ccy": c.upper(), "status": "NOT MEASURED", "error": str(e)[:160]})
        why[c.upper()] = reasons(c, root)
        inputs[c.upper()] = _json(os.path.join(root, "data", c, "regime.json")).get("generated_at")
    try:
        dates = date_check(root)
    except Exception as e:
        dates = {"status": "NO DATA", "error": str(e)[:160]}
    return {"schema": "g8_flows/2", "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "version": _version(root), "inputs": inputs,
            "gdp_year": G["year"], "rows": rows, "common": common_cut(root, rows, gdp), "peers": peers(rows), "reasons": why, "interest": ints, "ranking_dates": dates}


def went_back(old: dict, new: dict) -> List[str]:
    """Divisas cuyo refresco de entrada es más viejo que el de la tabla ya publicada."""
    a, b = old.get("inputs") or {}, new.get("inputs") or {}
    return [c for c in a if a[c] and (not b.get(c) or datetime.fromisoformat(b[c]) < datetime.fromisoformat(a[c]))]


def write(root: str = ROOT) -> dict:
    p = os.path.join(root, "data", "g8", "flows.json")
    old, out = _json(p), build(root)
    back = went_back(old, out)
    if back:
        raise Regression("older input than the published table: " + ", ".join(back))
    was = {r["ccy"]: r.get("to") for r in old.get("rows") or []}
    for r in out["rows"]:  # una fuente que retrocede se publica, pero con aviso
        if was.get(r["ccy"]) and (r.get("to") or "") < was[r["ccy"]]:
            r["went_back_from"] = was[r["ccy"]]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return out


if __name__ == "__main__":
    try:
        write()
    except Regression as e:
        sys.exit("g8_flows: " + str(e))
