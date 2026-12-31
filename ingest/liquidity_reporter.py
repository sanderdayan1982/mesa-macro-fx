"""Operational MMT Liquidity Flow Reporter for the G8 FX Desk.

Generates institutional Spanish MMT bulletins per currency detailing:
  1. Central Bank liquidity injections/drains by instrument and tenor (e.g. BoJ JGB purchases across 2Y/5Y/10Y/20Y/30Y buckets,
     BoE STR/ILTR repos & APF sales, Fed WRESBAL & ON RRP, BCE MRO/LTRO & APP/PEPP, RBA OMO, RBNZ OMO/Settlement Cash, BoC repos, SNB Bills).
  2. Treasury cash account deposits/withdrawals and net debt issuance to the private sector (e.g. NZ Treasury deposits/withdrawals
     and residual cash drain/injection, US TGA daily change & Net Treasury Flow, Euro govt deposits, MoF 財政等要因, UK Exchequer residual,
     CAD Receiver General account, AUD Treasury account & AOFM tenders, CHF Confederation account & MMDRC/bond auctions).

Outputs:
  - Embedded in `data/<ccy>/agent.json["liquidity_bulletin"]`
  - Consolidated across all 8 currencies in `data/mesa/liquidity_report.json`
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCYS = ["usd", "eur", "gbp", "jpy", "chf", "cad", "aud", "nzd"]

FLAGS = {
    "usd": "🇺🇸",
    "eur": "🇪🇺",
    "gbp": "🇬🇧",
    "jpy": "🇯🇵",
    "chf": "🇨🇭",
    "cad": "🇨🇦",
    "aud": "🇦🇺",
    "nzd": "🇳🇿",
}


def _rj(path: str) -> Optional[dict]:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def _wj(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")  # t596u (orden de Sander 8-dic-2026): siempre salto de línea final, como el resto de escritores de datos


def _es_num(v: Optional[float], dec: int = 1, signed: bool = False) -> str:
    if v is None:
        return "—"
    while dec < 4 and v != 0 and round(v, dec) == 0:
        dec += 1
    s = ("{:,.%df}" % dec).format(abs(v)).replace(",", "§").replace(".", ",").replace("§", ".")
    if v < 0:
        return "−" + s
    if signed and v > 0:
        return "+" + s
    return s


def _entry(blk: dict, sec: str, key: str) -> dict:
    return ((blk or {}).get(sec) or {}).get(key) or {}


def _val(blk: dict, sec: str, key: str) -> Optional[float]:
    v = _entry(blk, sec, key).get("value")
    return float(v) if isinstance(v, (int, float)) else None


def _aud_net_issuance_5d(fi: dict) -> Optional[float]:
    """AUD fiscal publishes net_issuance_private_5d; keep net_issuance_5d if a later block writes it."""
    v = _val(fi, "derived", "net_issuance_5d")
    return v if v is not None else _val(fi, "derived", "net_issuance_private_5d")


def _chg(blk: dict, sec: str, key: str, n: int = 1) -> Optional[float]:
    e = _entry(blk, sec, key)
    if n == 1 and isinstance(e.get("change_abs"), (int, float)):
        return float(e["change_abs"])
    sp = e.get("sparkline") or []
    if len(sp) > n and sp[-1] is not None and sp[-1 - n] is not None:
        return float(sp[-1]) - float(sp[-1 - n])
    return None


def _dt(blk: dict, sec: str, key: str) -> str:
    """The series' own date. A missing date stays missing — it does not inherit the block as_of.
    orden INTEGRIDAD-01 de Sander 14-nov-2026."""
    d = _entry(blk, sec, key).get("date")
    return str(d) if d else "—"


def _div(v: Optional[float], div: float, absolute: bool = False) -> Optional[float]:
    """Scale a published number. None stays None (never coerced to 0)."""
    if v is None:
        return None
    return (abs(v) if absolute else v) / div


def _direction(v: Optional[float], invert: bool = False) -> Optional[str]:
    """INJECTION / DRAIN / NEUTRAL, or None when the input is missing. A real zero is NEUTRAL."""
    if v is None:
        return None
    if v > 0:
        return "DRAIN" if invert else "INJECTION"
    if v < 0:
        return "INJECTION" if invert else "DRAIN"
    return "NEUTRAL"


# t565u · orden de Sander 7-dic-2026 · (elección de ENZO): los builders
# sin régimen confirmado/canónico conservan la dirección de flujo por compatibilidad (A6).
# Los estados sin señal y cualquier otro estado no direccional se publican como None.
BULLETIN_DIRECTIONS = {"INJECTION", "DRAIN", "NEUTRAL"}
MISSING_AMOUNT = re.compile(r"(?:(?:NZ\$|US\$|C\$|A\$|CHF )?—|(?:¥|€|£)—)(?: (?:mm|m|bn|tn|bps|pb|%)\b)?")


def _message(text: str, missing: str = "sin dato") -> str:
    """Replace missing numbers and dates in prose, including any amount units."""
    text = MISSING_AMOUNT.sub(missing, text)
    if missing == "sin dato":
        text = re.sub(r"sin dato \(sin dato\)", missing, text)
        text = re.sub(r"sin dato(?: · | )(?=sin dato\b)", "", text)
        text = re.sub(r"sin dato (?=\(sin dato[,;])", "", text)
    return text


def _bulletin(reg: dict, cb_message: str, treasury_message: str, cb_date: str,
              treasury_date: str, cb_direction: Optional[str], treasury_direction: Optional[str]) -> dict:
    info = {"cb_message": _message(cb_message), "treasury_message": _message(treasury_message),
            "cb_date": cb_date, "treasury_date": treasury_date}
    regimes = reg.get("regimes") or {}
    for prefix, layer, fallback in (("cb", "central_bank", cb_direction), ("treasury", "fiscal", treasury_direction)):
        state = regimes.get(layer) or {}
        confirmed = state.get("confirmed") or state.get("regime")
        if confirmed:
            direction = confirmed if confirmed in BULLETIN_DIRECTIONS else None
            source = "regime_confirmed"
        else:
            direction = fallback
            source = "flow_fallback_no_regime"
        info[f"{prefix}_direction"] = direction
        info[f"{prefix}_direction_source"] = source
    return info


def _ge_word(v: Optional[float], pos: str, neg: str, missing: str) -> str:
    """Old `(v or 0) >= 0` wording: zero counts as pos. A missing input does not."""
    if v is None:
        return missing
    return pos if v >= 0 else neg


def _tri(v: Optional[float], pos: str, neg: str, zero: str, missing: str) -> str:
    """Old `(v or 0) > 0 / < 0 / else` wording. A missing input is not the zero branch."""
    if v is None:
        return missing
    if v > 0:
        return pos
    if v < 0:
        return neg
    return zero


# ───────────── t677u punto 1 · orden de Sander 13-dic-2026: atribución MMT de la línea del banco central ─────────────
# Las reservas (o depósitos a la vista / saldos de liquidación / exceso de liquidez) cambian por el BC, por el Tesoro y por los
# factores autónomos: su variación total NUNCA da el verbo del banco central. El verbo sale del régimen confirmado de la capa
# (regimes.central_bank, igual que _bulletin) o, sin régimen, solo de las operaciones propias del BC. Es presentación: votos,
# regímenes y cb_direction no cambian. El cambio total se escribe como hecho neutro «(CB + Tesoro + autónomos)».
CB_REGIME_VERBS = {
    "es": {"INJECTION": "inyecta liquidez", "DRAIN": "drena liquidez", "NEUTRAL": "mantiene neutral su impulso de liquidez"},
    "en": {"INJECTION": "injects liquidity", "DRAIN": "drains liquidity", "NEUTRAL": "keeps its liquidity impulse neutral"},
}
RESERVES_NEUTRAL = {"es": "CB + Tesoro + autónomos", "en": "CB + Treasury + autonomous factors"}


def _cb_regime_state(reg: dict) -> Optional[str]:
    state = ((reg or {}).get("regimes") or {}).get("central_bank") or {}
    return state.get("confirmed") or state.get("regime")


def _cb_verb(reg: dict, own_ops, ops_label: str, lang: str = "es", drain_word: Optional[str] = None) -> str:
    """Verbo del BC: régimen confirmado de la capa; sin régimen, el signo de sus propias operaciones.
    own_ops = [(variación, signo)] con signo +1 si la subida inyecta y −1 si drena (p. ej. ON RRP, SNB Bills).
    Un dato ausente no es 0; signos opuestos no se suman (no se inventa un neto)."""
    es = lang == "es"
    verbs = dict(CB_REGIME_VERBS[lang])
    if drain_word:
        verbs["DRAIN"] = drain_word
    state = _cb_regime_state(reg)
    if state:
        if state in verbs:
            return "%s (régimen confirmado de la capa BC: %s; %s)" % (verbs[state], state, ops_label) if es else                 "%s (confirmed central-bank layer regime: %s; %s)" % (verbs[state], state, ops_label)
        return ("no tiene régimen direccional confirmado (%s; %s)" % (state, ops_label) if es else
                "has no confirmed directional regime (%s; %s)" % (state, ops_label))
    signs = [(v * k) for v, k in own_ops if v is not None]
    if not signs:
        return ("sin dato de sus operaciones propias (%s)" % ops_label if es else
                "no datum on its own operations (%s)" % ops_label)
    if all(x == 0 for x in signs):
        return ("mantiene estables sus operaciones propias (%s)" % ops_label if es else
                "keeps its own operations stable (%s)" % ops_label)
    if all(x >= 0 for x in signs):
        return ("inyecta liquidez con sus operaciones propias (%s)" % ops_label if es else
                "injects liquidity through its own operations (%s)" % ops_label)
    if all(x <= 0 for x in signs):
        return ("%s con sus operaciones propias (%s)" % (drain_word or "drena liquidez", ops_label) if es else
                "%s through its own operations (%s)" % (drain_word or "drains liquidity", ops_label))
    return ("opera en sentidos opuestos con sus operaciones propias (%s; sin neto)" % ops_label if es else
            "operates in opposite directions through its own operations (%s; no net)" % ops_label)


def _last_nonzero_from_csv(ccy: str, fname: str) -> Tuple[Optional[str], Optional[float]]:
    p = os.path.join(ROOT, "history", ccy, fname)
    if not os.path.exists(p):
        return None, None
    last_d, last_v = None, None
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 2 and parts[0] != "date":
                    try:
                        v = float(parts[1])
                        if v != 0:
                            last_d, last_v = parts[0], v
                    except ValueError:
                        pass
    except Exception:
        pass
    return last_d, last_v


def _jpy_yen(v: Optional[float], signed: bool = False) -> str:
    """t587u: JPY amounts in 100 million yen. From 1.000 miles de millones (10.000 × 100m) on, tn with 2 decimals;
    below, bn with 1 decimal. None stays «—» (the bulletin then says «sin dato»)."""
    if v is None:
        return "—"
    if abs(v) >= 10000.0:
        return "¥%s tn" % _es_num(v / 10000.0, 2, signed)
    return "¥%s bn" % _es_num(v / 10.0, 1, signed)


JPY_PURCHASE_BUCKETS = (("jgb_purch_upto1y", "bonos de ≤1 año"), ("jgb_purch_1to3y", "bonos de 2 años (tramo 1–3Y)"),
                        ("jgb_purch_3to5y", "bonos de 5 años (tramo 3–5Y)"), ("jgb_purch_5to10y", "bonos de 10 años (tramo 5–10Y)"),
                        ("jgb_purch_10to25y", "bonos de 20 años (tramo 10–25Y)"), ("jgb_purch_over25y", "bonos de 30–40 años (tramo >25Y)"),
                        ("jgb_purch_iib", "bonos ligados a inflación (IIB)"))


def _jpy_purchase_buckets(cb: dict) -> list:
    """Latest operation per bucket, each with its own date (newest first)."""
    out = []
    for key, name in JPY_PURCHASE_BUCKETS:
        e = _entry(cb, "derived", key) or _entry(cb, "series", key)
        if e.get("value") is not None and e.get("date") and float(e["value"]) > 0:
            out.append((str(e["date"]), name, float(e["value"])))
    return sorted(out, key=lambda r: r[0], reverse=True)


def _build_jpy(cb: dict, fi: dict, reg: dict) -> dict:
    """t587u (orden de Sander 7-dic-2026): every figure carries the date of the latest observation in its JSON;
    amounts ≥ ¥1.000 bn are written in tn with 2 decimals; the expected Treasury flow is the BoJ projection (予想)
    of the daily file, never the provisional result (速報)."""
    settled = _entry(cb, "series", "jgb_purchases_daily")
    settled_v = settled.get("value")
    buckets = _jpy_purchase_buckets(cb)
    ops5 = _val(cb, "derived", "ops_net_5d")
    ops5_d = _dt(cb, "derived", "ops_net_5d")
    cab_v = _val(cb, "series", "cab_daily")
    cab_d = _dt(cb, "series", "cab_daily")
    cab_chg5 = _chg(cb, "series", "cab_daily", 5)
    parts = []
    if settled_v is not None and settled.get("date"):
        verb = "inyecta liquidez mediante" if settled_v > 0 else ("drena liquidez en" if settled_v < 0 else "registra")
        parts.append("%s compras de JGB: última liquidación %s el %s (fichero diario del BoJ)"
                     % (verb, _jpy_yen(settled_v, signed=True), settled["date"]))
    if buckets:
        parts.append("últimas compras por tramo (nominal): " + ", ".join(
            "%s %s (%s)" % (name, _jpy_yen(v), d) for d, name, v in buckets))
    if ops5 is not None:
        parts.append("el flujo neto de operaciones en 5 sesiones es de %s (%s)" % (_jpy_yen(ops5, signed=True), ops5_d))
    runoff = _entry(cb, "derived", "boj_jgb_runoff_daily").get("sum_5d") or {}
    if runoff.get("value") is not None:
        rv = runoff["value"]
        parts.append("runoff de JGB del BoJ en 5 sesiones: %s de %s (vencimientos en poder del BoJ %s%s, compras %s; %s)"
                     % ("drenaje" if rv < 0 else ("inyección" if rv > 0 else "flujo neutro"), _jpy_yen(abs(rv)),
                        _jpy_yen(runoff.get("boj_held_redemptions")),
                        (" el " + ", ".join(runoff["redemption_dates"])) if runoff.get("redemption_dates") else "",
                        _jpy_yen(runoff.get("jgb_purchases")), runoff.get("to")))
    if cab_v is not None:
        tail = ""
        if cab_chg5 is not None:
            tail = ", %s de %s en 5 sesiones" % ("drenaje" if cab_chg5 < 0 else "aumento", _jpy_yen(abs(cab_chg5)))
        parts.append("los saldos en cuenta corriente (CAB) se sitúan en %s (%s%s)" % (_jpy_yen(cab_v), cab_d, tail))
    if parts:
        head = parts[0] if parts[0].startswith(("inyecta", "drena", "registra")) else "registra " + parts[0]
        body = "; ".join([head] + parts[1:])
        cb_msg = "🇯🇵 El Banco Central Japonés (BoJ) %s." % body
    else:
        cb_msg = "🇯🇵 El Banco Central Japonés (BoJ): sin dato de operaciones ni de saldos en cuenta corriente."
    tf = _entry(fi, "derived", "treasury_realized_daily")
    tf_d_v = tf.get("value")
    tf_d_dt = _dt(fi, "derived", "treasury_realized_daily")
    tf5 = _entry(fi, "derived", "treasury_realized_5d")
    ni5 = _entry(fi, "derived", "net_issuance_private_5d")
    gov = _entry(fi, "series", "government_account")
    proj = _entry(fi, "series", "treasury_funds_projection")
    bits = []
    if tf_d_v is not None:
        if tf_d_v < 0:
            lead = "tuvo un depósito neto en su cuenta del BoJ de %s (drenaje de reservas el %s, dato definitivo)" % (_jpy_yen(abs(tf_d_v)), tf_d_dt)
        elif tf_d_v > 0:
            lead = "realizó pagos netos desde su cuenta del BoJ por %s (inyección de reservas el %s, dato definitivo)" % (_jpy_yen(tf_d_v), tf_d_dt)
        else:
            lead = "no movió su cuenta del BoJ (flujo neutro el %s, dato definitivo)" % tf_d_dt
    else:
        lead = None
    ex5 = _entry(fi, "derived", "treasury_ex_boj_redemptions_daily").get("sum_5d") or {}
    if tf5.get("value") is not None:
        txt = "acumulado de 5 sesiones: %s de %s" % ("drenaje" if tf5["value"] < 0 else "inyección", _jpy_yen(abs(tf5["value"])))
        if ex5.get("value") is not None and ex5.get("to") == (tf5.get("date") or tf_d_dt):
            # t590u: gross and ex BoJ JGB redemptions, both figures (context; the fiscal vote does not change)
            txt += " en bruto y %s de %s sin los vencimientos de JGB del BoJ" % ("drenaje" if ex5["value"] < 0 else "inyección", _jpy_yen(abs(ex5["value"])))
        bits.append("%s (%s)" % (txt, tf5.get("date") or tf_d_dt))
    if ni5.get("value") is not None:
        bits.append("emisión neta al sector privado 5 sesiones: %s (%s)" % (_jpy_yen(ni5["value"], signed=True), ni5.get("date") or "sin fecha"))
    if gov.get("value") is not None:
        bits.append("cuenta del gobierno: %s (%s)" % (_jpy_yen(gov["value"]), gov.get("date") or "sin fecha"))
    if lead is None:
        fi_msg = "🇯🇵 El Tesoro de Japón (MoF): sin dato del flujo diario de su cuenta del BoJ" + ("; %s" % "; ".join(bits) if bits else "")
    else:
        fi_msg = "🇯🇵 El Tesoro de Japón (MoF) %s" % lead + (" (%s)" % "; ".join(bits) if bits else "")
    flow = lambda v: "inyección" if v > 0 else ("drenaje" if v < 0 else "flujo neutro")
    prov = _entry(fi, "derived", "treasury_provisional_daily")
    if prov.get("value") is not None and prov.get("date") and prov["date"] != tf_d_dt:
        fi_msg += "; provisional del %s: %s de %s" % (prov["date"], flow(prov["value"]), _jpy_yen(abs(prov["value"])))
    sur = _entry(fi, "derived", "treasury_surprise_daily")
    if sur.get("value") is not None and sur.get("date"):
        fi_msg += ("; Treasury surprise del %s (provisional − BoJ projection, contexto sin voto): %s"
                   % (sur["date"], _jpy_yen(sur["value"], signed=True)))
    if proj.get("value") is not None and proj.get("date") and proj.get("status") in ("fresh", "reference"):
        pv = proj["value"]
        fi_msg += ("; BoJ projection para el %s: %s de %s (columna «Projections» del fichero diario del BoJ)"
                   % (proj["date"], flow(pv), _jpy_yen(abs(pv))))
    fi_msg += "."
    return _bulletin(reg, cb_msg, fi_msg, cab_d, tf_d_dt, _direction(ops5), _direction(tf_d_v))

def _build_nzd(cb: dict, fi: dict, reg: dict) -> dict:
    sc_v = _val(cb, "series", "settlement_cash_daily")
    sc_d = _dt(cb, "series", "settlement_cash_daily")
    sc_chg = _chg(cb, "series", "settlement_cash_daily")
    omo_v = _val(cb, "series", "omo_outstanding")
    omo_chg = _chg(cb, "series", "omo_outstanding")
    lsap_v = _val(cb, "series", "lsap_sales_month")
    lsap = "sin dato de ventas LSAP del mes"
    if lsap_v is not None:
        lsap = "ventas LSAP del mes NZ$%s mm" % _es_num(_div(lsap_v, 1000.0), 2)
    cb_msg = (
        "🇳🇿 Banco de la Reserva de Nueva Zelanda (RBNZ): OMO vivas NZ$%s mm (Δ diario NZ$%s mm); "
        "settlement cash de NZ$%s mm (%s, Δ NZ$%s mm); %s."
        % (_es_num(_div(omo_v, 1000.0), 2), _es_num(_div(omo_chg, 1000.0), 2, signed=True),
           _es_num(_div(sc_v, 1000.0), 2), sc_d, _es_num(_div(sc_chg, 1000.0), 2, signed=True), lsap)
    )
    weekly = _entry(fi, "derived", "govt_cash_influence_residual")
    res_v = _val(fi, "derived", "govt_cash_influence_residual")
    res_d = _dt(fi, "derived", "govt_cash_influence_residual")
    week_label = f" · {weekly['week_label']}" if weekly.get("week_label") else ""
    ni5 = _val(fi, "derived", "net_issuance_private_5d")
    ni_d = _dt(fi, "derived", "net_issuance_private_5d")
    weekly_text = "flujo fiscal implícito semanal NZ$%s m (%s%s)" % (
        _es_num(res_v, 1, signed=True), res_d, week_label)
    issuance_text = "emisión neta de bonos y letras al sector privado en 5 sesiones NZ$%s m (%s)" % (
        _es_num(ni5, 1, signed=True), ni_d)
    reads = [(res_d if res_v is not None else "", weekly_text),
             (ni_d if ni5 is not None else "", issuance_text)]
    reads.sort(key=lambda reading: reading[0], reverse=True)
    fi_msg = "🇳🇿 Tesoro de Nueva Zelanda (NZDM): %s; %s." % (reads[0][1], reads[1][1])
    return _bulletin(reg, cb_msg, fi_msg, sc_d, reads[0][0] or "—",
                     _direction(sc_chg), _direction(_val(fi, "series", "treasury_residual_cash")))


def _build_usd(cb: dict, fi: dict, reg: dict) -> dict:
    res_v = _val(cb, "series", "reserves")
    res_d = _dt(cb, "series", "reserves")
    res_chg = _chg(cb, "series", "reserves", 1)
    rrp_v = _val(cb, "series", "on_rrp")
    rrp_dod = _val(cb, "derived", "on_rrp_dod")
    rrp_imp5 = _val(cb, "derived", "on_rrp_impulse_5d")
    tsy_chg = _chg(cb, "series", "treasury_securities", 1)
    cb_dir = _cb_verb(reg, [(tsy_chg, 1), (rrp_dod, -1)], "SOMA y ON RRP")  # t677u: nunca del cambio de reservas
    cb_msg = (
        "🇺🇸 La Reserva Federal (Fed) %s: variación de Treasuries en cartera SOMA de US$%s mm y flujo diario en ON RRP de US$%s mm "
        "(impulso a reservas −ΔON_RRP en 5 sesiones de US$%s mm; stock ON RRP US$%s mm); "
        "las reservas bancarias (WRESBAL) varían %s US$%s mm en la semana hasta US$%s mm (%s; %s)."
        % (
            cb_dir,
            _es_num(_div(tsy_chg, 1000.0), 1, signed=True),
            _es_num(_div(rrp_dod, 1000.0), 1, signed=True),
            _es_num(_div(rrp_imp5, 1000.0), 1, signed=True),
            _es_num(_div(rrp_v, 1000.0), 1),
            _ge_word(res_chg, "al alza en", "a la baja en", "sin dato,"),
            _es_num(_div(res_chg, 1000.0, absolute=True), 1),
            _es_num(_div(res_v, 1000.0), 1),
            res_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    tga_v = _val(fi, "series", "tga_closing")
    tga_d = _dt(fi, "series", "tga_closing")
    tga_dod = _val(fi, "derived", "tga_dod")
    tga_imp = _val(fi, "derived", "tga_reserve_impact")
    ntf_v = _val(fi, "derived", "net_treasury_flow")
    ntf_7d = _val(fi, "derived", "net_treasury_flow_7d")
    if tga_dod is None:
        fi_action = "no publica la variación diaria de su cuenta TGA (sin dato"
    elif tga_dod > 0:
        fi_action = "tuvo un depósito neto en su cuenta TGA de US$%s mm (drenaje de reservas −ΔTGA de US$%s mm" % (
            _es_num(_div(tga_dod, 1000.0, absolute=True), 1),
            _es_num(_div(tga_imp, 1000.0), 1, signed=True),
        )
    elif tga_dod < 0:
        fi_action = "realizó un retiro neto desde su cuenta TGA de US$%s mm (inyección de reservas −ΔTGA de US$%s mm" % (
            _es_num(_div(tga_dod, 1000.0, absolute=True), 1),
            _es_num(_div(tga_imp, 1000.0), 1, signed=True),
        )
    else:
        fi_action = "mantuvo sin cambios su cuenta TGA (US$0,0 mm"
    fi_msg = (
        "🇺🇸 El Tesoro de EE. UU. (DTS) %s el %s, dejando el saldo TGA en US$%s mm; "
        "el flujo fiscal neto (NTF, creación de activos financieros netos MMT) fue de US$%s mm en el día y US$%s mm en 7 sesiones)."
        % (
            fi_action,
            tga_d,
            _es_num(_div(tga_v, 1000.0), 1),
            _es_num(_div(ntf_v, 1000.0), 1, signed=True),
            _es_num(_div(ntf_7d, 1000.0), 1, signed=True),
        )
    )
    return _bulletin(reg, cb_msg, fi_msg, res_d, tga_d, _direction(res_chg), _direction(tga_imp))


def _build_eur(cb: dict, fi: dict, reg: dict) -> dict:
    ex_v = _val(cb, "series", "excess_liquidity")
    ex_d = _dt(cb, "series", "excess_liquidity")
    ex_chg = _chg(cb, "series", "excess_liquidity", 1)
    mp_chg = _chg(cb, "series", "monpol_securities", 1)
    mro_v = _val(cb, "series", "mro_weekly")
    ltro_v = _val(cb, "series", "ltro_weekly")
    cb_dir = _cb_verb(reg, [(mp_chg, 1), (_chg(cb, "series", "mro_weekly", 1), 1), (_chg(cb, "series", "ltro_weekly", 1), 1)],
                      "APP/PEPP, MRO y LTRO")  # t677u: nunca del cambio del exceso de liquidez
    cb_msg = (
        "🇪🇺 El Banco Central Europeo (BCE) %s: variación en la cartera de bonos de política monetaria (APP/PEPP) de €%s mm y "
        "operaciones de refinanciación MRO (€%s mm) y LTRO (€%s mm); el exceso de liquidez varía €%s mm en la semana hasta €%s mm (%s; %s)."
        % (
            cb_dir,
            _es_num(_div(mp_chg, 1000.0), 1, signed=True),
            _es_num(_div(mro_v, 1000.0), 2),
            _es_num(_div(ltro_v, 1000.0), 2),
            _es_num(_div(ex_chg, 1000.0), 1, signed=True),
            _es_num(_div(ex_v, 1000.0), 1),
            ex_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    gd_v = _val(fi, "series", "govt_deposits")
    gd_d = _dt(fi, "series", "govt_deposits")
    gd_wow = _val(fi, "derived", "govt_deposits_wow")
    ni5 = _val(fi, "derived", "net_issuance_private_5d")
    if gd_wow is None:
        fi_action = "no publican la variación semanal de sus depósitos en el Eurosistema (sin dato"
    elif gd_wow > 0:
        fi_action = "tuvieron un depósito neto en el Eurosistema de €%s mm en la semana (drenaje de reservas" % _es_num(_div(gd_wow, 1000.0, absolute=True), 1)
    elif gd_wow < 0:
        fi_action = "realizaron retiros/pagos netos desde el Eurosistema de €%s mm en la semana (inyección de reservas" % _es_num(_div(gd_wow, 1000.0, absolute=True), 1)
    else:
        fi_action = "mantuvieron sin cambios sus depósitos en el Eurosistema (€0,0 mm"
    fi_msg = (
        "🇪🇺 Los Tesoros del área euro %s al %s, situando el saldo de depósitos públicos en €%s mm; "
        "emisión soberana neta en 5 sesiones: €%s mm)."
        % (
            fi_action,
            gd_d,
            _es_num(_div(gd_v, 1000.0), 1),
            _es_num(_div(ni5, 1000.0), 1, signed=True),
        )
    )
    gap = (fi.get("coverage_gap") or {}).get("issuers") or {}
    if gap and ni5 is not None:  # lote 1: an incomplete estimate travels with its warning
        fi_msg = fi_msg[:-2] + " EST, sin subastas de %s)." % ", ".join("%s desde %s" % (i, gap[i]) for i in sorted(gap))
    return _bulletin(reg, cb_msg, fi_msg, ex_d, gd_d, _direction(ex_chg), _direction(gd_wow, invert=True))


def _build_gbp_t597u(cb, fi, rates, banking, reg, en=False):
    from .blocks_gbp_t597u import latest_observations

    blocks = {"central_bank": cb, "fiscal": fi, "rates": rates, "banking": banking}
    latest = {}
    for layer, (section, key, item) in latest_observations(blocks).items():
        latest[layer] = {"label_en": item.get("label_en", item.get("label")), "key": key, "date": item["date"],
                         "value": item["value"], "unit": item.get("unit")}
        for n in (5, 20):
            if item.get("frequency") == "daily":
                latest[layer][f"change_{n}_sessions"] = _chg(blocks[layer], section, key, n)
    verbs = ({"INJECTION": "injects", "DRAIN": "drains", "NEUTRAL": "is neutral"} if en else
             {"INJECTION": "inyecta", "DRAIN": "drena", "NEUTRAL": "queda neutral"})
    gap = "no data" if en else "sin dato"
    regimes = reg.get("regimes", {})
    messages = []
    for layer, label in (("central_bank", "BoE"), ("fiscal", "Treasury" if en else "Tesoro")):
        state = regimes.get(layer, {}).get("confirmed")
        row = latest.get(layer, {})
        controls = {"central_bank": ("repo_apf_net_weekly", "Net STR, ILTR and APF" if en else "Neto STR, ILTR y APF"),
                    "fiscal": ("net_treasury_financing_weekly", "Net Treasury financing" if en else "Financiación neta del Tesoro")}
        k, control = controls[layer]
        tally = _entry(blocks[layer], "derived", k)
        if layer == "fiscal":
            control = tally.get("label_en" if en else "label_es") or control

        def amount(r):
            value = r["value"]
            num = _en_num if en else _es_num
            unit = r.get("unit")
            if unit in ("GBP millions", "GBP billions"):
                bn = value / 1000 if unit == "GBP millions" else value
                return (num(bn / 1000, 2, signed=True) + " tn GBP" if abs(bn) >= 1000 else
                        num(bn, 1, signed=True) + " bn GBP")
            return f"{num(value, 2, signed=True)} {unit or ''}".strip()

        parts = [f"{label} {verbs[state]}" if state in verbs else label]
        if row:
            parts.append(f"{row['label_en']} {amount(row)} ({row['date']})")
        else:
            parts.append(gap)
        if tally.get("value") is not None and row.get("key") != k:
            parts.append(f"{control} {amount(tally)} ({tally['date']})")
        messages.append(" · ".join(parts))
    info = _bulletin(reg, *messages, latest.get("central_bank", {}).get("date"),
                     latest.get("fiscal", {}).get("date"), None, None)
    return dict(info, latest=latest)


def _build_gbp(cb: dict, fi: dict, reg: dict) -> dict:
    res_v = _val(cb, "series", "reserves")
    res_d = _dt(cb, "series", "reserves")
    res_chg = _chg(cb, "series", "reserves", 1)
    str_v = _val(cb, "series", "str_lending")
    str_chg = _chg(cb, "series", "str_lending", 1)
    iltr_v = _val(cb, "series", "ltr_lending")
    iltr_chg = _chg(cb, "series", "ltr_lending", 1)
    apf_chg = _chg(cb, "series", "apf_loan", 1)
    cb_dir = _cb_verb(reg, [(str_chg, 1), (iltr_chg, 1), (apf_chg, 1)], "STR, ILTR y APF")  # t677u: nunca del cambio de reservas
    cb_msg = (
        "🇬🇧 El Banco de Inglaterra (BoE) %s: facilidades de repo STR (£%s mm vivos, Δ £%s mm) e ILTR (£%s mm vivos, Δ £%s mm) "
        "y variación del préstamo APF (Δ £%s mm); las reservas bancarias varían £%s mm en la semana hasta £%s mm (%s; %s)."
        % (
            cb_dir,
            _es_num(_div(str_v, 1000.0), 2),
            _es_num(_div(str_chg, 1000.0), 2, signed=True),
            _es_num(_div(iltr_v, 1000.0), 2),
            _es_num(_div(iltr_chg, 1000.0), 2, signed=True),
            _es_num(_div(apf_chg, 1000.0), 2, signed=True),
            _es_num(_div(res_chg, 1000.0), 2, signed=True),
            _es_num(_div(res_v, 1000.0), 1),
            res_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    ex_v = _val(fi, "derived", "exchequer_residual_weekly")
    ex_d = _dt(fi, "derived", "exchequer_residual_weekly")
    ni5 = _val(fi, "derived", "net_issuance_private_5d")
    gilt_d = _val(fi, "series", "dmo_gilt_auction")
    tbill_d = _val(fi, "series", "dmo_tbill_tender")
    if ex_v is None:
        fi_action = "no publica el residuo semanal del Exchequer (sin dato"
    elif ex_v < 0:
        fi_action = "registró un drenaje fiscal en el residuo semanal del Exchequer de £%s mm" % _es_num(_div(ex_v, 1000.0, absolute=True), 2)
    elif ex_v > 0:
        fi_action = "registró una inyección fiscal en el residuo semanal del Exchequer de £%s mm" % _es_num(_div(ex_v, 1000.0), 2)
    else:
        fi_action = "mantuvo neutro el residuo semanal del Exchequer (£0,0 mm"
    fi_msg = (
        "🇬🇧 El Tesoro británico (HM Treasury / DMO) %s (%s), con emisión neta de gilts y letras al sector privado en 5 sesiones de £%s mm "
        "(última subasta liquidada de gilts £%s mm, letras £%s mm)."
        % (
            fi_action,
            ex_d,
            _es_num(_div(ni5, 1000.0), 2, signed=True),
            _es_num(_div(gilt_d, 1000.0), 2),
            _es_num(_div(tbill_d, 1000.0), 2),
        )
    )
    return _bulletin(reg, cb_msg, fi_msg, res_d, ex_d, _direction(res_chg), _direction(ex_v))


def _build_cad(cb: dict, fi: dict, reg: dict) -> dict:
    res_v = _val(cb, "series", "reserves")
    res_d = _dt(cb, "series", "reserves")
    res_chg = _chg(cb, "series", "reserves", 1)
    repo_v = _val(cb, "series", "liquidity_repos")
    repo_chg = _chg(cb, "series", "liquidity_repos", 1)
    bonds_chg = _chg(cb, "series", "sovereign_bonds", 1)
    cb_dir = _cb_verb(reg, [(repo_chg, 1), (bonds_chg, 1)], "repos y bonos")  # t677u: nunca del cambio de reservas
    cb_msg = (
        "🇨🇦 El Banco de Canadá (BoC) %s: repos de liquidez a plazo en C$%s mm (Δ C$%s mm) y variación de bonos soberanos en cartera de C$%s mm; "
        "las reservas (settlement balances) varían C$%s mm hasta C$%s mm (%s; %s)."
        % (
            cb_dir,
            _es_num(_div(repo_v, 1000.0), 2),
            _es_num(_div(repo_chg, 1000.0), 2, signed=True),
            _es_num(_div(bonds_chg, 1000.0), 2, signed=True),
            _es_num(_div(res_chg, 1000.0), 2, signed=True),
            _es_num(_div(res_v, 1000.0), 2),
            res_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    ga_v = _val(cb, "series", "government_account")
    ga_d = _dt(cb, "series", "government_account")
    ga_chg = _chg(cb, "series", "government_account", 1)
    # t514u: el acumulado 7 d del CSV RG se retiró; se usa la lectura fiscal semanal (−Δ V36628) y la emisión neta de 5 sesiones
    wr = ((fi or {}).get("signals") or {}).get("weekly_reading") or {}
    ni5 = _val(fi, "derived", "net_issuance")
    if ga_chg is None:
        fi_action = "no publica la variación de su cuenta en el BoC (sin dato"
    elif ga_chg > 0:
        fi_action = "tuvo un depósito neto en su cuenta del BoC de C$%s mm (drenaje de reservas" % _es_num(_div(ga_chg, 1000.0, absolute=True), 2)
    elif ga_chg < 0:
        fi_action = "realizó un retiro/desembolso neto desde su cuenta del BoC de C$%s mm (inyección de reservas" % _es_num(_div(ga_chg, 1000.0, absolute=True), 2)
    else:
        fi_action = "mantuvo estable su cuenta en el BoC (C$0,0 mm"
    split = _cad_split(fi, "es")
    if split:
        fi_msg = (
            "🇨🇦 El Tesoro de Canadá (Receptor General) %s al %s, con saldo en cuenta de C$%s mm; "
            "lectura fiscal semanal (−Δ caja del Gobierno en el BoC): Z %s; %s)."
            % (fi_action, ga_d, _es_num(_div(ga_v, 1000.0), 2), _es_num(wr.get("z"), 2, signed=True), split[0])
        )
        return _bulletin(reg, cb_msg, fi_msg, res_d, max([d for d in (ga_d, split[1]) if d and d != "—"] or ["—"]), _direction(res_chg), _direction(ga_chg, invert=True))
    fi_msg = (
        "🇨🇦 El Tesoro de Canadá (Receptor General) %s al %s, con saldo en cuenta de C$%s mm; "
        "lectura fiscal semanal (−Δ caja del Gobierno en el BoC): Z %s; emisión neta al sector privado en 5 sesiones: C$%s mm%s)."
        % (
            fi_action,
            ga_d,
            _es_num(_div(ga_v, 1000.0), 2),
            _es_num(wr.get("z"), 2, signed=True),
            _es_num(_div(-ni5 if ni5 is not None else None, 1000.0), 2, signed=True),
            "" if not ni5 else (", drena reservas" if ni5 < 0 else ", añade reservas"),
        )
    )
    return _bulletin(reg, cb_msg, fi_msg, res_d, ga_d, _direction(res_chg), _direction(ga_chg, invert=True))


def _cad_split(fi: dict, lang: str = "es"):
    """t595u (CAD): principal and coupons apart, desk sign (− = drain) as fiscal.json, plus the daily residual as context.
    Returns (text, freshest date of the quoted figures) or None when the split is not in the JSON (older inputs keep the old text)."""
    pv = _val(fi, "derived", "net_issuance_principal_5d")
    if pv is None:
        return None
    cv = _val(fi, "derived", "bond_coupons_net_5d")
    rv = _val(fi, "derived", "fiscal_flow_ex_financing_daily")
    num = _es_num if lang == "es" else _en_num
    u = "mm" if lang == "es" else "bn"

    def amt(v):
        return "%sC$%s %s" % ("−" if v < 0 else "+" if v > 0 else "", num(_div(v, 1000.0, absolute=True), 2), u)

    def eff(v):
        if lang == "es":
            return " (drena)" if v < 0 else " (inyecta)" if v > 0 else ""
        return " (drains)" if v < 0 else " (injects)" if v > 0 else ""
    pd_ = _dt(fi, "derived", "net_issuance_principal_5d")
    if lang == "es":
        t = "emisión neta de principal en 5 sesiones: %s%s (%s)" % (amt(pv), eff(pv), pd_)
        if cv is not None:
            t += "; cupones (intereses del Estado = gasto público) en 5 sesiones: %s%s" % (amt(cv), eff(cv))
        if rv is not None:
            t += "; flujo fiscal sin financiación (residuo: impuestos − gasto; contexto, sin voto) del %s: %s%s" % (_dt(fi, "derived", "fiscal_flow_ex_financing_daily"), amt(rv), eff(rv))
    else:
        t = "net issuance of principal over 5 sessions: %s%s (%s)" % (amt(pv), eff(pv), pd_)
        if cv is not None:
            t += "; coupons (government interest = public spending) over 5 sessions: %s%s" % (amt(cv), eff(cv))
        if rv is not None:
            t += "; fiscal flow ex financing (residual: taxes − spending; context, no vote) on %s: %s%s" % (_dt(fi, "derived", "fiscal_flow_ex_financing_daily"), amt(rv), eff(rv))
    dates = [d for d in (pd_, _dt(fi, "derived", "bond_coupons_net_5d") if cv is not None else None,
                         _dt(fi, "derived", "fiscal_flow_ex_financing_daily") if rv is not None else None) if d and d != "—"]
    return t, max(dates) if dates else None

_MES_ES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_MON_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _aud_ex_financing_breakdown(fi: dict, lang: str = "es") -> str:
    """t592u (orden de Sander, 7-dic-2026): desglose de la línea del Tesoro del AUD con la misma semana que la serie fiscal:
    saldo fiscal puro (fiscal_flow_net_approx = −Δcaja − emisión neta) · gestión de deuda (emisión neta v2 de la semana).
    Todo sale del JSON (components_weekly); si la semana no está, no se escribe nada."""
    e = ((fi or {}).get("derived") or {}).get("fiscal_flow_net_approx") or {}
    cw = e.get("components_weekly") or {}
    d = e.get("date")
    dates = cw.get("dates") or []
    if not d or d not in dates:
        return ""
    i = dates.index(d)
    pure = (cw.get("pure_fiscal_balance") or [None] * len(dates))[i]
    debt = (cw.get("debt_management_net_issuance") or [None] * len(dates))[i]
    if pure is None or debt is None:
        return ""
    dt = datetime.strptime(d[:10], "%Y-%m-%d")
    if lang == "en":
        return " · pure fiscal balance %s bn · debt management %s bn (week to %d-%s)" % (
            _en_num(_div(pure, 1000.0), 2, signed=True), _en_num(_div(debt, 1000.0), 2, signed=True), dt.day, _MON_EN[dt.month - 1])
    return " · saldo fiscal puro %s mm · gestión de deuda %s mm (semana al %d-%s)" % (
        _es_num(_div(pure, 1000.0), 2, signed=True), _es_num(_div(debt, 1000.0), 2, signed=True), dt.day, _MES_ES[dt.month - 1])


def _build_aud(cb: dict, fi: dict, reg: dict) -> dict:
    es_v = _val(cb, "series", "es_balances_daily")
    es_d = _dt(cb, "series", "es_balances_daily")
    es_chg = _chg(cb, "series", "es_balances_daily", 1)
    omo_v = _val(cb, "derived", "omo_outstanding")
    inv_chg = _chg(cb, "series", "aud_investments", 1)
    cb_dir = _cb_verb(reg, [(_chg(cb, "derived", "omo_outstanding", 1), 1), (inv_chg, 1)], "OMO y bonos")  # t677u: nunca del cambio ES
    cb_msg = (
        "🇦🇺 El Banco de la Reserva de Australia (RBA) %s: operaciones OMO vivas en A$%s mm y variación semanal de bonos en AUD de A$%s mm; "
        "los saldos de liquidación (ES balances) varían A$%s mm hasta A$%s mm (%s; %s)."
        % (
            cb_dir,
            _es_num(_div(omo_v, 1000.0), 2),
            _es_num(_div(inv_chg, 1000.0), 2, signed=True),
            _es_num(_div(es_chg, 1000.0), 2, signed=True),
            _es_num(_div(es_v, 1000.0), 2),
            es_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    ga_v = _val(cb, "series", "government_account")
    ga_d = _dt(cb, "series", "government_account")
    ff_w = _val(fi, "derived", "fiscal_flow_weekly")
    ni5 = _aud_net_issuance_5d(fi)
    if ff_w is None:
        fi_action = "no publica el flujo semanal de su cuenta en el RBA (sin dato"
    elif ff_w < 0:
        fi_action = "tuvo un depósito neto en su cuenta del RBA de A$%s mm en la semana (drenaje de reservas" % _es_num(_div(ff_w, 1000.0, absolute=True), 2)
    elif ff_w > 0:
        fi_action = "realizó pagos netos desde su cuenta del RBA de A$%s mm en la semana (inyección de reservas" % _es_num(_div(ff_w, 1000.0), 2)
    else:
        fi_action = "mantuvo sin cambios su cuenta en el RBA (A$0,0 mm"
    fi_msg = (
        "🇦🇺 El Tesoro australiano (AOFM) %s al %s, situando el saldo oficial en A$%s mm; "
        "emisión neta de bonos AGS y Treasury Notes en 5 sesiones: A$%s mm)."
        % (
            fi_action,
            ga_d,
            _es_num(_div(ga_v, 1000.0), 2),
            _es_num(_div(ni5, 1000.0), 2, signed=True),
        )
    )
    # t592u: las piezas 1 y 2 del AUD van ahora en la línea Desglose común (t694u, ingest/desglose.py)
    return _bulletin(reg, cb_msg, fi_msg, es_d, ga_d, _direction(es_chg), _direction(ff_w))


def _build_chf(cb: dict, fi: dict, reg: dict) -> dict:
    sd_v = _val(cb, "series", "sight_deposits_domestic_weekly")
    sd_d = _dt(cb, "series", "sight_deposits_domestic_weekly")
    sd_chg = _chg(cb, "series", "sight_deposits_domestic_weekly", 1)
    bills_w = _val(cb, "derived", "bills_maturing_week")
    bills_stock = _val(cb, "series", "snb_bills")
    repos_stock = _val(cb, "series", "absorbing_repos")
    cb_dir = _cb_verb(reg, [(_chg(cb, "series", "snb_bills", 1), -1), (_chg(cb, "series", "absorbing_repos", 1), -1)],
                      "SNB Bills y repos", drain_word="absorbe liquidez")  # t677u: nunca del cambio de los depósitos a la vista
    # t683u: sin dato de vencimientos → «sin dato de vencimientos semanales de SNB Bills» (antes «… por sin dato»)
    bills_txt = ("vencimientos semanales de SNB Bills por CHF %s mm" % _es_num(_div(bills_w, 1000.0), 2)) if bills_w is not None \
        else "sin dato de vencimientos semanales de SNB Bills"
    cb_msg = (
        "🇨🇭 El Banco Nacional Suizo (SNB) %s: %s (stock SNB Bills CHF %s mm, "
        "repos de absorción CHF %s mm); los depósitos a la vista domésticos varían CHF %s mm en la semana hasta CHF %s mm (%s; %s)."
        % (
            cb_dir,
            bills_txt,
            _es_num(_div(bills_stock, 1000.0), 1),
            _es_num(_div(repos_stock, 1000.0), 1),
            _es_num(_div(sd_chg, 1000.0), 2, signed=True),
            _es_num(_div(sd_v, 1000.0), 1),
            sd_d,
            RESERVES_NEUTRAL["es"],
        )
    )

    ni5 = _val(fi, "derived", "net_issuance_private_5d")
    ni5_d = _dt(fi, "derived", "net_issuance_private_5d")
    conf_v = _val(fi, "series", "amounts_due_to_confederation")
    conf_mom = _val(fi, "derived", "confed_cash_mom")
    if ni5 is None:
        fi_action = "no publica el flujo neto de emisión soberana en 5 sesiones (sin dato)"
    elif ni5 < 0:
        fi_action = "drenó liquidez mediante emisión neta de letras MMDRC y bonos al sector privado de CHF %s mm en 5 sesiones" % _es_num(_div(ni5, 1000.0, absolute=True), 2)
    elif ni5 > 0:
        fi_action = "inyectó liquidez por vencimientos netos de letras MMDRC y bonos de CHF %s mm en 5 sesiones" % _es_num(_div(ni5, 1000.0), 2)
    else:
        fi_action = "mantuvo un flujo neto nulo de emisión soberana en 5 sesiones (CHF 0,00 mm)"
    fi_msg = (
        "🇨🇭 La Tesorería Federal Suiza (Confederación) %s (%s; saldo en cuenta del SNB CHF %s mm, variación mensual CHF %s mm)."
        % (
            fi_action,
            ni5_d,
            _es_num(_div(conf_v, 1000.0), 2),
            _es_num(_div(conf_mom, 1000.0), 2, signed=True),
        )
    )
    return _bulletin(reg, cb_msg, fi_msg, sd_d, ni5_d, _direction(sd_chg), _direction(ni5))


BUILDERS = {
    "jpy": _build_jpy,
    "nzd": _build_nzd,
    "usd": _build_usd,
    "eur": _build_eur,
    "gbp": _build_gbp,
    "cad": _build_cad,
    "aud": _build_aud,
    "chf": _build_chf,
}


# ───────────── t547u · orden expresa de Sander 6-dic-2026: boletín en inglés para el panel (solo CAD y AUD) ─────────────
# Gemelas de _build_cad / _build_aud: las mismas entradas, las mismas cifras (formato inglés, «bn» en vez de «mm») y la misma estructura.
# El boletín español no cambia; el inglés viaja aparte en agent.json → liquidity_bulletin_en.
def _en_num(v: Optional[float], dec: int = 1, signed: bool = False) -> str:
    if v is None:
        return "—"
    while dec < 4 and v != 0 and round(v, dec) == 0:
        dec += 1
    s = ("{:,.%df}" % dec).format(abs(v))
    if v < 0:
        return "−" + s
    if signed and v > 0:
        return "+" + s
    return s


def _build_cad_en(cb: dict, fi: dict, reg: dict) -> dict:
    res_v = _val(cb, "series", "reserves")
    res_d = _dt(cb, "series", "reserves")
    res_chg = _chg(cb, "series", "reserves", 1)
    repo_v = _val(cb, "series", "liquidity_repos")
    repo_chg = _chg(cb, "series", "liquidity_repos", 1)
    bonds_chg = _chg(cb, "series", "sovereign_bonds", 1)
    cb_dir = _cb_verb(reg, [(repo_chg, 1), (bonds_chg, 1)], "repos and bonds", lang="en")  # t677u
    cb_msg = (
        "🇨🇦 The Bank of Canada (BoC) %s: term liquidity repos at C$%s bn (Δ C$%s bn) and a change in sovereign bonds held of C$%s bn; "
        "reserves (settlement balances) change C$%s bn to C$%s bn (%s; %s)."
        % (
            cb_dir,
            _en_num(_div(repo_v, 1000.0), 2),
            _en_num(_div(repo_chg, 1000.0), 2, signed=True),
            _en_num(_div(bonds_chg, 1000.0), 2, signed=True),
            _en_num(_div(res_chg, 1000.0), 2, signed=True),
            _en_num(_div(res_v, 1000.0), 2),
            res_d,
            RESERVES_NEUTRAL["en"],
        )
    )
    ga_v = _val(cb, "series", "government_account")
    ga_d = _dt(cb, "series", "government_account")
    ga_chg = _chg(cb, "series", "government_account", 1)
    wr = ((fi or {}).get("signals") or {}).get("weekly_reading") or {}
    ni5 = _val(fi, "derived", "net_issuance")
    if ga_chg is None:
        fi_action = "does not publish the change in its BoC account (no datum"
    elif ga_chg > 0:
        fi_action = "made a net deposit into its BoC account of C$%s bn (reserve drain" % _en_num(_div(ga_chg, 1000.0, absolute=True), 2)
    elif ga_chg < 0:
        fi_action = "made a net withdrawal/disbursement from its BoC account of C$%s bn (reserve injection" % _en_num(_div(ga_chg, 1000.0, absolute=True), 2)
    else:
        fi_action = "kept its BoC account stable (C$0.0 bn"
    split = _cad_split(fi, "en")
    if split:
        fi_msg = (
            "🇨🇦 The Government of Canada Treasury (Receiver General) %s as of %s, with an account balance of C$%s bn; "
            "weekly fiscal reading (−Δ Government cash at the BoC): Z %s; %s)."
            % (fi_action, ga_d, _en_num(_div(ga_v, 1000.0), 2), _en_num(wr.get("z"), 2, signed=True), split[0])
        )
        return {"cb_message": _message(cb_msg, "no data"), "treasury_message": _message(fi_msg, "no data")}
    fi_msg = (
        "🇨🇦 The Government of Canada Treasury (Receiver General) %s as of %s, with an account balance of C$%s bn; "
        "weekly fiscal reading (−Δ Government cash at the BoC): Z %s; net issuance to the private sector over 5 sessions: C$%s bn%s)."
        % (
            fi_action,
            ga_d,
            _en_num(_div(ga_v, 1000.0), 2),
            _en_num(wr.get("z"), 2, signed=True),
            _en_num(_div(-ni5 if ni5 is not None else None, 1000.0), 2, signed=True),
            "" if not ni5 else (", drains reserves" if ni5 < 0 else ", adds reserves"),
        )
    )
    return {"cb_message": _message(cb_msg, "no data"), "treasury_message": _message(fi_msg, "no data")}


def _build_aud_en(cb: dict, fi: dict, reg: dict) -> dict:
    es_v = _val(cb, "series", "es_balances_daily")
    es_d = _dt(cb, "series", "es_balances_daily")
    es_chg = _chg(cb, "series", "es_balances_daily", 1)
    omo_v = _val(cb, "derived", "omo_outstanding")
    inv_chg = _chg(cb, "series", "aud_investments", 1)
    cb_dir = _cb_verb(reg, [(_chg(cb, "derived", "omo_outstanding", 1), 1), (inv_chg, 1)], "OMO and bonds", lang="en")  # t677u
    cb_msg = (
        "🇦🇺 The Reserve Bank of Australia (RBA) %s: OMO outstanding at A$%s bn and a weekly change in AUD bonds of A$%s bn; "
        "settlement balances (ES balances) change A$%s bn to A$%s bn (%s; %s)."
        % (
            cb_dir,
            _en_num(_div(omo_v, 1000.0), 2),
            _en_num(_div(inv_chg, 1000.0), 2, signed=True),
            _en_num(_div(es_chg, 1000.0), 2, signed=True),
            _en_num(_div(es_v, 1000.0), 2),
            es_d,
            RESERVES_NEUTRAL["en"],
        )
    )
    ga_v = _val(cb, "series", "government_account")
    ga_d = _dt(cb, "series", "government_account")
    ff_w = _val(fi, "derived", "fiscal_flow_weekly")
    ni5 = _aud_net_issuance_5d(fi)
    if ff_w is None:
        fi_action = "does not publish the weekly flow of its RBA account (no datum"
    elif ff_w < 0:
        fi_action = "made a net deposit into its RBA account of A$%s bn in the week (reserve drain" % _en_num(_div(ff_w, 1000.0, absolute=True), 2)
    elif ff_w > 0:
        fi_action = "made net payments from its RBA account of A$%s bn in the week (reserve injection" % _en_num(_div(ff_w, 1000.0), 2)
    else:
        fi_action = "kept its RBA account unchanged (A$0.0 bn"
    fi_msg = (
        "🇦🇺 The Australian Treasury (AOFM) %s as of %s, bringing the official balance to A$%s bn; "
        "net issuance of AGS and Treasury Notes over 5 sessions: A$%s bn)."
        % (
            fi_action,
            ga_d,
            _en_num(_div(ga_v, 1000.0), 2),
            _en_num(_div(ni5, 1000.0), 2, signed=True),
        )
    )
    # t592u: piezas 1 y 2 en la línea Desglose común (t694u)
    return {"cb_message": _message(cb_msg, "no data"), "treasury_message": _message(fi_msg, "no data")}


BUILDERS_EN = {"cad": _build_cad_en, "aud": _build_aud_en}


def build_en_for_ccy(ccy: str, root: str = ROOT) -> Optional[dict]:
    """t547u: liquidity_bulletin_en (solo CAD y AUD): los mensajes del boletín en inglés, con las mismas entradas que el español."""
    c = ccy.lower()
    if c not in BUILDERS_EN and c != "gbp":
        return None
    d = os.path.join(root, "data", c)
    cb = _rj(os.path.join(d, "central_bank.json")) or {}
    fi = _rj(os.path.join(d, "fiscal.json")) or {}
    reg = _rj(os.path.join(d, "regime.json")) or {}
    if c == "gbp":
        rt = _rj(os.path.join(d, "rates.json")) or {}
        bk = _rj(os.path.join(d, "banking.json")) or {}
        out = _build_gbp_t597u(cb, fi, rt, bk, reg, en=True)
    else:
        out = BUILDERS_EN[c](cb, fi, reg)
    from . import desglose as DG  # t694u: gemela en inglés de la línea Desglose
    if isinstance(out, dict):
        out["treasury_message"] = out.get("treasury_message", "") + DG.line(c, fi, cb, "en")
    return out


def build_for_ccy(ccy: str, root: str = ROOT, write_agent: bool = True) -> dict:
    c = ccy.lower()
    d = os.path.join(root, "data", c)
    cb = _rj(os.path.join(d, "central_bank.json")) or {}
    fi = _rj(os.path.join(d, "fiscal.json")) or {}
    reg = _rj(os.path.join(d, "regime.json")) or {}
    R = reg.get("regimes") or {}
    if c == "gbp" and cb.get("method_tag") == "gbp_t597u_repo_apf":
        rt = _rj(os.path.join(d, "rates.json")) or {}
        bk = _rj(os.path.join(d, "banking.json")) or {}
        info = _build_gbp_t597u(cb, fi, rt, bk, reg)
    else:
        info = BUILDERS[c](cb, fi, reg)
    # t694u (t677u punto 3, t686u): línea «Desglose» al final del bloque del Tesoro; LGFA del NZD en la línea del BC, sin voto.
    from . import desglose as DG
    info["treasury_message"] = info.get("treasury_message", "") + DG.line(c, fi, cb, "es")
    info["treasury_breakdown_identity"] = DG.identity(c, fi, cb)
    if c == "nzd":
        info["cb_message"] = info.get("cb_message", "") + DG.lgfa_line(cb, "es")
    bulletin = {
        "ccy": c.upper(),
        "flag": FLAGS.get(c, ""),
        "as_of": reg.get("as_of"),
        "general_regime": (R.get("general") or {}).get("regime") or reg.get("regime"),
        "cb_regime": (R.get("central_bank") or {}).get("regime"),
        "fiscal_regime": (R.get("fiscal") or {}).get("regime"),
        **info,
    }
    if write_agent:
        ap = os.path.join(d, "agent.json")
        agent = _rj(ap)
        if isinstance(agent, dict):
            agent["liquidity_bulletin"] = bulletin
            _wj(ap, agent)
    return bulletin


def generate_report(root: str = ROOT, write: bool = True, write_out: Optional[str] = None) -> dict:
    rep_path = write_out or os.path.join(root, "data", "mesa", "liquidity_report.json")
    prev_rep = _rj(rep_path) or {}
    prev_ccys = prev_rep.get("currencies") or {}

    currencies: Dict[str, dict] = {}
    changes: List[dict] = []
    summary_lines: List[str] = []
    messages: List[dict] = []

    for c in CCYS:
        b = build_for_ccy(c, root=root, write_agent=write)
        C = c.upper()
        p = prev_ccys.get(C) or {}
        changed_reasons = []
        if p:
            def _moved(a, b_):
                return a is not None and b_ is not None and a != b_
            if _moved(b.get("cb_date"), p.get("cb_date")):
                changed_reasons.append("nuevo dato BC (%s)" % b.get("cb_date"))
            if _moved(b.get("treasury_date"), p.get("treasury_date")):
                changed_reasons.append("nuevo dato Tesoro (%s)" % b.get("treasury_date"))
            if _moved(b.get("cb_direction"), p.get("cb_direction")):
                changed_reasons.append("giro flujo BC (%s → %s)" % (p.get("cb_direction"), b.get("cb_direction")))
            if _moved(b.get("treasury_direction"), p.get("treasury_direction")):
                changed_reasons.append("giro flujo Tesoro (%s → %s)" % (p.get("treasury_direction"), b.get("treasury_direction")))
            if _moved(b.get("general_regime"), p.get("general_regime")):
                changed_reasons.append("cambio régimen general (%s → %s)" % (p.get("general_regime"), b.get("general_regime")))
        else:
            changed_reasons.append("boletín inicial")

        b["changed"] = bool(changed_reasons)
        b["change_reasons"] = changed_reasons
        currencies[C] = b
        if changed_reasons:
            changes.append({"ccy": C, "reasons": changed_reasons, "cb_message": b["cb_message"], "treasury_message": b["treasury_message"]})
        summary_lines.append(b["cb_message"])
        summary_lines.append(b["treasury_message"])
        messages.append({"currency": C, "actor": "Banco Central", "text": b["cb_message"]})
        messages.append({"currency": C, "actor": "Tesoro", "text": b["treasury_message"]})

    report = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": "Boletín Operativo de Liquidez MMT G8 (Bancos Centrales y Tesoros)",
        "priority_rule": "1º Diaria (prioridad máxima) → 2º Semanal → 3º Mensual (solo cuando no queda más remedio)",
        "changes_count": len(changes),
        "changes": changes,
        "currencies": currencies,
        "messages": messages,
        "bulletin_text": "\n".join(summary_lines),
    }
    if write or write_out:
        _wj(rep_path, report)
    return report


generate_all_reports = generate_report



def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", default=None)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    if a.ccy:
        b = build_for_ccy(a.ccy, write_agent=not a.no_write)
        print(b["cb_message"])
        print(b["treasury_message"])
        return 0
    rep = generate_report(write=not a.no_write)
    print(rep["bulletin_text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
