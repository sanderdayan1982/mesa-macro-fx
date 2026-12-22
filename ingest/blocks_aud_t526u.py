"""t526u (orden de Sander 6-dic-2026) · AUD · capas A/B, calendarios reales y derivadas heredadas, fases por activo, alarma de compras
en firme, base monetaria aproximada, flujo fiscal neto aproximado, transmisión por precio (banca A) con D1/D3 como B, coherencia con
el objetivo de los tipos administrados, etiquetas en español. Se aplica después de los constructores v0.2/v0.4 y de funding_aud.

Reglas t511u–t517u: B (mensual · referencia) vota 0,15 solo si está al día con su calendario; si no, A recibe el 100 %.
CONTRADICE → bandera <CAPA>_DIVERGENTE y confianza un nivel abajo. Nada se imputa."""
from __future__ import annotations

import csv
import os
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from . import quality as Q
from . import series as S
from .blocks import (entry, inherit_calendar, confirm_state, confirm_text, layer_mix, month_es, target_coherence, _CONF_DOWN,
                     TRANSMISSION_PRICE_RULE, DIRECTION_SIGN, now_iso)
from .series import Series

from . import narrative as _N

# t536u: sin diccionarios propios; alias de las tablas de narrative.py (GEN_ES y hermanas).
NIVEL_ES = _N.LEVEL_ES_SERIES
LABEL_ES = {**_N.REG_ES, **_N.TRANSMISSION_ES}
OK = ("fresh", "source_current")


def _today() -> date:
    return Q.datetime.now(timezone.utc).date()


def _cur(e: Optional[dict]) -> bool:
    return isinstance(e, dict) and e.get("status") in OK and e.get("calendar_status") != "stale"


def _ser(data: Dict[str, Series], sid: Optional[str]) -> Series:
    return S.clean(data.get(sid, [])) if sid else []


# ═══════════════ calendars (t526u 3) ═══════════════
def apply_calendars(cfg: dict, blocks: Dict[str, dict]) -> None:
    spec = cfg.get("calendars_t526u") or {}
    today = _today()
    for full, cal in (spec.get("series") or {}).items():
        bname, key = full.split(".", 1)
        e = ((blocks.get(bname) or {}).get("series") or {}).get(key)
        if not isinstance(e, dict) or not e.get("date") or e.get("status") in ("unavailable", "incoherent"):
            continue
        r = Q.real_calendar_freshness(date.fromisoformat(e["date"][:10]), today, cal, cfg)
        e["status"] = r["status"] if e.get("status") != "degraded" else "degraded"
        e["calendar_status"] = r["status"]
        for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
            e.pop(k, None)
            if r.get(k):
                e[k] = r[k]
    for full, cal in (spec.get("derived_direct") or {}).items():
        bname, key = full.split(".", 1)
        e = ((blocks.get(bname) or {}).get("derived") or {}).get(key)
        if isinstance(e, dict) and e.get("date") and e.get("status") != "unavailable":
            r = Q.real_calendar_freshness(date.fromisoformat(e["date"][:10]), today, cal, cfg)
            e["status"] = e["calendar_status"] = r["status"]
            for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
                e.pop(k, None)
                if r.get(k):
                    e[k] = r[k]
    for full, srcs in (spec.get("derived") or {}).items():
        bname, key = full.split(".", 1)
        blk = blocks.get(bname) or {}
        e = (blk.get("derived") or {}).get(key)
        if not isinstance(e, dict) or "status" not in e:
            continue
        objs = []
        for s in srcs:
            b2, k2 = s.split(".", 1)
            objs.append(((blocks.get(b2) or {}).get("series") or {}).get(k2))
        inherit_calendar(e, objs, srcs)


def drop_pending(blocks: Dict[str, dict]) -> None:
    """entries without a source (pending by design) are not built: they would only add noise to «retenidas»."""
    for blk in blocks.values():
        for c in ("series", "derived"):
            cont = blk.get(c) or {}
            for k in list(cont):
                e = cont[k]
                if isinstance(e, dict) and e.get("status") == "unavailable" and not e.get("source_id") and e.get("value") is None:
                    del cont[k]


