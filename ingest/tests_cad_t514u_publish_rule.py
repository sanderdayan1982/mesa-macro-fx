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
    for s_ in ("hash/integrity", "'\"issues\"'", "· issues: ", "deposit rate = OPERATING.BAND.LO", "weekly V36628 reading"):  # t548u: rótulos ingleses exactos del panel (antes hash/integridad, "incidencias", · incidencias:, lectura semanal V36628)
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
    # ── t515u (orden de Sander 5-dic-2026) ──
    # 1. fiscal alerts replaced on the voting weekly reading (−Δ V36628)
    rules = {r["id"]: r for r in cfg["alerts"]["rules"]}
    if rules.get("fiscal_extraordinary", {}).get("metric") != "fiscal.fiscal_flow_weekly_valet" or rules["fiscal_extraordinary"].get("when") != "abs_z >= 2":
        fails.append("t515u: fiscal_extraordinary no está sobre la lectura semanal con |z| ≥ 2")
    if rules.get("fiscal_drain", {}).get("metric") != "fiscal.fiscal_flow_weekly_valet" or rules["fiscal_drain"].get("when") != "streak DRENA >= 2":
        fails.append("t515u: fiscal_drain no está sobre la lectura semanal (DRENA dos semanas seguidas)")
    from ingest import engine as EN
    def _hit(rid, entry):
        return EN._rule_hit(rules[rid], {"fiscal": {"derived": ({"fiscal_flow_weekly_valet": entry} if entry is not None else {})}}, {})
    if not (_hit("fiscal_extraordinary", {"zscore_abs": 2.1}) is True and _hit("fiscal_extraordinary", {"zscore_abs": 1.0}) is False
            and _hit("fiscal_extraordinary", None) is None and _hit("fiscal_extraordinary", {"zscore_abs": None}) is None):
        fails.append("t515u: evaluación de fiscal_extraordinary (|z| ≥ 2) incorrecta")
    if not (_hit("fiscal_drain", {"drena_streak": 2}) is True and _hit("fiscal_drain", {"drena_streak": 1}) is False and _hit("fiscal_drain", None) is None):
        fails.append("t515u: evaluación de fiscal_drain (DRENA dos semanas) incorrecta")
    wv = fi["derived"].get("fiscal_flow_weekly_valet") or {}
    if "drena_streak" not in wv or "zscore_abs" not in wv or "direction_recent" not in wv:
        fails.append("t515u: la lectura semanal no publica drena_streak / zscore_abs / direction_recent")
    # 2. quality.json «retenidas» (for the specialist bots → ARGOS / CIRO): fields, persistence of «fuera del voto desde», empties itself
    if not isinstance(q.get("retenidas"), list):
        fails.append("t515u: quality.json sin la lista retenidas")
    REQ = ("serie", "codigo", "capa", "ultimo_dato", "debia_publicarse", "causa", "fuera_del_voto_desde")
    for r in q.get("retenidas") or []:
        if any(k not in r for k in REQ):
            fails.append("t515u: fila de retenidas sin todos los campos: %s" % r)
    late = {"block": "fiscal", "key": "government_account_cb", "label": "GoC deposits at BoC (weekly, Valet)", "source_id": "V36628", "status": "stale",
            "date": "2026-11-25", "next_publication": "2026-12-04", "cause": "la fuente no ha publicado según su calendario real"}
    gate_late = [{"block": "fiscal", "inputs": [{"key": "government_account_cb", "label": late["label"], "date": late["date"], "cause": late["cause"]}]}]
    r1 = PC.retenidas([late], gate_late, [], "2026-12-05")
    if len(r1) != 1 or any(r1[0].get(k) in (None, "") for k in REQ) or r1[0]["codigo"] != "V36628" or r1[0]["capa"] != "2 · Tesoro / fiscal" \
            or r1[0]["ultimo_dato"] != "2026-11-25" or r1[0]["debia_publicarse"] != "2026-12-04" or r1[0]["fuera_del_voto_desde"] != "2026-12-05" or not r1[0]["entrada_de_voto"]:
        fails.append("t515u: serie retrasada simulada no aparece en retenidas con todos los campos: %s" % r1)
    r2 = PC.retenidas([late], gate_late, r1, "2026-12-06")
    if not r2 or r2[0]["fuera_del_voto_desde"] != "2026-12-05":
        fails.append("t515u: «fuera del voto desde» no se conserva mientras la serie sigue retenida")
    if PC.retenidas([], [], r2, "2026-12-07") != []:
        fails.append("t515u: retenidas no se vacía sola cuando la fuente publica")
    # 3. narrative never says «no publicado por la fuente»; CAD F3 carries the 4- and 13-week sums of −Δ V36628
    import re as _re
    NOPUB = _re.compile(r"no publicad[oa]s? por la fuente")
    nsrc = open(os.path.join(ROOT, "ingest", "narrative.py"), encoding="utf-8").read()
    if NOPUB.search(nsrc):
        fails.append("t515u/t516u: ingest/narrative.py todavía escribe «no publicado/a(s) por la fuente»")
    # t516u (orden de Sander 6-dic-2026): the rule covers ALL currencies — generate each narrative in memory (no write, jefe stubbed)
    from ingest import narrative as NR
    for c in sorted(NR.SPEC):
        try:
            o_ = NR.run(c, jefe={"status": "unavailable", "reason": "test t516u"}, write=False)
        except Exception as ex:
            fails.append("t516u: narrativa %s no generable en el test: %s" % (c.upper(), ex))
            continue
        txt = " ".join([str(o_.get("narrative") or ""), str(o_.get("narrative_withheld") or "")] + [str(v) for v in (o_.get("daily_log") or {}).values()])
        if NOPUB.search(txt):
            fails.append("t516u: la narrativa de %s dice «no publicado por la fuente»" % c.upper())
    dl = ag.get("daily_log") or {}
    if any("no publicado por la fuente" in str(v) for v in dl.values()):
        fails.append("t515u: daily_log del CAD dice «no publicado por la fuente»")
    f3 = dl.get("F3", "")
    if "mes (4 semanas)" not in f3 or "trimestre (13 semanas)" not in f3:
        fails.append("t515u: F3 sin «mes (4 semanas)» / «trimestre (13 semanas)»")
    for k in ("fiscal_flow_weekly_4w", "fiscal_flow_weekly_13w"):
        if (fi["derived"].get(k) or {}).get("estado") != "FRESCA":
            fails.append("t515u: %s no publicada como FRESCA" % k)
    # 4. F1 opens with the daily total (freshest print) and keeps the weekly as control
    f1 = dl.get("F1", "")
    cbj = load("central_bank")
    stt = (cbj.get("series_v04") or {}).get("settlement_total") or {}
    if not f1.startswith("F1. Los saldos de liquidación totales en el BoC (Lynx + RTR, diario)") or (stt.get("date") and "(%s)" % stt["date"] not in f1) \
            or "cinco sesiones" not in f1 or "veinte sesiones" not in f1 or "semanal al" not in f1 or "(control)" not in f1:
        fails.append("t515u: F1 no abre con el diario TOTAL_SETTLEMENT_BALANCES (valor, fecha, 5 y 20 sesiones) con el semanal de control")
    # ── t517u (orden de Sander 6-dic-2026): header «Reserves» card = freshest print (daily total), weekly V36636 as control ──
    i0 = html.find('<div class="card-title">Reserves</div>')
    card_src = html[i0:html.find("</div></div>", html.find("level based on weekly data", i0 if i0 >= 0 else 0)) + 12] if i0 >= 0 else ""  # t548u: antes «nivel según el semanal»
    if i0 < 0 or "rd.value" not in card_src or "daily total settlement balances (Lynx + RTR)" not in card_src or "over 5 sessions" not in card_src:  # t548u: antes «totales diarios (Lynx + RTR)», «en 5 sesiones»
        fails.append("t517u: la tarjeta Reserves no toma el diario (settlement_total) con fecha y variación de 5 sesiones")
    if "weekly cross-check as of ${res.date}" not in card_src or "level based on weekly data" not in card_src:  # t548u: antes «semanal al … (control)», «nivel según el semanal»
        fails.append("t517u: la tarjeta Reserves sin la línea de control semanal ni «nivel según el semanal»")
    if "const rd=e('central_bank','settlement_total')" not in html:
        fails.append("t517u: la tarjeta Reserves no lee central_bank.settlement_total")
    if "fB(res&&res.value)}</div>" in card_src.split("daily total settlement balances")[0] and "rd&&rd.value!=null?fB(rd.value)" not in card_src:
        fails.append("t517u: el valor principal de la tarjeta Reserves sigue siendo el semanal")
    cbj2 = load("central_bank")
    std, wk_ = (cbj2.get("series_v04") or {}).get("settlement_total") or {}, (cbj2.get("series") or {}).get("reserves") or {}
    if not (std.get("date") and wk_.get("date") and std["date"] >= wk_["date"] and len(std.get("sparkline") or []) > 5):
        fails.append("t517u: los datos de la tarjeta no permiten diario (≥ semanal, con 5 sesiones) + control semanal")
    if (wk_.get("thresholds") or {}).get("levels") is None or wk_.get("level") is None:
        fails.append("t517u: el nivel de Reserves debe seguir saliendo del semanal (umbrales solo ahí)")
    for x in fails:
        print("FAIL", x)
    print("fails=%d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
