"""t521u (orden de Sander 6-dic-2026) · CAD · revisión del PR #21.

1 · Ninguna narrativa del CAD usa la etiqueta antigua en inglés (WATCH / STRESS / CRISIS) para la medida de funding.
2 · ESTRÉS exige además media5 ≥ +5 pb (geometría de la banda) y dato del día > p80 de la era; histéresis de salida sin cambios.
3 · Las derivadas heredan el calendario real de sus orígenes: 06-dic con último dato 25-nov → FRESCAS; 12-dic sin dato nuevo →
    retenidas con debía publicarse 2026-12-11. Coherencia voto / panel: toda entrada de un componente del score está en vote_inputs
    y ninguna entrada de voto está en retenidas."""
from __future__ import annotations

import csv
import json
import os
import re
from datetime import datetime, timezone

from . import blocks as B
from . import funding_cad as F
from . import narrative as N
from . import publish_clean as PC
from . import quality as Q

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))
H = os.path.join(ROOT, "history", "cad")
OLD = re.compile(r"\b(WATCH|STRESS|CRISIS)\b")
TEN = ["net_liquidity", "net_liquidity_wow_pct", "reserves_wow_pct", "active_drains", "currency_drain", "reserves_ex_currency_effect",
       "sovereign_bonds_wow_pct", "liquidity_repos_wow_pct", "notes_in_circulation_wow_pct", "bills_wow_pct"]