# ═══════════════ 1 · central bank ═══════════════
def _phase(cfg: dict, d: str, omo_wow: Optional[float], hold_mom: Optional[float]) -> dict:
    ph = cfg["blocks"]["central_bank"]["phases"]
    win = {w["phase"]: w for w in ph["windows"]}
    if win["QE"]["from"] <= d <= win["QE"]["to"]:
        p = "QE"
    elif d >= win["REPOSICIÓN"]["from"] and omo_wow is not None and omo_wow > 0:
        p = "REPOSICION"  # t536u: código sin tilde, como el CAD; el español (REPOSICIÓN) lo escribe phase_es desde PHASE_ES
    elif d >= win["QT"]["from"] and hold_mom is not None and hold_mom < 0:
        p = "QT"
    else:
        p = "ESTABLE"
    return {"phase": p, "origin": win.get(_N.PHASE_ES.get(p, p), {}).get("origin") or win["ESTABLE"]["origin"]}


def central_bank(cfg: dict, cb: dict, data: Dict[str, Series], hist_dir: str) -> None:
    b = cfg["blocks"]["central_bank"]
    sc = b["series"]
    E, D = cb["series"], cb["derived"]
    unit = cfg["units"]["balance_sheet"]
    for k in [k for k, s in sc.items() if s.get("alarm_only")]:
        E.pop(k, None)
    for k, s in sc.items():
        if s.get("block") == "B" and k in E:
            E[k]["role"] = "reference_monthly"
            E[k]["badge"] = "mensual · referencia"
            E[k]["layer_block"] = "B"
        if s.get("note") and k in E:
            E[k]["equivalence_note"] = s["note"]
    # base monetaria aproximada (semanal) = billetes + saldos ES (A1)
    notes, res = _ser(data, sc["notes_in_circulation"]["id"]), _ser(data, sc["reserves"]["id"])
    mb = S.merge_series(notes, res, lambda a, r: round(a + r, 1))
    D["money_base_approx"] = entry("money_base_approx", mb, "Base monetaria aproximada (billetes ARBALNOIW + saldos ES ARBALESBW, semanal)", "weekly", unit, cfg,
                                   source_id="ARBALNOIW + ARBALESBW", status="fresh" if mb else "unavailable",
                                   equivalence_note="aproximada: sustituye a la serie mensual de base monetaria retirada (CSV en history/aud/_retiradas/). Componentes: billetes %s · saldos ES %s" % (
                                       notes[-1][1] if notes else "—", res[-1][1] if res else "—"))
    D["money_base_approx"]["components"] = {"ARBALNOIW": notes[-1][1] if notes else None, "ARBALESBW": res[-1][1] if res else None}
    D["money_base_approx"]["aproximada"] = True
    mbw = S.pct_change_series(mb)
    D["money_base_approx_wow"] = entry("money_base_approx_wow", mbw, "Base monetaria aproximada Δ% semanal", "weekly", "%", cfg, status="fresh" if mbw else "unavailable")
    # calendario de vencimientos de la cartera del RBA (A3.1 por bono) — eventos futuros
    p = os.path.join(hist_dir, "rba_a3.1_ags_bonds.csv")
    if os.path.exists(p):
        from . import ops_aud_holdings as H
        rows = H.parse_a31_csv(open(p, encoding="utf-8").read())
        if rows:
            last = max(r["date"] for r in rows)
            today = _today().isoformat()
            fut = sorted([r for r in rows if r["date"] == last and r["maturity"] > today], key=lambda r: r["maturity"])
            D["rba_maturity_calendar"] = {"label": "Calendario de vencimientos de la cartera del RBA (A3.1 por bono)", "value": round(sum(r["holding"] for r in fut[:4]), 1) if fut else 0.0,
                                          "unit": unit, "status": "fresh", "date": last, "frequency": "monthly", "role": "reference_monthly", "badge": "mensual · referencia",
                                          "events": [{"fecha": r["maturity"], "bono": r["description"].strip(), "tenencia_rba": r["holding"]} for r in fut[:8]],
                                          "note": b["interpretation_rule"]}
    # alarma de compras en firme
    oa = b["outright_alarm"]
    buys = [(d, v) for sid in (sc["outright_bonds"]["id"], sc["outright_discount"]["id"]) for d, v in _ser(data, sid) if v and v > 0]
    last_buy = max(buys) if buys else None
    alarm = bool(last_buy and last_buy[0] > oa["after"])
    D["rba_outright_purchase"] = {"label": "Compras en firme del RBA después del fin del programa (alarma)", "value": alarm, "status": "fresh" if buys else "unavailable",
                                  "date": last_buy[0] if last_buy else None, "last_purchase": {"fecha": last_buy[0], "importe": last_buy[1]} if last_buy else None,
                                  "flag": oa["flag"] if alarm else None, "origin": oa["origin"], "source_id": "AROMOBFVD / AROMODFVD"}
    # fases por el activo que crece
    omo = S.add_series(_ser(data, sc["omo_reverse_repos"]["id"]), _ser(data, sc["omo_triparty"]["id"]))
    omo_w = None
    if omo:
        d_last = omo[-1][0]
        ref = (date.fromisoformat(d_last) - timedelta(days=7)).isoformat()
        prev = [v for d, v in omo if d <= ref]
        omo_w = round(omo[-1][1] - prev[-1], 1) if prev else None
    hold = (E.get("apf_holdings_a31") or {})
    hm = hold.get("change_abs")
    asof = omo[-1][0] if omo else (hold.get("date") or _today().isoformat())
    ph = _phase(cfg, asof, omo_w, hm)
    D["balance_sheet_phase"] = {"label": "Fase del balance del RBA (por el activo que crece)", "value": None, "phase": ph["phase"], "status": "fresh", "date": asof,
                                "omo_change_7d": omo_w, "rba_bond_holdings_change_month": hm, "origin": ph["origin"], "rule": b["phases"]["rule"]}
    # lectura B: A4 (mercado) vota si está activa y al día; A3.1 = CONTEXTO (t529u: no vota, para no contar dos veces con la capa fiscal)
    br = b["b_reading"]
    fxm = E.get("fx_market")
    b_dir = None
    b_cur = False
    if br["a4_fx_market"].get("active") and fxm and fxm.get("value") is not None:
        v = fxm["value"]
        b_dir = "INYECTA" if v > 0 else "DRENA" if v < 0 else "ESTABLE"
        b_cur = _cur(fxm)
    a31_dir = br["a31_holdings"]["direction"]
    a31c = br["a31_holdings"]
    tot = E.get("a31_total") or {}
    D["a31_context"] = {"label": a31c["label"][0].upper() + a31c["label"][1:], "value": tot.get("value"), "unit": tot.get("unit"), "date": tot.get("date"),
                        "change_abs": tot.get("change_abs"), "change_pct": tot.get("change_pct"), "status": "fresh" if tot.get("value") is not None else "unavailable",
                        "frequency": "monthly", "role": "context", "badge": "contexto", "etiqueta": a31c["etiqueta"], "vota": False, "weight": 0.0,
                        "origin": a31c["origin"], "source_id": "A3.1 (ARBAAASTW total)"}
    for k in ("calendar", "next_publication", "publication_date"):
        if k in tot:
            D["a31_context"][k] = tot[k]
    a31_split(cfg, cb, data)
    sg = cb["signals"]
    sa = sg.get("score")
    a_dir = None if sa is None else ("INYECTA" if sa >= b["score_label_cut"]["injection_at_least"] else "DRENA" if sa <= b["score_label_cut"]["drain_at_most"] else "ESTABLE")
    _mix_layer(cfg, b, cb, a_dir, b_dir, b_cur, fxm, "BANCO_CENTRAL_DIVERGENTE", "transacciones de divisas del RBA (A4, %s)" % month_es((fxm or {}).get("date")),
               extra={"a31": {"direction": a31_dir, "etiqueta": a31c["etiqueta"], "vota": False, "nota": a31c["origin"]}})
    if alarm:
        sg.setdefault("flags", []).append(oa["flag"])



