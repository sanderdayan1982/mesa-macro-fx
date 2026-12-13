"""t677u punto 3 / t686u / t694u (órdenes de Sander, 13-dic-2026) · línea «Desglose» al final del bloque del Tesoro de los 8 boletines.

Formato acordado, tres piezas:
  pieza 1 · saldo fiscal puro  ·  pieza 2 · gestión de deuda  ·  pieza 3 · QT del banco central (aparte, fuera de la suma)
Identidad: pieza 1 + pieza 2 = −Δcaja del Tesoro, con tolerancia 0. En el texto, la pieza 1 se escribe como −Δcaja − pieza 2 en
centésimas de la unidad mostrada, así que la suma cuadra exacta. Además, cuando la pieza 1 se publica como serie propia (USD
net_treasury_flow, JPY treasury_ex_issuance_daily, AUD components_weekly, GBP piece1), se comprueba en TODO el histórico común
que coincide con −Δcaja − pieza 2 a la precisión con que está guardada (el redondeo de la propia serie; nada más). Si no cuadra en
alguna fecha, la divisa se detiene: el boletín lo dice y no se muestran piezas.
Signo de caja (el de la mesa): + inyecta reservas, − drena. La gestión de deuda es el efecto en caja de emitir y amortizar.
Una pieza sin dato dice «sin dato» con su fecha o el motivo («no separable: …», «no aplica: …»). Nunca un 0 inventado.
Sin votos nuevos y sin cambiar ningún voto: solo texto del boletín.
NZD (t686u): la pieza 3 son solo las ventas/vencimientos de NZGB del LSAP a la NZDM. Las ventas LGFA del RBNZ van en la línea del
banco central, aparte y sin voto (lgfa_line)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

_MES_ES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_MON_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# moneda → (símbolo, divisor a la unidad mostrada, unidad es, unidad en)
UNITS = {"usd": ("US$", 1000.0, "mm", "bn"), "eur": ("€", 1000.0, "mm", "bn"), "gbp": ("£", 1000.0, "mm", "bn"),
         "jpy": ("¥", 10000.0, "bill.", "tn"), "cad": ("C$", 1000.0, "mm", "bn"), "aud": ("A$", 1000.0, "mm", "bn"),
         "nzd": ("NZ$", 1000.0, "mm", "bn"), "chf": ("CHF ", 1000.0, "mm", "bn")}


def _e(blk: dict, key: str) -> dict:
    for sec in ("series", "derived"):
        v = ((blk or {}).get(sec) or {}).get(key)
        if isinstance(v, dict):
            return v
    return {}


def _hist(blk: dict, key: str) -> Dict[str, float]:
    e = _e(blk, key)
    h = e.get("history") or {}
    out = {}
    if isinstance(h, dict):
        for d, v in zip(h.get("dates") or [], h.get("values") or []):
            if d and v is not None:
                out[d[:10]] = float(v)
    if e.get("date") and e.get("value") is not None and isinstance(e.get("value"), (int, float)) and not isinstance(e.get("value"), bool):
        out.setdefault(e["date"][:10], float(e["value"]))
    return out


def _cents(v: float, div: float) -> int:
    return int((Decimal(repr(v)) / Decimal(repr(div)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _decimals(v: float) -> int:
    s = repr(float(v))
    if "e" in s or "E" in s:
        return 6
    return len(s.split(".")[1].rstrip("0")) if "." in s else 0


def _fmt(cents: int, ccy: str, lang: str) -> str:
    sym, _div, ues, uen = UNITS[ccy]
    sign = "−" if cents < 0 else "+" if cents > 0 else ""
    a = abs(cents)
    if lang == "es":
        ent = "{:,}".format(a // 100).replace(",", ".")
        num = "%s,%02d" % (ent, a % 100)
        return "%s%s%s %s" % (sign, sym, num, ues)
    ent = "{:,}".format(a // 100)
    return "%s%s%s.%02d %s" % (sign, sym, ent, a % 100, uen)


def _day(d: Optional[str], lang: str) -> str:
    if not d:
        return "sin fecha" if lang == "es" else "no date"
    dt = datetime.strptime(d[:10], "%Y-%m-%d")
    return "%d-%s" % (dt.day, (_MES_ES if lang == "es" else _MON_EN)[dt.month - 1])


def _amount_or_missing(e: dict, ccy: str, lang: str, label_missing: str = "") -> str:
    v, d = e.get("value"), e.get("date")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "%s (%s)" % (_fmt(_cents(float(v), UNITS[ccy][1]), ccy, lang), _day(d, lang))
    if lang == "es":
        return "sin dato%s" % ((" (último %s)" % _day(d, lang)) if d else (label_missing and " (%s)" % label_missing) or "")
    return "no datum%s" % ((" (last %s)" % _day(d, lang)) if d else "")


# ─────────────────────────── piezas 1 y 2 por divisa: (fecha, −Δcaja, pieza 2, nota de periodo) ───────────────────────────
def _pieces(ccy: str, fi: dict, cb: dict) -> Tuple[Optional[str], Optional[float], Optional[float], dict]:
    """Devuelve (fecha, −Δcaja, pieza 2, info). Si una cifra falta, None. info lleva periodo y comprobación de identidad."""
    info: dict = {}
    if ccy == "usd":
        t = _e(fi, "tga_dod")
        d = t.get("date")
        iss, red = _hist(fi, "debt_issues"), _hist(fi, "debt_redemptions")
        tg = _hist(fi, "tga_dod")
        info["period"] = ("día", "day")
        p1pub = _hist(fi, "net_treasury_flow")
        info["series"] = {dd: (-tg[dd], red[dd] - iss[dd]) for dd in tg if dd in iss and dd in red}
        info["p1_published"] = p1pub
        cash = -t["value"] if isinstance(t.get("value"), (int, float)) else None
        p2 = (red[d] - iss[d]) if d in iss and d in red else None
        return d, cash, p2, info
    if ccy == "jpy":
        f = _e(fi, "fiscal_flow_daily")
        d = f.get("date")
        ff, ni = _hist(fi, "fiscal_flow_daily"), _hist(fi, "net_issuance_private_daily")
        info["period"] = ("día", "day")
        info["series"] = {dd: (ff[dd], ni[dd]) for dd in ff if dd in ni}
        info["p1_published"] = _hist(fi, "treasury_ex_issuance_daily")
        return d, ff.get(d), ni.get(d), info
    if ccy == "aud":
        e = _e(fi, "fiscal_flow_net_approx")
        cw = e.get("components_weekly") or {}
        ds = cw.get("dates") or []
        mdc, pure, debt = cw.get("minus_delta_cash") or [], cw.get("pure_fiscal_balance") or [], cw.get("debt_management_net_issuance") or []
        ser, pub = {}, {}
        for i, dd in enumerate(ds):
            if i < len(mdc) and i < len(debt) and mdc[i] is not None and debt[i] is not None:
                ser[dd] = (float(mdc[i]), float(debt[i]))
                if i < len(pure) and pure[i] is not None:
                    pub[dd] = float(pure[i])
        info["period"] = ("semana", "week")
        info["series"], info["p1_published"] = ser, pub
        d = e.get("date")
        return d, (ser.get(d) or (None, None))[0], (ser.get(d) or (None, None))[1], info
    if ccy == "gbp":
        g = _e(fi, "exchequer_residual_provisional")
        d = g.get("date")
        info["period"] = ("provisional, desde el último miércoles oficial", "provisional, since the last official Wednesday")
        if all(isinstance(g.get(k), (int, float)) for k in ("value", "piece1", "piece2")):
            info["series"] = {d: (float(g["value"]), float(g["piece2"]))}
            info["p1_published"] = {d: float(g["piece1"])}
            return d, float(g["value"]), float(g["piece2"]), info
        return d, None, None, info
    if ccy == "cad":
        v = _e(fi, "fiscal_flow_weekly_valet")
        d = v.get("date")
        wk, pr = _hist(fi, "fiscal_flow_weekly_valet"), _hist(fi, "net_issuance_principal_5d")
        info["period"] = ("semana de 5 sesiones", "5-session week")
        info["series"] = {dd: (wk[dd], pr[dd]) for dd in wk if dd in pr}
        return d, wk.get(d), pr.get(d), info
    if ccy == "nzd":
        r = _e(fi, "govt_cash_influence_residual")
        d = r.get("date")
        res, ni = _hist(fi, "govt_cash_influence_residual"), _hist(fi, "net_issuance_private_5d")
        info["period"] = ("semana", "week")
        info["implied_cash"] = True  # la cuenta de la Corona no se publica a diario: −Δcaja implícita = pieza 1 + pieza 2
        info["series"] = {dd: (res[dd] + ni[dd], ni[dd]) for dd in res if dd in ni}
        p1 = res.get(d)
        p2 = ni.get(d)
        return d, (p1 + p2) if p1 is not None and p2 is not None else None, p2, info
    if ccy == "chf":
        due = _hist(fi, "amounts_due_to_confederation")
        ni = _hist(fi, "net_issuance_private_daily")
        ds = sorted(due)
        info["period"] = ("mes", "month")
        ser = {}
        for a, b in zip(ds, ds[1:]):
            days = [x for x in ni if a < x <= b]
            if days and min(ni) <= a:
                ser[b] = (-(due[b] - due[a]), sum(ni[x] for x in days))
        info["series"] = ser
        d = ds[-1] if ds else None
        return d, (ser.get(d) or (None, None))[0], (ser.get(d) or (None, None))[1], info
    if ccy == "eur":
        info["period"] = ("semana", "week")
        info["not_applicable"] = True
        return None, None, None, info
    return None, None, None, info


def identity(ccy: str, fi: dict, cb: Optional[dict] = None) -> dict:
    """Comprobación de identidad en todo el histórico común (tolerancia 0 a la precisión guardada de la pieza 1 publicada)."""
    _d, _c, _p2, info = _pieces(ccy, fi, cb or {})
    ser, pub = info.get("series") or {}, info.get("p1_published") or {}
    common = sorted(set(ser) & set(pub))
    bad = []
    for dd in common:
        cash, p2 = ser[dd]
        p1 = pub[dd]
        dec = _decimals(p1)
        half = Decimal(1).scaleb(-dec) / 2
        if abs(Decimal(repr(cash)) - Decimal(repr(p2)) - Decimal(repr(p1))) > half + Decimal("1e-9"):
            bad.append(dd)
    return {"ccy": ccy, "checked": len(common), "failed": bad, "ok": not bad,
            "mode": "published_piece1" if common else ("implied_cash" if info.get("implied_cash") else ("not_applicable" if info.get("not_applicable") else "by_construction"))}


# ─────────────────────────── pieza 3 ───────────────────────────
def _piece3(ccy: str, fi: dict, cb: dict, lang: str) -> str:
    es = lang == "es"
    if ccy == "usd":
        return ("no separable: el H.4.1 no separa los vencimientos de Treasuries del SOMA de las compras" if es else
                "not separable: the H.4.1 does not split SOMA Treasury redemptions from purchases")
    if ccy == "eur":
        return ("%s · vencimientos de APP/PEPP sin reinversión, Δ 13 semanas" if es else "%s · APP/PEPP run-off, 13-week Δ") % _amount_or_missing(_e(cb, "monpol_runoff_13w"), ccy, lang)
    if ccy == "gbp":
        s = _e(cb, "apf_sales_weekly")
        r = _e(fi, "gilt_redeemed_apf")
        sv = s.get("value")
        sales = (("ventas APF %s (semana al %s%s)" if es else "APF sales %s (week to %s%s)") % (
            _fmt(_cents(float(sv), 1000.0), ccy, lang), _day(s.get("date"), lang), (", ventas en pausa" if es else ", sales paused") if sv == 0 else "")
            if isinstance(sv, (int, float)) else ("ventas APF sin dato" if es else "APF sales no datum"))
        return "%s · %s %s" % (sales, "vencimientos de gilts del APF" if es else "APF-held gilt redemptions", _amount_or_missing(r, ccy, lang))
    if ccy == "jpy":
        return ("%s · amortizaciones de JGB del BoJ − compras" if es else "%s · BoJ JGB redemptions − purchases") % _amount_or_missing(_e(cb, "boj_jgb_runoff_daily"), ccy, lang)
    if ccy == "cad":
        h = _hist(fi, "boc_holdings_bonds_total")
        ds = sorted(h)
        if len(ds) >= 2:
            c = _cents(h[ds[-1]] - h[ds[-2]], 1000.0)
            return ("%s · variación de bonos del Gobierno en el BoC (%s→%s, sin compras)" if es else "%s · change in BoC GoC bond holdings (%s→%s, no purchases)") % (
                _fmt(c, ccy, lang), _day(ds[-2], lang), _day(ds[-1], lang))
        return ("sin dato: una sola observación de las tenencias de bonos del BoC (%s)" if es else
                "no datum: a single observation of BoC bond holdings (%s)") % _day(ds[-1] if ds else None, lang)
    if ccy == "aud":
        return ("%s · Δ mensual de AGS en el RBA (vencimientos)" if es else "%s · monthly Δ of RBA AGS holdings (maturities)") % _amount_or_missing(_e(cb, "rba_ags_holdings_change_month"), ccy, lang)
    if ccy == "nzd":
        return ("%s · ventas/vencimientos de NZGB del LSAP a la NZDM (no drenan ESAS)" if es else "%s · LSAP NZGB sales/maturities to NZDM (no ESAS drain)") % _amount_or_missing(_e(cb, "lsap_sales_nzdm"), ccy, lang)
    if ccy == "chf":
        return "no aplica (el SNB absorbe con repos y SNB Bills)" if es else "not applicable (the SNB absorbs with repos and SNB Bills)"
    return "sin dato" if es else "no datum"


def lgfa_line(cb: dict, lang: str = "es") -> str:
    """t686u: ventas LGFA del RBNZ en la línea del banco central, aparte y sin voto."""
    e = _e(cb, "lsap_sales_lgfa")
    if lang == "es":
        return " Ventas LGFA del RBNZ (aparte, sin voto): %s." % _amount_or_missing(e, "nzd", "es")
    return " RBNZ LGFA sales (separate, no vote): %s." % _amount_or_missing(e, "nzd", "en")


def line(ccy: str, fi: dict, cb: dict, lang: str = "es") -> str:
    """Texto « Desglose …» para añadir al mensaje del Tesoro."""
    es = lang == "es"
    ccy = ccy.lower()
    d, cash, p2, info = _pieces(ccy, fi, cb)
    per = (info.get("period") or ("periodo", "period"))[0 if es else 1]
    p3 = _piece3(ccy, fi, cb, lang)
    head = " Desglose" if es else " Breakdown"
    if info.get("not_applicable"):
        p2e = _e(fi, "net_issuance_private_weekly")
        if es:
            return "%s: saldo fiscal puro no aplica (sin Tesoro único en la zona euro) · gestión de deuda (emisión neta al sector privado, semana) %s · QT del banco central: %s." % (
                head, _amount_or_missing(p2e, ccy, lang), p3)
        return "%s: pure fiscal balance not applicable (no single euro-area Treasury) · debt management (net issuance to the private sector, week) %s · central-bank QT: %s." % (
            head, _amount_or_missing(p2e, ccy, lang), p3)
    idc = identity(ccy, fi, cb)
    if not idc["ok"]:
        if es:
            return "%s detenido: la identidad pieza 1 + pieza 2 = −Δcaja no cuadra (%s) · QT del banco central: %s." % (head, ", ".join(idc["failed"][:3]), p3)
        return "%s stopped: the identity piece 1 + piece 2 = −Δcash does not hold (%s) · central-bank QT: %s." % (head, ", ".join(idc["failed"][:3]), p3)
    if cash is None or p2 is None:
        when_es = ("%s al %s" % (per, _day(d, lang))) if d else ("%s: sin dato publicado" % per)
        when_en = ("%s to %s" % (per, _day(d, lang))) if d else ("%s: no published datum" % per)
        if es:
            return "%s (%s): saldo fiscal puro sin dato · gestión de deuda sin dato · QT del banco central: %s." % (head, when_es, p3)
        return "%s (%s): pure fiscal balance no datum · debt management no datum · central-bank QT: %s." % (head, when_en, p3)
    div = UNITS[ccy][1]
    c_cash, c2 = _cents(cash, div), _cents(p2, div)
    c1 = c_cash - c2
    cash_lbl = ("−Δcaja implícita" if es else "implied −Δcash") if info.get("implied_cash") else ("−Δcaja" if es else "−Δcash")
    if es:
        return "%s (%s al %s): saldo fiscal puro %s · gestión de deuda %s (= %s %s) · QT del banco central, aparte: %s." % (
            head, per, _day(d, lang), _fmt(c1, ccy, lang), _fmt(c2, ccy, lang), cash_lbl, _fmt(c_cash, ccy, lang), p3)
    return "%s (%s to %s): pure fiscal balance %s · debt management %s (= %s %s) · central-bank QT, separate: %s." % (
        head, per, _day(d, lang), _fmt(c1, ccy, lang), _fmt(c2, ccy, lang), cash_lbl, _fmt(c_cash, ccy, lang), p3)