def hist(i, end=None):
    p = os.path.join(H, i + ".csv")
    if not os.path.exists(p):
        return []
    return [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", None) and (end is None or r[0] <= end)]


class _FakeDT(datetime):
    NOW = None

    @classmethod
    def now(cls, tz=None):
        return cls.NOW


def _cb_at(run_day: str, last: str) -> dict:
    data = {sc["id"]: hist(sc["id"], last) for sc in CFG["blocks"]["central_bank"]["series"].values()}
    real = Q.datetime
    _FakeDT.NOW = datetime.strptime(run_day + " 12:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    Q.datetime = _FakeDT
    try:
        return B.build_central_bank(CFG, data, None)
    finally:
        Q.datetime = real


def main() -> int:
    fails = []
    # ── 1 · narrativas ──
    ag = json.load(open(os.path.join(ROOT, "data", "cad", "agent.json"), encoding="utf-8"))
    texts = list((ag.get("daily_log") or {}).values()) + (ag.get("narrative") or "").split("\n")
    for t in texts:
        if isinstance(t, str) and ("media de 5 días" in t or "F6." in t) and [x for x in OLD.findall(t) if x != "CRISIS" or "(CRISIS)" not in t]:
            fails.append("narrativa CAD con etiqueta antigua: %s" % t[:140])
    spec = N.SPEC["cad"]
    for lvl in ("SAFE", "WATCH", "STRESS", "CRISIS"):
        blk = {"rates": {"derived": {"funding_stress_5d": {"value": 6.0, "level": lvl, "nivel": F.ES[lvl], "friction_confirmed": lvl != "SAFE"}}}}
        out = N.f6_price("cad", blk, N.Ledger(), spec)
        bad = [x for x in OLD.findall(out) if x != F.ES[lvl]]  # «CRISIS» se escribe igual en español: solo vale como su nivel CRISIS
        if bad or "(%s)" % F.ES[lvl] not in out:
            fails.append("F6 con nivel %s no usa la etiqueta española: %s" % (lvl, out))
    # t526u · orden expresa de Sander 6-dic-2026: el test de etiquetas cubre también los textos de las tarjetas.
    html = open(os.path.join(ROOT, "cad", "index.html"), encoding="utf-8").read()
    rt = json.load(open(os.path.join(ROOT, "data", "cad", "rates.json"), encoding="utf-8"))
    rg = json.load(open(os.path.join(ROOT, "data", "cad", "regime.json"), encoding="utf-8"))
    f5 = (rt.get("derived") or {}).get("funding_stress_5d") or {}
    # reconstruct the visible «Puerta de precio» line the same way the panel does
    sp_txt = ""
    if f5:
        sp_txt = " · %s%s" % (f5.get("nivel") or F.ES.get(f5.get("level"), f5.get("level") or ""), " · fricción confirmada" if f5.get("friction_confirmed") else "")
    door = "%s%s" % ((rg.get("regimes") or {}).get("general", {}).get("price_gate") or "confirma, no ordena", sp_txt)
    if "sp.level" in html.split("Puerta de precio", 1)[-1].split("</div></div>", 1)[0] and "sp.nivel" not in html.split("Puerta de precio", 1)[-1].split("</div></div>", 1)[0]:
        fails.append("tarjeta «Puerta de precio»: el panel sigue interpolando sp.level (inglés)")
    bad = [x for x in OLD.findall(door) if x != (f5.get("nivel") or "")]
    if bad or (f5.get("nivel") and f5["nivel"] not in door):
        fails.append("tarjeta «Puerta de precio» con etiqueta antigua o sin el nivel en español: %s" % door)
    # t528u · orden expresa de Sander 6-dic-2026: etiquetas en español desde los JSON (opción B).
    VIS = re.compile(r"\b(SAFE|WATCH|STRESS)\b")
    def _strip(s):
        return re.sub(r"<[^>]+>", " ", s or "")
    # el panel no pinta códigos ni usa un diccionario propio (salvo clases CSS)
    for raw in ("lvlBadge(spr.level)", "lvlBadge(x.level)", "lvlBadge(a.level)", "lvlBadge(res.level)",
                "{SAFE:'NORMAL',WATCH:'FRICCIÓN'", "textContent=(R.regime||'NO DATA').replace",
                "spread ${R.inputs&&R.inputs.spread_level}", "spread ${R.inputs.spread_level}"):
        if raw in html:
            fails.append("panel interpola el código en vez del campo *_es: %s" % raw)
    meth = re.search(r"textCard\('Methodology',`(.+?)`,'g12'\)", html, re.S)
    vis = [_strip(meth.group(1)) if meth else ""]
    # reconstruye el texto visible de tarjetas / cabeceras / alertas a partir de los JSON
    vis.append(door)
    vis.append(rg.get("regime_es") or "")
    inp = rg.get("inputs") or {}
    vis.append(" ".join(str(inp.get(k) or "") for k in ("reserves_level_es", "spread_level_es")))
    vis.append(" ".join(str(f5.get(k) or "") for k in ("level_es", "nivel")))
    data_dir = os.path.join(ROOT, "data", "cad")
    for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json", "regime.json", "agent.json", "quality.json", "alerts.json"):
        blob = json.load(open(os.path.join(data_dir, fn), encoding="utf-8"))
        def _collect(o, acc, skip=False):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("history", "history_daily", "sparkline", "signal_log", "weeks"):
                        continue
                    if k.endswith("_es") and isinstance(v, str):
                        acc.append(v)
                    elif k == "levels_es" and isinstance(v, dict):
                        acc.extend(str(x) for x in v.values())
                    elif isinstance(v, (dict, list)):
                        _collect(v, acc)
            elif isinstance(o, list):
                for x in o:
                    _collect(x, acc)
        _collect(blob, vis)
    shown = "\n".join(vis)
    bad = VIS.findall(shown)
    if bad:
        fails.append("texto visible del panel CAD con SAFE/WATCH/STRESS: %s" % sorted(set(bad)))
    # cada código publicado (7 JSON + alertas) tiene su campo *_es
    def _complete(o, path, acc):
        if isinstance(o, dict):
            siblings = {
                "level": "level_es", "spread_level": "spread_level_es", "reserves_level": "reserves_level_es",
                "regime": "regime_es", "etiqueta": "etiqueta_es", "raw_regime": "raw_regime_es",
            }
            if isinstance(o.get("confirmed"), str) and N._is_code(o["confirmed"]):
                siblings["confirmed"] = "confirmed_es"
            lab = o.get("label")
            if isinstance(lab, str) and (lab in N.REGIME_ES or lab.replace(" ", "_") in N.REGIME_ES or lab.replace("_", " ") in N.REGIME_ES):
                siblings["label"] = "label_es"
            for src, dst in siblings.items():
                if src in o and isinstance(o[src], str) and o[src] and dst not in o:
                    acc.append("%s.%s sin %s (valor %s)" % (path, src, dst, o[src]))
            for k, v in o.items():
                if k in ("history", "history_daily", "sparkline", "signal_log", "weeks"):
                    continue
                if isinstance(v, (dict, list)):
                    _complete(v, "%s.%s" % (path, k), acc)
        elif isinstance(o, list):
            for i, x in enumerate(o):
                _complete(x, path + "[]", acc)
    for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json", "regime.json", "agent.json", "quality.json", "alerts.json"):
        blob = json.load(open(os.path.join(data_dir, fn), encoding="utf-8"))
        _complete(blob, fn, fails)
    # si falta una traducción, el refresco deja el código y el anotador lo declara
    miss = []
    sample = {"level": "NO_SUCH_LEVEL"}
    N.annotate_obj(sample, "probe", miss, False)
    if sample.get("level_es") != "NO_SUCH_LEVEL" or not any("NO_SUCH_LEVEL" in m for m in miss):
        fails.append("falta de traducción: debe escribir el código tal cual y declarar NO_SUCH_LEVEL (es=%s miss=%s)" % (sample.get("level_es"), miss))
    # los textos en español que ya salían hoy no cambian
    if N.GEN_ES.get("FLOOR_FRICTION") != "FRICCIÓN DE SUELO" or N.REG_ES.get("INJECTION") != "INYECCIÓN" or F.ES.get("WATCH") != "FRICCIÓN":
        fails.append("ha cambiado un texto en español que ya salía hoy (GEN_ES/REG_ES/funding ES)")
    # ── 2 · suelo absoluto de ESTRÉS ──
    fs = CFG["blocks"]["rates"]["funding_stress"]
    fl = fs.get("stress_floor") or {}
    if fl.get("mean5_at_least_bps") != 5 or "fad-press-release-2025-01-29" not in fl.get("origin", ""):
        fails.append("config: stress_floor 5 pb con origin y enlace al anuncio del 29/30-ene-2025")
    ops = list(csv.DictReader(open(os.path.join(H, "groups", "TERM_REPO_RESULTS.csv"), encoding="utf-8")))
    res = dict(hist("REAL_TIME_RAIL_AMOUNT"))
    resd = [(d, v + res.get(d, 0.0)) for d, v in hist("ACTUAL")]
    lo = CFG["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    rows = F.path(fs, hist("AVG.INTWO"), hist("V39079"), hist("OPERATING.BAND.LO"), hist("V39078"), hist("SPRA_OUT"), ops, resd, lo, end="2026-12-03")
    st = [r for r in rows if r["level"] == "STRESS"]
    # t523u · orden expresa de Sander 6-dic-2026: 34→29 por la salida de ESTRÉS aprobada en t522u (dato del día ≤ p80)
    if len(st) != 29:
        fails.append("días ESTRÉS en la era %d, se esperaban 29" % len(st))
    prev = None
    for r in rows:
        if r["level"] == "STRESS" and prev != "STRESS":  # entrada: todas las condiciones
            if not (r["mean5_bps"] >= 5 and r["corra_minus_target_bps"] > r["cuts"]["watch"] and r["mean5_bps"] > r["cuts"]["stress"] and r["intervention"]):
                fails.append("entrada en ESTRÉS %s sin todas las condiciones t521u" % r["date"])
        prev = r["level"]
    lv = {r["date"]: r["level"] for r in rows}
    for d in ("2025-09-03", "2025-09-04", "2025-09-05", "2025-09-08", "2025-09-09"):
        if lv.get(d) == "STRESS":
            fails.append("%s (media5 < 5 pb) no puede ser ESTRÉS" % d)
    if lv.get("2026-12-03") != "WATCH" or lv.get("2026-07-31") != "STRESS":
        fails.append("03-dic debe seguir FRICCIÓN y 31-jul ESTRÉS: %s / %s" % (lv.get("2026-12-03"), lv.get("2026-07-31")))
    # ── 3 · calendario heredado ──
    cb = _cb_at("2026-12-06", "2026-11-25")
    for k in TEN:
        e = cb["derived"].get(k) or {}
        if e.get("status") != "fresh" or e.get("next_publication") != "2026-12-11" or e.get("calendar") != "boc_weekly_b2":
            fails.append("06-dic: %s debería ser FRESCA con próxima 2026-12-11 (es %s, %s)" % (k, e.get("status"), e.get("next_publication")))
    cb12 = _cb_at("2026-12-12", "2026-11-25")
    w = {x["key"]: x for x in PC.clean_block("central_bank", cb12)}
    for k in TEN:
        if k not in w or w[k].get("next_publication") != "2026-12-11":
            fails.append("12-dic: %s debería estar retenida con debía publicarse 2026-12-11 (%s)" % (k, (w.get(k) or {}).get("next_publication")))
    # ── 3.3 · voto / panel ──
    pr = CFG["publish_rule"]
    vi, si = pr["vote_inputs"], pr["score_inputs"]
    for b, comps in si.items():
        if not isinstance(comps, dict):
            continue
        for comp, keys in comps.items():
            if isinstance(keys, list):
                miss = [k for k in keys if k not in vi.get(b, [])]
                if miss:
                    fails.append("score %s.%s usa %s fuera de vote_inputs" % (b, comp, miss))
    q = json.load(open(os.path.join(ROOT, "data", "cad", "quality.json"), encoding="utf-8"))
    ret = {(r.get("bloque"), r.get("clave")) for r in q.get("retenidas", [])}
    for b, keys in vi.items():
        if isinstance(keys, list):
            for k in keys:
                if (b, k) in ret:
                    fails.append("entrada de voto %s.%s está en retenidas y vota" % (b, k))
    for b in ("central_bank", "fiscal", "rates"):
        j = json.load(open(os.path.join(ROOT, "data", "cad", b + ".json"), encoding="utf-8"))
        comp = (j["signals"].get("components") or {})
        names = list(comp.get("flow", {})) + list(comp.get("level", {})) + list(comp.get("event", {}) or {})
        for n in names:
            if n not in si.get(b, {}):
                fails.append("componente del score %s.%s sin mapa en publish_rule.score_inputs" % (b, n))
    if [r for r in q.get("retenidas", []) if r.get("bloque") == "central_bank"]:
        fails.append("data/cad/quality.json: el banco central tiene retenidas con su calendario al día")
    for x in fails:
        print("FAIL", x)
    print("tests_cad_t521u: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
