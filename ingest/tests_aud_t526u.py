"""t526u (orden de Sander 6-dic-2026) · AUD · pruebas del método del CAD aplicado al AUD.

1 · Etiquetas en español en narrativa, tarjetas (campos de texto de los JSON y HTML estático del panel) y alertas.
2 · 0 días de ESTRÉS / CRISIS en la era (421 días, AONIA − objetivo ∈ {0, −1} pb).
3 · Coherencia: etiqueta del bloque de tipos = nivel de financiación = alerta = escenario L4, el mismo día.
4 · Caso «día 11» (A1/F2: miércoles 25-nov): ejecución 3-dic → FRESCA, próxima publicación 4-dic, nada retenido; 5-dic → retenida.
5 · vote_gate: una entrada de voto retenida saca la capa del voto; vote_inputs completo (score_inputs ⊂ vote_inputs) y ninguna entrada
    de voto en las retenidas de quality.json.
6 · DMAMMB retirada (CSV en history/aud/_retiradas/, fuera de config y de los JSON).
7 · Cada umbral de config/aud.json lleva origin (o PENDIENTE DE DECISIÓN DE SANDER)."""
from __future__ import annotations

import copy
import csv
import json
import os
import re
from datetime import datetime, timezone

from . import blocks_aud as BA
from . import blocks_aud_t526u as T6
from . import engine as EN
from . import funding_aud as FA
from . import narrative as N
from . import publish_clean as PC
from . import quality as Q
from . import replay_funding_aud_t526u as RP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "aud.json"), encoding="utf-8"))
H = os.path.join(ROOT, "history", "aud")
D = os.path.join(ROOT, "data", "aud")
ENG = re.compile(r"\b(WATCH|STRESS|SAFE)\b")


def J(f):
    return json.load(open(os.path.join(D, f + ".json"), encoding="utf-8"))


