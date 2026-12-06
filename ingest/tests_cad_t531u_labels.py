"""t531u / t532u · orden expresa de Sander 6-dic-2026: cada código que el panel CAD muestra en los campos nuevos tiene su *_es.

· threshold_es (tablas «Layer alerts» de COMMAND): niveles de serie → VIGILANCIA/ESTRÉS/CRISIS/NORMAL; medida de funding → FRICCIÓN/ESTRÉS.
· rules_es (REGIME): una regla_es por regla de regime.json; `rules` no cambia.
· detail_es (HISTORY «Signal log»): desde los componentes (entrada de hoy) o con GEN_ES + fase (entradas antiguas); `note` no cambia.
· fases del histórico: QE, QT, REPOSICIÓN, ESTABLE, NORMALIZACIÓN. Si falta una, el código sale tal cual y el test falla con su nombre."""
from __future__ import annotations

import json
import os
import re

from . import narrative as N

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "cad")
BARE = re.compile(r"\b(SAFE|WATCH|STRESS)\b")
PHASE_NOTE = re.compile(r"phase (\S+)")


def J(fn):
    return json.load(open(os.path.join(D, fn), encoding="utf-8"))


def main() -> int:
    fails = []
    # ── fases ──
    # t532u · orden expresa de Sander 6-dic-2026: STEADY → ESTABLE; phase_es de COMMAND y flags_es.
    want = {"QE": "QE", "QT": "QT", "REPOSICION": "REPOSICIÓN", "ESTABLE": "ESTABLE", "NORMALIZATION": "NORMALIZACIÓN", "STEADY": "ESTABLE"}
    if N.PHASE_ES != want:
        fails.append("PHASE_ES no es la lista ordenada (QE, QT, REPOSICIÓN, ESTABLE, NORMALIZACIÓN; STEADY → ESTABLE): %s" % N.PHASE_ES)
    es, miss = N.translate_phase("STEADY")
    if es != "ESTABLE" or miss:
        fails.append("STEADY no traduce a ESTABLE: %s miss=%s" % (es, miss))
    # ── 1 · umbrales ──
    blocks = {fn: J(fn) for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json")}
    n_thr = 0
    for fn, b in blocks.items():
        for a in ((b.get("signals") or {}).get("alerts")) or []:
            th = a.get("threshold")
            if not isinstance(th, dict) or not a.get("metric"):
                continue
            n_thr += 1
            te = a.get("threshold_es")
            if not isinstance(te, dict) or len(te) != len(th):
                fails.append("%s %s: falta threshold_es o no tiene las mismas claves que threshold" % (fn, a["metric"]))
                continue
            for k, v in te.items():
                if BARE.search(k):
                    fails.append("%s %s: threshold_es con código en inglés «%s»" % (fn, a["metric"], k))
            fund = a["metric"] == "funding_stress_5d"
            for k in th:
                code = k.split(" ")[0]
                tbl = N.LEVEL_ES_FUNDING if fund else N.LEVEL_ES_SERIES
                if code in ("SAFE", "WATCH", "STRESS", "CRISIS") and tbl[code] not in " ".join(te):
                    fails.append("%s %s: el nivel %s no sale como %s en threshold_es" % (fn, a["metric"], code, tbl[code]))
            if fund and "FRICCIÓN" not in " ".join(te):
                fails.append("%s: el umbral de funding no usa FRICCIÓN" % fn)
            if a.get("level_es") != (N.LEVEL_ES_FUNDING if fund else N.LEVEL_ES_SERIES).get(a.get("level"), a.get("level")):
                fails.append("%s %s: level_es «%s» no corresponde al nivel %s" % (fn, a["metric"], a.get("level_es"), a.get("level")))
    if n_thr < 5:
        fails.append("se esperaban al menos 5 tablas de umbrales en los JSON, hay %d" % n_thr)
    # ── 2 · reglas del régimen ──
    rg = J("regime.json")
    rules, rules_es = rg.get("rules") or {}, rg.get("rules_es") or {}
    if not rules or set(rules) != set(rules_es):
        fails.append("regime.json: rules_es no tiene una regla_es por regla (%s vs %s)" % (sorted(rules), sorted(rules_es)))
    for k, v in rules_es.items():
        if BARE.search(v):
            fails.append("regime.json rules_es[%s] con SAFE/WATCH/STRESS: %s" % (k, v))
    # ── 3 · signal log ──
    n_log = 0
    for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json"):
        for en in ((blocks[fn].get("history") or {}).get("signal_log")) or []:
            if not isinstance(en.get("note"), str):
                continue
            n_log += 1
            de = en.get("detail_es")
            if not isinstance(de, str) or not de:
                fails.append("%s signal_log %s: falta detail_es" % (fn, en.get("date")))
                continue
            if BARE.search(de):
                fails.append("%s signal_log %s: detail_es con código en inglés: %s" % (fn, en.get("date"), de))
            for ph in PHASE_NOTE.findall(en["note"]):
                es, miss = N.translate_phase(ph)
                if miss:
                    fails.append("%s signal_log %s: fase sin traducir: %s" % (fn, en.get("date"), ph))
                elif "phase " + es not in de:
                    fails.append("%s signal_log %s: detail_es no lleva la fase %s" % (fn, en.get("date"), es))
    if n_log < 10:
        fails.append("se esperaban entradas del Signal log, hay %d" % n_log)
    # ── 3b · fase de COMMAND (t532u) ──
    ph = ((blocks["central_bank.json"].get("derived") or {}).get("balance_sheet_phase")) or {}
    if ph.get("phase") and ph.get("phase_es") != N.translate_phase(ph["phase"])[0]:
        fails.append("central_bank.balance_sheet_phase: falta phase_es o no coincide: %s" % ph)
    if ph.get("phase") == "REPOSICION" and ph.get("phase_es") != "REPOSICIÓN":
        fails.append("tarjeta Balance-sheet phase: phase_es debe ser REPOSICIÓN: %s" % ph.get("phase_es"))
    flags, flags_es = rg.get("flags") or [], rg.get("flags_es") or []
    if len(flags) != len(flags_es):
        fails.append("regime.json: flags_es no tiene una marca por flag (%s vs %s)" % (flags, flags_es))
    for f, fe in zip(flags, flags_es):
        if f.startswith("PHASE_"):
            es, miss = N.translate_phase(f[6:])
            if miss or fe != "fase " + es:
                fails.append("regime.flags_es de %s: %s (esperado «fase %s»)" % (f, fe, es))
            if f == "PHASE_REPOSICION" and "REPOSICIÓN" not in fe:
                fails.append("marca de COMMAND: flags_es no lleva REPOSICIÓN con tilde: %s" % fe)
    # ── 4 · sondas: lo que falta se ve ──
    miss = []
    N.annotate_obj({"metric": "x", "level": "SAFE", "threshold": {"WATCH": 1, "NO_SUCH_LEVEL": 2}}, "probe", miss, False)
    if not any("NO_SUCH_LEVEL" in m for m in miss):
        fails.append("sonda: un código de umbral sin traducción no se registra en `missing`")
    miss = []
    es = N.detail_es_from_note("NetLiq X · reserves WATCH (in range) · phase NO_SUCH_PHASE", miss)
    if "NO_SUCH_PHASE" not in es or not any("NO_SUCH_PHASE" in m for m in miss):
        fails.append("sonda: una fase sin traducción debe salir tal cual y registrarse en missing")
    miss = []
    es = N.detail_es_from_components("RISK_OFF", "WATCH", True, "QT", miss)
    if es != "NetLiq RISK_OFF · reserves VIGILANCIA (in range) · phase QT" or miss:
        fails.append("sonda: detail_es desde componentes: %s %s" % (es, miss))
    es = N.detail_es_from_note("NetLiq NEUTRAL · reserves STRESS (out of range) · phase REPOSICION", [])
    if es != "NetLiq NEUTRAL · reserves ESTRÉS (out of range) · phase REPOSICIÓN":
        fails.append("sonda: detail_es desde una entrada antigua: %s" % es)
    miss = []
    es = N.detail_es_from_components("NEUTRAL", "SAFE", True, "STEADY", miss)
    if es != "NetLiq NEUTRAL · reserves NORMAL (in range) · phase ESTABLE" or miss:
        fails.append("sonda: STEADY → ESTABLE desde componentes: %s %s" % (es, miss))
    sample = {"phase": "STEADY", "flags": ["PHASE_STEADY", "OTHER_FLAG"]}
    N.annotate_obj(sample, "probe", [], False)
    N.annotate_flags(sample, [])
    if sample.get("phase_es") != "ESTABLE" or sample.get("flags_es") != ["fase ESTABLE", "OTHER_FLAG"]:
        fails.append("sonda: phase_es/flags_es de STEADY: %s" % sample)
    # ── 5 · calidad: ningún código sin traducir en la publicación ──
    q = J("quality.json")
    if q.get("labels_es_missing"):
        fails.append("quality.json lista códigos sin traducción: %s" % q["labels_es_missing"])
    for x in fails:
        print("FAIL", x)
    print("tests_cad_t531u_labels: %d fallos (umbrales %d, reglas %d, entradas del log %d)" % (len(fails), n_thr, len(rules), n_log))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