def a31_split(cfg: dict, cb: dict, data: Dict[str, Series]) -> None:
    """t591u (orden de Sander, 7-dic-2026): la A3.1 separada en AGS (Commonwealth) y semis (estados y territorios).
    Δ mensual de cada tenencia, de su propia serie del RBA (AGBTNHTOT / SEMISHTOT). Contexto, sin voto, peso 0."""
    b = cfg["blocks"]["central_bank"]
    sp = b.get("a31_split") or {}
    unit = cfg["units"]["balance_sheet"]
    for key, c in (sp.get("series") or {}).items():
        sid = b["series"][c["from"]]["id"]
        lev = S.clean(_ser(data, sid))
        ch = [(d, round(v - pv, 1)) for (_, pv), (d, v) in zip(lev, lev[1:])]
        e = entry(key, ch, c["label"], "monthly", unit, cfg, source_id="Δ" + sid, status="fresh" if ch else "unavailable", equivalence_note=c["note"])
        e.update({"role": "context", "badge": "contexto", "etiqueta": sp["etiqueta"], "vota": False, "votes": False, "weight": 0.0, "origin": sp["origin"]})
        cb["derived"][key] = e


A31_ENTRIES = (("central_bank", "series", "apf_holdings_a31"), ("central_bank", "series", "a31_total"), ("central_bank", "series", "a31_ags"),
               ("central_bank", "series", "a31_semis"), ("central_bank", "derived", "a31_context"), ("central_bank", "derived", "rba_maturity_calendar"),
               ("central_bank", "derived", "rba_ags_holdings_change_month"), ("central_bank", "derived", "rba_semis_holdings_change_month"),
               ("fiscal", "derived", "tb_rba_share"), ("fiscal", "derived", "tb_rba_total"))


