"""t514u (orden de Sander 5-dic-2026): regla de publicación FRESCA / REFERENCIA en el CAD.

Falla si en lo que leen los bots (data/cad/agent.json, central_bank, fiscal, banking, rates, regime) aparece algún estado distinto
de FRESCA (status «fresh») o REFERENCIA (status «reference»). quality.json es el registro y queda fuera de la comprobación.
Comprueba además las 18 marcas del t514u (claves retiradas, sombra v0.4 fuera, etiquetas) y el panel (sin tarjetas de lo retirado)."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT_FILES = ["agent", "central_bank", "fiscal", "banking", "rates", "regime"]
ALLOWED = {"fresh", "reference", "FRESCA", "REFERENCIA"}
STATE_KEYS = ("status", "calendar_status", "freshness", "estado")
FORBIDDEN_WORDS = ("stale", "proxy", "degraded", "unavailable", "source_current")
REMOVED = {"fiscal": ["fiscal_flow_proxy_daily", "fiscal_flow_zscore", "fiscal_flow_7d_cum", "fiscal_flow_30d_mean", "fiscal_flow_30d_sd",
                      "reserve_impact_daily", "fiscal_regime", "fiscal_regime_score", "fiscal_stress", "repurchased_private"],
           "banking": ["bank_assets"]}


def load(name):
    return json.load(open(os.path.join(ROOT, "data", "cad", name + ".json"), encoding="utf-8"))


def walk(o, path, fails, skip=("jefe",)):
    if isinstance(o, dict):
        for k in STATE_KEYS:
            if k in o and isinstance(o[k], str) and o[k] not in ALLOWED:
                fails.append("%s.%s = %s" % (path, k, o[k]))
        for k, v in o.items():
            if k in skip or k in ("history", "history_daily", "numbers"):
                continue
            walk(v, path + "." + k, fails, skip)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, "%s[%d]" % (path, i), fails, skip)


def main() -> int:
    fails = []
    for f in BOT_FILES:
        d = load(f)
        walk(d, f, fails)
        # a series entry must carry its published state
        for c in ("series", "derived", "series_v04"):
            for k, e in (d.get(c) or {}).items():
                if isinstance(e, dict) and "status" in e and e.get("estado") not in ("FRESCA", "REFERENCIA"):
                    fails.append("%s.%s.%s sin estado FRESCA/REFERENCIA" % (f, c, k))
                if isinstance(e, dict):
                    for w in ("proxy",):
                        if w in str(e.get("label") or "").lower():
                            fails.append("%s.%s.%s label contiene «%s»" % (f, c, k, w))
        if f in REMOVED:
            for k in REMOVED[f]:
                if any(k in (d.get(c) or {}) for c in ("series", "derived", "series_v04")):
                    fails.append("%s.%s retirada (t514u) y sigue publicada" % (f, k))
        if "components_v04" in json.dumps(d.get("signals") or {}):
            fails.append("%s.signals.components_v04 (sombra v0.4) sigue en un JSON de los bots" % f)
        sh = (d.get("source_health") or {}).get("status")
        if sh is not None and sh not in ALLOWED:
            fails.append("%s.source_health.status = %s" % (f, sh))
    ag = load("agent")
    for b, m in (ag.get("blocks_meta") or {}).items():
        if m.get("status") not in ALLOWED:
            fails.append("agent.blocks_meta.%s.status = %s" % (b, m.get("status")))
    if "sin_dato_nuevo" not in ag:
        fails.append("agent.json sin la lista sin_dato_nuevo")
    hdr = (ag.get("header") or "").lower()
    for w in FORBIDDEN_WORDS:
        if w in hdr:
            fails.append("agent.header contiene «%s»" % w)
    for fk, line in (ag.get("daily_log") or {}).items():
        lo = str(line).lower()
        for w in ("(proxy)", "stale", "degradad", "degraded"):
            if w in lo:
                fails.append("agent.daily_log.%s contiene «%s»" % (fk, w))
    tm = ((ag.get("liquidity_bulletin") or {}).get("treasury_message") or "")
    if "acumulado de 7 días" in tm or "C$— mm" in tm:
        fails.append("liquidity_bulletin.treasury_message usa el acumulado 7 d retirado o un hueco «C$— mm»")
    fi = load("fiscal")
    if fi["derived"]["fiscal_flow_weekly_valet"]["label"] != "Lectura fiscal semanal (−Δ caja del Gobierno en el BoC)":
        fails.append("fiscal_flow_weekly_valet sin la etiqueta del t514u")
    tc = fi["series"].get("treasury_cash_total")
    if tc and "calculada: AP + BoC" not in tc["label"]:
        fails.append("treasury_cash_total sin «calculada: AP + BoC»")
    rt = load("rates")
    if rt["series"].get("deposit_rate", {}).get("source_id") not in (None, "OPERATING.BAND.LO"):
        fails.append("rates.deposit_rate no sale de OPERATING.BAND.LO")
    cfg = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))
    if "GOCCADDEPTOT" in [sc.get("id") for sc in cfg["blocks"]["fiscal"]["series"].values()]:
        fails.append("GOCCADDEPTOT se sigue descargando")
    if "publish_rule" not in cfg:
        fails.append("config sin publish_rule")
    q = load("quality")
    if "withheld" not in q:
        fails.append("quality.json sin withheld (registro de lo retenido)")
    # panel: no card for retired keys, no header from the RG CSV, two-state badges
    html = open(os.path.join(ROOT, "cad", "index.html"), encoding="utf-8").read()
    for k in sum(REMOVED.values(), []):
        if "'%s'" % k in html:
            fails.append("cad/index.html sigue pidiendo %s" % k)
    for s in ("shadowCard('", "Fiscal flow 7d", "degradado:", "target − 5 bp (since", "weekly Valet cross-check", "badge('unavailable')}</div><div class=\"kpi sm\">—"):
        if s in html:
            fails.append("cad/index.html contiene «%s»" % s)
    for s_ in ("hash/integridad", "'\"incidencias\"'", "· incidencias: ", "deposit rate = OPERATING.BAND.LO", "lectura semanal V36628"):
        if s_ not in html:
            fails.append("cad/index.html sin el rótulo de SYSTEM/AGENT «%s»" % s_)
    # unit check of the cleaner itself
    sys.path.insert(0, ROOT)
    from ingest import publish_clean as PC
    blk = {"series": {"a": {"status": "fresh", "calendar_status": "source_current", "label": "A"}, "b": {"status": "stale", "label": "B", "date": "2026-11-18"},
                      "c": {"status": "source_current", "role": "reference_monthly", "label": "C"}, "d": {"status": "degraded", "label": "D"}},
           "derived": {"e": {"status": "proxy", "label": "E"}, "f": {"status": "unavailable", "state": "SIN DATO NUEVO", "label": "F"}},
           "history": {"rows": {"b": [1], "a": [2]}}, "signals": {"alerts": [{"metric": "b", "status": "stale"}], "components_v04": {"x": 1}}, "source_health": {"status": "stale"}}
    w = PC.clean_block("fiscal", blk)
    if sorted(x["key"] for x in w) != ["b", "d", "e"]:
        fails.append("clean_block retiene %s" % sorted(x["key"] for x in w))
    if blk["series"]["a"]["estado"] != "FRESCA" or blk["series"]["c"]["estado"] != "REFERENCIA" or blk["derived"]["f"]["status"] != "reference":
        fails.append("clean_block: estados mal asignados")
    if "b" in blk["history"]["rows"] or blk["signals"]["alerts"] or blk["source_health"]["status"] != "fresh" or blk["sin_dato_nuevo"] != ["B", "D", "E"]:
        fails.append("clean_block: historial / alertas / source_health / sin_dato_nuevo")
    gb = {"fiscal": {"series": {"government_account_cb": {"status": "stale", "label": "V36628"}}, "signals": {"traffic_light": "GREEN", "score": 1.0, "label": "INJECTION"}}}
    g = PC.vote_gate({"publish_rule": {"vote_inputs": {"fiscal": ["government_account_cb"]}}}, gb)
    if not g or gb["fiscal"]["signals"]["traffic_light"] != "NONE" or gb["fiscal"]["signals"]["score"] is not None or gb["fiscal"]["signals"]["label"] != "SIN DATO NUEVO":
        fails.append("vote_gate: una entrada de voto stale no saca la capa del voto")
    for x in fails:
        print("FAIL", x)
    print("fails=%d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