def hist(i):
    p = os.path.join(H, i + ".csv")
    return [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", None)] if os.path.exists(p) else []


class _FakeDT(datetime):
    NOW = None

    @classmethod
    def now(cls, tz=None):
        return cls.NOW


def _central_bank_at(run_day: str, weekly_last: str) -> dict:
    """A1 (semanal) cortada en weekly_last; el resto, completo. Ejecución simulada el run_day."""
    weekly = {s["id"] for s in CFG["blocks"]["central_bank"]["series"].values() if s.get("table") == "a1"}
    data = {}
    for s in CFG["blocks"]["central_bank"]["series"].values():
        if s.get("id"):
            ser = hist(s["id"])
            data[s["id"]] = [x for x in ser if x[0] <= weekly_last] if s["id"] in weekly else ser
    real = Q.datetime
    _FakeDT.NOW = datetime.strptime(run_day + " 12:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    Q.datetime = _FakeDT
    try:
        cb = BA.build_central_bank(CFG, data, None)
        T6.central_bank(CFG, cb, data, H)
        T6.apply_calendars(CFG, {"central_bank": cb})
        return cb
    finally:
        Q.datetime = real


def _walk_text(o, path, out):
    """textos que lee una persona o un bot (excluye códigos técnicos: level, status, signal, regime, phase, classes)."""
    skip = {"level", "status", "calendar_status", "signal", "regime", "traffic_light", "state", "price_direction", "volume_direction", "direction",
            "flags", "flag", "metric", "key", "source_id", "calendar", "label_code", "when", "rule_id", "id", "reading", "secondary_level",
            "percentile_level", "curve_state", "band_signal", "confidence", "confidence_base", "volume_confirmation", "persistence", "stress_entry_gates"}
    if isinstance(o, dict):
        for k, v in o.items():
            if k in skip:
                continue
            _walk_text(v, path + "." + k, out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _walk_text(v, "%s[%d]" % (path, i), out)
    elif isinstance(o, str):
        out.append((path, o))


def main() -> int:
    fails = []
    # ── 1 · etiquetas ──
    ag = J("agent")
    texts = list((ag.get("daily_log") or {}).values()) + (ag.get("narrative") or "").split("\n")
    for t in texts:
        if isinstance(t, str) and ENG.search(t):
            fails.append("narrativa AUD con etiqueta en inglés: %s" % t[:140])
    pairs = []
    for b in ("central_bank", "fiscal", "banking", "rates", "regime"):
        _walk_text(J(b), b, pairs)
    for p, t in pairs:
        if p.endswith("_en"):  # t548u: el escaneo se limita a los textos españoles (*_es y campos base); los gemelos *_en del panel dicen WATCH/STRESS
            continue
        if p.endswith(("action_hint", "detail", "text", "etiqueta", "nivel", "label", "equivalence_note", "note", "rule")) or ".alerts[" in p:
            if ENG.search(t):
                fails.append("texto de tarjeta/alerta AUD con etiqueta en inglés en %s: %s" % (p, t[:100]))
    for b in ("central_bank", "fiscal", "banking", "rates"):
        for a in J(b)["signals"].get("alerts", []):
            if a.get("level") in ("SAFE", "WATCH", "STRESS") and not a.get("nivel"):
                fails.append("alerta %s.%s sin «nivel» en español" % (b, a.get("metric")))
            if a.get("nivel") and ENG.search(a["nivel"]):
                fails.append("alerta %s.%s con nivel en inglés" % (b, a.get("metric")))
    html = open(os.path.join(ROOT, "aud", "index.html"), encoding="utf-8").read()
    static = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    static = re.sub(r"<[^>]+>", " ", static)
    # t548u (invertido, orden de Sander): el panel está en inglés; el HTML no lleva palabras de nivel en español ni SAFE
    ES_LV = re.compile(r"\b(SAFE|FRICCI[ÓO]N|VIGILANCIA|ESTR[ÉE]S|REPOSICI[ÓO]N|NORMALIZACI[ÓO]N|ESTABLE|INYECCI[ÓO]N|DRENAJE)\b")
    if ES_LV.search(static):
        fails.append("HTML estático del panel AUD con palabra de nivel en español: %s" % ES_LV.search(static).group(0))
    # t536u (orden de Sander: «sin diccionarios propios»): el panel ya no lleva NV/nv()/txES; pinta los campos *_es del motor.
    # t548u (invertido): el panel pinta los niveles desde los campos *_en del motor (sin diccionario propio y sin leer *_es)
    if "const NV=" in html or "const nv=" in html or "const txES=" in html or "function regimeTxt" not in html or "level_en" not in html or "level_es" in html:
        fails.append("el panel AUD debe pintar los niveles desde los campos *_en (sin diccionario propio NV/nv/txES ni *_es)")
    for lv in ("SAFE", "WATCH", "STRESS", "CRISIS"):
        blk = {"rates": {"derived": {"funding_stress_5d": {"value": 6.0, "level": lv, "nivel": FA.LABEL_ES[lv], "friction_confirmed": lv != "SAFE"}}}}
        out6 = N.f6_price("aud", blk, N.Ledger(), N.SPEC["aud"])
        if ENG.search(out6) or "(%s)" % FA.LABEL_ES[lv] not in out6:
            fails.append("F6 AUD con nivel %s no usa la etiqueta española: %s" % (lv, out6))
    # ── 2 · ESTRÉS ──
    out, rows, full = RP.build()
    # t566u · ventana fija del calibrado archivado; las sesiones nuevas se agregan al final.
    start, end = "2025-04-09", "2026-12-03"
    with open(os.path.join(ROOT, "validation", "aud_funding_t526u.csv"), newline="") as f:
        calibrated = [r["fecha"] for r in csv.DictReader(f) if start <= r["fecha"] <= end]
    dates = [r["date"] for r in rows]
    st = [r for r in rows if start <= r["date"] <= end and r["level"] in ("STRESS", "CRISIS")]
    if len(calibrated) != 421 or len(rows) < 421 or dates[:421] != calibrated or dates != sorted(set(dates)):
        fails.append("era AUD: las primeras 421 fechas deben coincidir con el calibrado y el resto ir al final en orden creciente")
    if st:
        fails.append("era AUD calibrada: %d días ESTRÉS/CRISIS (se esperaban 0)" % len(st))
    if any(r.get("era_thin") and r["level"] in ("STRESS", "CRISIS") for r in rows):
        fails.append("ESTRÉS/CRISIS con era_thin")
    fs = CFG["blocks"]["rates"]["funding_stress"]
    if fs["era_start"] != "2025-04-09" or "sp-ag-2025-04-02" not in fs["era_origin"] or fs["stress_floor"]["mean5_at_least_bps"] != 10 or "origin" not in fs["stress_floor"]:
        fails.append("config funding_stress: era 2025-04-09 con enlace, suelo 10 pb con origin")
    if fs["intervention"]["main_omo_upsized"]["active"] or not fs["intervention"]["additional_omo_round"]["active"]:
        fails.append("intervención: rondas adicionales activas y ampliación de OMO principal inactiva")
    # ── 3 · coherencia ──
    rt = J("rates")
    f5 = rt["derived"].get("funding_stress_5d") or {}
    lvl = f5.get("level")
    if rt["signals"]["label"] != FA.LABEL_ES.get(lvl):
        fails.append("etiqueta del bloque de tipos %s ≠ nivel de financiación %s" % (rt["signals"]["label"], lvl))
    al = [a for a in rt["signals"]["alerts"] if a["metric"] == "funding_stress_5d"]
    if not al or al[0]["level"] != lvl or al[0].get("nivel") != FA.LABEL_ES.get(lvl):
        fails.append("alerta funding_stress_5d con nivel distinto del bloque")
    blocks = {"rates": rt}
    for r in CFG["alerts"]["rules"]:
        if r.get("category") == "funding" and "bbsw" not in r["metric"]:
            if r["metric"] != "rates.funding_stress_5d":
                fails.append("alerta %s no usa la medida de financiación" % r["id"])
                continue
            tgt = r["when"].split()[2]
            exp = EN.LEVEL_RANK[lvl] >= EN.LEVEL_RANK[tgt] if ">=" in r["when"] else lvl == tgt
            if EN._rule_hit(r, blocks, {}) != exp:
                fails.append("alerta %s incoherente con el nivel %s" % (r["id"], lvl))
    for sid in ("L1", "L4"):
        s = next(x for x in CFG["scenarios"]["items"] if x["id"] == sid)
        if not s["required"][0].startswith("rates.funding_stress_5d level"):
            fails.append("%s no usa la medida de financiación" % sid)
    l4 = next(x for x in CFG["scenarios"]["items"] if x["id"] == "L4")
    if EN._resolve_condition(l4["required"][0], blocks) != (EN.LEVEL_RANK[lvl] >= EN.LEVEL_RANK["STRESS"]):
        fails.append("L4 no coincide con el nivel del bloque de tipos")
    if CFG["regime"].get("stress_spread_metric") != "rates.funding_stress_5d":
        fails.append("la puerta de precio no lee rates.funding_stress_5d")
    for k in ("overnight_minus_target_bps", "overnight_minus_es_rate_bps"):
        if "level" in (rt["derived"].get(k) or {}):
            fails.append("%s conserva un nivel propio (debe ser contexto)" % k)
    # ── 4 · día 11 ──
    weekly = ["net_liquidity", "net_liquidity_wow_pct", "reserves_wow_pct", "currency_drain", "money_base_approx", "aud_investments_13w_change"]
    cb = _central_bank_at("2026-12-03", "2026-11-25")
    for k in weekly:
        e = cb["derived"].get(k) or {}
        if e.get("status") != "fresh" or e.get("next_publication") != "2026-12-04":
            fails.append("3-dic: %s debería ser FRESCA con próxima 2026-12-04 (es %s, %s)" % (k, e.get("status"), e.get("next_publication")))
    if [w for w in PC.clean_block("central_bank", cb) if w["key"] in weekly or w["key"] in ("total_assets", "reserves", "government_account")]:
        fails.append("3-dic: una ejecución entre la caducidad por antigüedad y la publicación real no debe retener nada semanal")
    cb5 = _central_bank_at("2026-12-05", "2026-11-25")
    w5 = {w["key"]: w for w in PC.clean_block("central_bank", cb5)}
    for k in weekly:
        if k not in w5 or w5[k].get("next_publication") != "2026-12-04":
            fails.append("5-dic: %s debería estar retenida con debía publicarse 2026-12-04" % k)
    # ── 5 · vote_gate / vote_inputs ──
    pr = CFG["publish_rule"]
    vi, si = pr["vote_inputs"], pr["score_inputs"]
    for b, comps in si.items():
        if isinstance(comps, dict):
            for comp, keys in comps.items():
                if isinstance(keys, list):
                    miss = [k for k in keys if k not in vi.get(b, [])]
                    if miss:
                        fails.append("score %s.%s usa %s fuera de vote_inputs" % (b, comp, miss))
    q = J("quality")
    ret = {(r.get("bloque"), r.get("clave")) for r in q.get("retenidas", [])}
    for b, keys in vi.items():
        if isinstance(keys, list):
            for k in keys:
                if (b, k) in ret:
                    fails.append("entrada de voto %s.%s está en retenidas y vota" % (b, k))
    for b in ("central_bank", "fiscal", "rates"):
        comp = (J(b)["signals"].get("components") or {})
        for n in list(comp.get("flow", {})) + list(comp.get("level", {})) + list(comp.get("event", {}) or {}):
            if n not in si.get(b, {}):
                fails.append("componente %s.%s sin mapa en score_inputs" % (b, n))
    live = {b: copy.deepcopy(J(b)) for b in ("central_bank", "fiscal", "banking", "rates")}
    live["rates"]["series"]["policy_rate"]["status"] = "stale"
    g = PC.vote_gate(CFG, live)
    if not any(x["block"] == "rates" and any(i["key"] == "policy_rate" for i in x["inputs"]) for x in g) or live["rates"]["signals"]["label"] != "SIN DATO NUEVO" or live["rates"]["signals"]["score"] is not None:
        fails.append("vote_gate: una entrada de voto retenida debe sacar la capa del voto (SIN DATO NUEVO, sin score)")
    live2 = {b: copy.deepcopy(J(b)) for b in ("central_bank", "fiscal", "banking", "rates")}
    if PC.vote_gate(CFG, live2):
        fails.append("vote_gate: con los datos publicados no debe retener ninguna capa")
    rr = [r for r in q.get("retenidas", []) if r.get("entrada_de_voto")]
    if rr:
        fails.append("quality.json: entradas de voto retenidas: %s" % [r["clave"] for r in rr])
    # ── 6 · DMAMMB ──
    if os.path.exists(os.path.join(H, "DMAMMB.csv")) or not os.path.exists(os.path.join(H, "_retiradas", "DMAMMB.csv")):
        fails.append("DMAMMB debe estar en history/aud/_retiradas/ y no en history/aud/")
    if "DMAMMB" in json.dumps(CFG["blocks"]["banking"]["series"]) or "money_base" in CFG["blocks"]["banking"]["series"]:
        fails.append("DMAMMB sigue en las series de banca")
    for b in ("central_bank", "fiscal", "banking", "rates"):
        if "DMAMMB" in json.dumps(J(b)) or "money_base\"" in json.dumps(J(b)):
            fails.append("DMAMMB aparece en data/aud/%s.json" % b)
    mb = J("central_bank")["derived"].get("money_base_approx") or {}
    if not mb.get("aproximada") or set((mb.get("components") or {})) != {"ARBALNOIW", "ARBALESBW"}:
        fails.append("base monetaria aproximada con sus dos componentes y la nota «aproximada»")
    # ── 7 · origin en cada umbral ──
    def has_origin(t):
        return isinstance(t, dict) and (bool(t.get("origin")) or any(isinstance(v, dict) and v.get("origin") for v in t.values()))
    for b, bc in CFG["blocks"].items():
        for k, t in (bc.get("thresholds") or {}).items():
            if not has_origin(t):
                fails.append("umbral %s.%s sin origin (o PENDIENTE)" % (b, k))
    if not CFG["blocks"]["banking"].get("volume_rule", {}).get("origin") or not CFG["blocks"]["fiscal"].get("big_week", {}).get("origin"):
        fails.append("volume_rule y big_week con origin")
    for x in fails:
        print("FAIL", x)
    print("tests_aud_t526u: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