def a31_source_publication(hist_dir: str) -> Optional[str]:
    """t592u (orden de Sander, 7-dic-2026): fecha de publicación que el propio RBA escribe en la fila «Publication date» de la A3.1
    (history/aud/rba_a3.1_ags_bonds.csv). No sale de ninguna regla de días."""
    p = os.path.join(hist_dir, "rba_a3.1_ags_bonds.csv")
    if not os.path.exists(p):
        return None
    from . import ops_aud_holdings as H
    pds = sorted({r["publication_date"] for r in H.parse_a31_csv(open(p, encoding="utf-8").read()) if r.get("publication_date")})
    return pds[-1] if pds else None


def a31_publication(cfg: dict, blocks: Dict[str, dict], hist_dir: str) -> None:
    """Sustituye el «published» de fin de mes de rba_monthly_m1 por la fecha real de publicación de la A3.1, solo en las series de la A3.1."""
    spec = cfg.get("a31_publication_t592u") or {}
    pub = a31_source_publication(hist_dir)
    if not pub:
        return
    for bname, sec, key in A31_ENTRIES:
        e = (((blocks.get(bname) or {}).get(sec) or {}).get(key))
        if not isinstance(e, dict) or not e.get("date") or e.get("calendar") != "rba_monthly_m1":
            continue
        e["published"] = pub
        e["published_source"] = spec.get("source", "RBA A3.1 · fila «Publication date»")

def _mix_layer(cfg, bcfg, blk, a_dir, b_dir, b_cur, b_entry, flag, b_text, extra=None) -> None:
    sg = blk["signals"]
    state = confirm_state(a_dir or "NO SIGNAL", b_dir, not b_cur)
    mix = layer_mix(bcfg)
    b_score = {"INYECTA": 1.0, "DRENA": -1.0, "ESTABLE": 0.0}.get(b_dir) if (b_cur and b_dir) else None
    sa = sg.get("score")
    if sa is not None and b_score is not None:
        sg["score"] = round(mix["A"] * sa + mix["B"] * b_score, 4)
    conf = sg.get("confidence", "alta")
    flags = [f for f in sg.get("flags", []) if f != flag]
    if state == "CONTRADICE":
        flags.append(flag)
        conf = _CONF_DOWN.get(conf, "baja")
    sg["flags"] = flags
    sg["confidence"] = conf
    sg["mix"] = {"A": mix["A"], "B": mix["B"] if b_score is not None else 0.0, "score_a": sa, "score_b": b_score, "b_current": b_cur}
    sg["b_confirmation"] = state
    blk["derived"]["b_confirmation"] = {"label": "Confirmación B (mensual · referencia)", "value": None, "state": state, "a_direction": a_dir, "b_direction": b_dir,
                                        "text": "%s: %s" % (b_text, {"CONFIRMA": "CONFIRMA la lectura A", "CONTRADICE": "CONTRADICE la lectura A",
                                                                     "SIN CONTRADICCIÓN": "SIN CONTRADICCIÓN con la lectura A (no es confirmación)"}.get(state, "SIN DATO NUEVO")),
                                        "flag": flag if state == "CONTRADICE" else None, "status": "fresh", "date": (b_entry or {}).get("date"),
                                        "regime_vote": b_score is not None, "weight": mix["B"] if b_score is not None else 0.0, **(extra or {})}


# ═══════════════ 2 · fiscal ═══════════════
def _weekly_sum(daily: Series, weeks: List[str]) -> Series:
    out = []
    for i, w in enumerate(weeks):
        lo = (date.fromisoformat(w) - timedelta(days=7)).isoformat()
        out.append((w, round(sum(v for d, v in daily if lo < d <= w), 1)))
    return out


def fiscal(cfg: dict, fi: dict, data: Dict[str, Series], hist_dir: str) -> None:
    b = cfg["blocks"]["fiscal"]
    E, D = fi["series"], fi["derived"]
    unit = cfg["units"]["balance_sheet"]
    for k, s in b["series"].items():
        if s.get("block") == "B" and k in E:
            E[k].update({"role": "reference_monthly", "badge": "mensual · referencia", "layer_block": "B"})
    ga = _ser(data, b["series"]["government_account"]["id"])
    ff = [(d, -v) for d, v in S.diff_series(ga)]
    c13 = S.rolling_sum(ff, 13)
    D["fiscal_flow_13w_cum"] = entry("fiscal_flow_13w_cum", c13, "Caja del Commonwealth en el RBA: −Δ acumulado 13 semanas", "weekly", unit, cfg, status="fresh" if c13 else "unavailable")
    p = os.path.join(hist_dir, "net_issuance_private_v2_daily.csv")
    ni: Series = []
    if os.path.exists(p):
        ni = [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", None)]
    if ff and ni:
        wk = [d for d, _ in ff if d >= ni[0][0]]
        nis = dict(_weekly_sum(ni, wk))
        # t592u (decisión de Sander, 7-dic-2026): flujo fiscal sin financiación = −Δcaja − emisión neta de la semana (antes era la suma).
        fa = [(d, round(v - nis[d], 1)) for d, v in ff if d in nis]
        niw = [(d, nis[d]) for d, _ in fa]
        note = b["derived"]["fiscal_flow_net_approx"]
        D["fiscal_flow_net_approx"] = entry("fiscal_flow_net_approx", fa, note["label"], "weekly", unit, cfg, source_id="−ΔARBALDOGIAGW − AOFM neta v2", status="fresh" if fa else "unavailable",
                                            equivalence_note=note["formula"] + " · " + note["anti_doble_conteo"])
        D["fiscal_flow_net_approx"]["role"] = "contexto (no vota)"
        D["fiscal_flow_net_approx"]["votes"] = False
        D["fiscal_flow_net_approx"]["label_es"] = note["label"]  # t592u: *_es pedido por Sander (label ya es el español)
        # desglose semanal para el boletín: −Δcaja = saldo fiscal puro + gestión de deuda (emisión neta v2 de la semana)
        ffd = dict(ff)
        D["fiscal_flow_net_approx"]["components_weekly"] = {
            "label": "Desglose semanal: −Δcaja = saldo fiscal puro + gestión de deuda",
            "label_en": "Weekly breakdown: −Δcash = pure fiscal balance + debt management",
            "dates": [d for d, _ in fa[-52:]],
            "minus_delta_cash": [round(ffd[d], 1) for d, _ in fa[-52:]],
            "pure_fiscal_balance": [v for _, v in fa[-52:]],
            "debt_management_net_issuance": [v for _, v in niw[-52:]],
        }
        for n in (4, 13):
            s = S.rolling_sum(fa, n)
            D["fiscal_flow_net_approx_%dw" % n] = entry("fiscal_flow_net_approx_%dw" % n, s, "Flujo fiscal sin financiación, suma %d semanas" % n, "weekly", unit, cfg, status="fresh" if s else "unavailable")
            D["fiscal_flow_net_approx_%dw" % n].update({"votes": False, "role": "contexto (no vota)"})
    D.pop("net_issuance_event", None)
    if isinstance(D.get("fiscal_flow_weekly"), dict):
        D["fiscal_flow_weekly"]["label"] = "Caja del Commonwealth en el RBA: −Δ semanal (flujo fiscal)"
    hcb = E.get("mfs_headline_cash_balance")
    b_dir, b_cur = None, False
    if b["b_reading"]["mfs"].get("active") and hcb and hcb.get("value") is not None:
        v = hcb["value"]
        b_dir = "INYECTA" if v < 0 else "DRENA" if v > 0 else "ESTABLE"
        b_cur = all(_cur(E.get(k)) for k in ("mfs_headline_cash_balance", "mfs_receipts", "mfs_payments"))
    sg = fi["signals"]
    sa = sg.get("score")
    z = b["a_direction_cut"]["z"]
    a_dir = None if sa is None else ("INYECTA" if sa >= z else "DRENA" if sa <= -z else "ESTABLE")
    _mix_layer(cfg, b, fi, a_dir, b_dir, b_cur, hcb, "FISCAL_DIVERGENTE", "saldo de caja headline del Commonwealth (Finance MFS, %s)" % month_es((hcb or {}).get("date")))


# ═══════════════ 3 · banking ═══════════════
def _vol_dir(raw: Dict[str, Series], keys: List[str], rule: dict) -> dict:
    per, cnt = {}, {"ACELERA": 0, "FRENA": 0, "ESTABLE": 0}
    m = rule["prev_months"]
    for k in keys:
        ser = raw.get(k, [])
        if k == "m3_level":
            ser = [(d, v) for d, v in S.pct_change_series(ser) if v is not None]
        if len(ser) < m + 1:
            continue
        last, prev = ser[-1][1], sum(v for _, v in ser[-m - 1:-1]) / m
        st = "ACELERA" if last > prev else "FRENA" if last < prev else "ESTABLE"
        per[k] = {"date": ser[-1][0], "value": round(last, 4), "prev3_mean": round(prev, 4), "reading": st}
        cnt[st] += 1
    if len(per) < rule["min_valid"]:
        d = None
    elif cnt["ACELERA"] >= rule["majority"]:
        d = "ACELERA"
    elif cnt["FRENA"] >= rule["majority"]:
        d = "FRENA"
    else:
        d = "ESTABLE"
    return {"direction": d, "valid": len(per), "counts": cnt, "per_series": per}


def banking(cfg: dict, bk: dict, rates: dict, data: Dict[str, Series], funding_rows: List[dict]) -> dict:
    b = cfg["blocks"]["banking"]
    E: Dict[str, dict] = {}
    raw: Dict[str, Series] = {}
    for k, s in b["series"].items():
        raw[k] = _ser(data, s["id"])
        E[k] = entry(k, raw[k], s["label"], "monthly", "%" if k != "m3_level" else (s.get("unit") or cfg["units"]["balance_sheet"]), cfg, s["id"], status=None, z_window=24,
                     freshness_calendar="rba_monthly_m1")
        E[k].update({"role": "reference_monthly", "badge": "mensual · referencia", "layer_block": "B"})
    # bloque A: precio (AONIA − objetivo media 5 d, AGS 2/3/5/10)
    rs, rd = rates.get("series") or {}, rates.get("derived") or {}
    araw: Dict[str, Series] = {"funding": [(r["date"], r["mean5_bps"] / 100.0) for r in funding_rows if r.get("mean5_bps") is not None]}
    a_ent = {"funding": rd.get("funding_stress_5d")}
    for k in ("bond_2y", "bond_3y", "bond_5y", "bond_10y"):
        araw[k] = _ser(data, cfg["blocks"]["rates"]["series"][k]["id"])
        a_ent[k] = rs.get(k)
    ok_a = [k for k, e in a_ent.items() if _cur(e)]
    from .blocks import price_direction
    pdir = price_direction(araw, ok_a)
    tl, score = TRANSMISSION_PRICE_RULE["map"].get(pdir["direction"], ("NONE", 0.0))
    sig = "NO SIGNAL" if tl == "NONE" else tl
    conf = "alta" if pdir["valid"] == len(a_ent) else "media" if pdir["valid"] >= b["block_a"]["rule"]["min_valid"] else "baja"
    vr = b["volume_rule"]
    keys = list(b["series"])
    vdir = _vol_dir(raw, keys, vr)
    b_cur = all(_cur(E[k]) for k in keys)
    state = confirm_state(pdir["direction"], vdir["direction"], not b_cur)
    mix = layer_mix(b)
    b_score = {"ACELERA": 1.0, "FRENA": -1.0, "ESTABLE": 0.0}.get(vdir["direction"]) if (b_cur and vdir["direction"]) else None
    sa = score
    if tl != "NONE" and b_score is not None:
        score = round(mix["A"] * sa + mix["B"] * b_score, 4)
    flags, cf = [], conf
    if state == "CONTRADICE":
        flags.append("TRANSMISION_DIVERGENTE")
        cf = _CONF_DOWN[conf]
    ref_d = max([E[k]["date"] for k in keys if E[k].get("date")] or [None])
    text = "crédito y dinero (referencia mensual de %s): %s" % (month_es(ref_d), confirm_text(state))
    a_date = max([e.get("date") for e in a_ent.values() if isinstance(e, dict) and e.get("date")] or [None])
    D = {"transmission_signal": {"label": "Transmisión por precio (bloque A)", "value": None, "signal": sig, "price_direction": pdir["direction"], "status": "fresh" if pdir["valid"] else "unavailable",
                                 "date": a_date, "rule": b["derived"]["transmission_signal"]["rule"], "valid_series": pdir["valid"], "per_series": pdir["per_series"], "score_a": sa,
                                 "omitted": b["block_a"]["omitted"]},
         "volume_confirmation": {"label": "Confirmación de volumen (bloque B, mensual · referencia)", "value": None, "state": state, "volume_direction": vdir["direction"],
                                 "price_direction": pdir["direction"], "ref_month": ref_d[:7] if ref_d else None, "text": text, "flag": "TRANSMISION_DIVERGENTE" if flags else None,
                                 "status": "fresh" if vdir["valid"] else "unavailable", "date": ref_d, "per_series": vdir["per_series"], "counts": vdir["counts"],
                                 "regime_vote": b_score is not None, "weight": mix["B"] if b_score is not None else 0.0, "score_b": b_score, "volume_series": keys}}
    sig_es = _N.TRANSMISSION_ES[sig]
    signals = {"traffic_light": tl, "score": score, "label": sig, "etiqueta": sig_es, "price_direction": pdir["direction"], "confidence": cf, "confidence_base": conf,
               "volume_confirmation": state, "flags": flags, "mix": {"A": mix["A"], "B": mix["B"] if b_score is not None else 0.0, "score_a": sa, "score_b": b_score, "b_current": b_cur},
               "detail": "precio %s (%d/%d válidos) · %s · confianza %s" % (pdir["direction"], pdir["valid"], len(a_ent), text, cf), "alerts": []}
    wd = [d for d, _ in S.tail(raw.get("credit_total_mom", []), 24)]
    out = dict(bk or {})
    out.update({"series": E, "derived": D, "signals": signals,
                "history": {"dates": wd, "rows": {k: [dict(raw[k]).get(d) for d in wd] for k in keys}, "role": "reference_monthly",
                            "signal_log": (((bk or {}).get("history") or {}).get("signal_log", []) + ([{"date": a_date, "label": sig, "score": score}] if a_date else []))[-24:]}})
    out.setdefault("currency", cfg["currency"])
    out["block"] = "banking"
    out["generated_at"] = now_iso()
    out["as_of"] = a_date
    sh = out.get("source_health") or {}
    sh.update({"series_loaded": sum(1 for e in E.values() if e.get("value") is not None), "series_expected": len(E)})
    out["source_health"] = sh
    return out


# ═══════════════ 4 · rates ═══════════════
def rates(cfg: dict, rt: dict, data: Dict[str, Series]) -> None:
    b = cfg["blocks"]["rates"]
    tgt = _ser(data, b["series"]["policy_rate"]["id"])
    for k, csp in (b.get("coherence_with_target") or {}).get("series", {}).items():
        e = (rt.get("series") or {}).get(k)
        if not isinstance(e, dict):
            continue
        ch = target_coherence(csp, _ser(data, csp["id"]), tgt)
        if ch:
            e["coherence"] = ch
            if not ch["ok"]:
                e["status"] = "incoherent"
    D = rt.get("derived") or {}
    for k in ("overnight_minus_target_bps", "overnight_minus_es_rate_bps"):
        if isinstance(D.get(k), dict):
            D[k].pop("level", None)


# ═══════════════ labels ═══════════════
_ES_WORDS = _N.NOTE_ES_WORDS  # t536u: alias de narrative.py


def es_text(t: str) -> str:
    import re
    t = t.replace("(above demand range)", "(por encima del rango de demanda)").replace("(inside demand range)", "(dentro del rango de demanda)").replace("(below demand range)", "(por debajo del rango de demanda)")
    for pat, rep in _ES_WORDS:
        t = re.sub(pat, rep, t)
    return _N.repair_repeats(t)  # t537u: el texto ya traducido no se traduce otra vez (idempotente)


def spanish(blocks: Dict[str, dict]) -> None:
    for bname, blk in blocks.items():
        sg = blk.get("signals") or {}
        if isinstance(sg.get("detail"), str):
            sg["detail"] = es_text(sg["detail"])
        for x in (blk.get("history") or {}).get("signal_log", []) or []:
            if isinstance(x.get("note"), str):
                x["note"] = es_text(x["note"])
        if bname != "rates":
            sg["etiqueta"] = sg.get("etiqueta") or LABEL_ES.get(sg.get("label"), sg.get("label"))
        for a in sg.get("alerts", []) or []:
            if "level" in a:
                a["nivel"] = a.get("nivel") or (NIVEL_ES.get(a["level"]) if a.get("metric") != "funding_stress_5d" else a.get("nivel"))
            if a.get("action_hint"):
                a["action_hint"] = _N._message_es(a["action_hint"], False)
        for c in ("series", "derived"):
            for e in (blk.get(c) or {}).values():
                if isinstance(e, dict) and e.get("level") in NIVEL_ES and "nivel" not in e:
                    e["nivel"] = NIVEL_ES[e["level"]]


def omo_share_gate(cfg: dict, blocks: Dict[str, dict]) -> None:
    """t541u: omo_share_of_es tops out at WATCH on its percentile; STRESS/CRISIS only with funding_stress_5d >= WATCH (FRICCIÓN) at the same time."""
    spec = cfg["blocks"]["central_bank"]["thresholds"]["omo_share_of_es"]
    pc = spec.get("price_confirmation")
    if not pc:
        return
    cb = blocks.get("central_bank") or {}
    e = (cb.get("derived") or {}).get("omo_share_of_es")
    if not isinstance(e, dict):
        return
    f = ((blocks.get("rates") or {}).get("derived") or {}).get("funding_stress_5d") or {}
    rank = {"NO DATA": -1, "SAFE": 0, "WATCH": 1, "STRESS": 2, "CRISIS": 3}
    flv = f.get("level", "NO DATA")
    confirmed = rank.get(flv, -1) >= rank[pc["min_level"]]
    e["price_confirmation"] = {"metric": pc["metric"], "level": flv, "confirmed": confirmed, "date": f.get("date")}
    sg = cb.setdefault("signals", {})
    cap = spec.get("max_level_without_price", "WATCH")
    if not confirmed and rank.get(e.get("level"), -1) > rank[cap]:
        e["percentile_level"] = e["level"]
        e["level"] = cap
        e["level_cap"] = "t541u: percentil %s sin tensión de precio (funding_stress_5d %s) → tope VIGILANCIA" % (e["percentile_level"], flv)
        for alert in sg.get("alerts") or []:
            if alert.get("metric") == "omo_share_of_es":
                alert["level"] = e["level"]
                alert.pop("nivel", None)
    flag = "REPO_DEPENDENCE_ELEVATED"
    flags = sg.setdefault("flags", [])
    if e.get("level") in ("WATCH", "STRESS", "CRISIS"):
        if flag not in flags:
            flags.append(flag)
    elif flag in flags:
        sg["flags"] = [x for x in flags if x != flag]


def finalize(cfg: dict, blocks: Dict[str, dict], data: Dict[str, Series], hist_dir: str, funding_rows: List[dict]) -> None:
    if blocks.get("rates"):
        rates(cfg, blocks["rates"], data)
    apply_calendars(cfg, blocks)
    if blocks.get("central_bank"):
        central_bank(cfg, blocks["central_bank"], data, hist_dir)
    if blocks.get("fiscal"):
        fiscal(cfg, blocks["fiscal"], data, hist_dir)
    drop_pending(blocks)
    apply_calendars(cfg, blocks)
    a31_publication(cfg, blocks, hist_dir)
    if "central_bank" in blocks and "rates" in blocks:
        omo_share_gate(cfg, blocks)
    if blocks.get("rates"):
        blocks["banking"] = banking(cfg, blocks.get("banking"), blocks["rates"], data, funding_rows)
    spanish(blocks)
