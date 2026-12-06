"""t536u · orden expresa de Sander 6-dic-2026 (AUD = todo lo del CAD posterior al #21): etiquetas en español del AUD.
· Sin diccionarios propios: los del AUD son alias de las tablas de narrative.py (GEN_ES y hermanas).
· annotate_data_dir sobre una copia de data/aud: ningún código sin traducir; si falta uno se imprime el código y el test falla.
· Sonda: un código desconocido sale en la lista de faltantes (nada se inventa).
· rules_es con las mismas claves que rules; threshold_es/levels_es/phase_es/flags_es/detail_es presentes; la note del Signal log no cambia.
· Ningún valor *_es lleva SAFE/WATCH/STRESS como palabra suelta. friction_floor del AUD = 0 pb (t529u)."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import tempfile

from . import narrative as N
from . import funding_aud as FA
from . import blocks_aud_t526u as BA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BARE = re.compile(r"\b(SAFE|WATCH|STRESS)\b")


def _load(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def _es_strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if k.endswith("_es") and k[:-3] in o or k in ("detail_es",):
                yield from _flat(v, path + "." + k)
            else:
                yield from _es_strings(v, path + "." + k)
    elif isinstance(o, list):
        for x in o:
            yield from _es_strings(x, path + "[]")


def _flat(v, path):
    if isinstance(v, str):
        yield path, v
    elif isinstance(v, dict):
        for k, x in v.items():
            if "levels_es" not in path:  # en levels_es las claves son los códigos internos; se miran los valores
                yield path + "{" + str(k) + "}", str(k)
            yield from _flat(x, path)
    elif isinstance(v, list):
        for x in v:
            yield from _flat(x, path)


def main() -> int:
    fails = []
    if FA.LABEL_ES is not N.LEVEL_ES_FUNDING:
        fails.append("funding_aud.LABEL_ES no es alias de narrative.LEVEL_ES_FUNDING")
    if BA.NIVEL_ES is not N.LEVEL_ES_SERIES:
        fails.append("blocks_aud_t526u.NIVEL_ES no es alias de narrative.LEVEL_ES_SERIES")
    if BA._ES_WORDS is not N.NOTE_ES_WORDS:
        fails.append("blocks_aud_t526u._ES_WORDS no es alias de narrative.NOTE_ES_WORDS")
    if N.GEN_ES.get("FLOOR_FRICTION") != "FRICCIÓN DE SUELO" or N.PHASE_ES.get("REPOSICION") != "REPOSICIÓN":
        fails.append("han cambiado textos de GEN_ES/PHASE_ES que ya salían")

    # sonda: un código sin traducción debe salir en la lista de faltantes
    probe = {"level": "FOO_NIVEL", "phase": "FASE_X"}
    miss = N.annotate_obj(probe, "sonda", [])
    if not any("FOO_NIVEL" in m for m in miss) or not any("FASE_X" in m for m in miss):
        fails.append("la sonda de código sin traducir no se detecta: %s" % miss)

    src = os.path.join(ROOT, "data", "aud")
    tmp = tempfile.mkdtemp(prefix="aud_es_")
    try:
        dst = os.path.join(tmp, "aud")
        shutil.copytree(src, dst)
        before = {f: _load("data/aud/" + f) for f in ("central_bank.json", "fiscal.json", "banking.json", "rates.json")}
        missing = N.annotate_data_dir(dst)
        for m in missing:
            print("FALTA traducción:", m)
        if missing:
            fails.append("%d códigos sin traducción en data/aud: %s" % (len(missing), missing[:5]))
        cb = json.load(open(os.path.join(dst, "central_bank.json"), encoding="utf-8"))
        rg = json.load(open(os.path.join(dst, "regime.json"), encoding="utf-8"))
        ph = cb["derived"]["balance_sheet_phase"]
        if ph.get("phase") == "REPOSICION" and ph.get("phase_es") != "REPOSICIÓN":
            fails.append("balance_sheet_phase.phase_es debe ser REPOSICIÓN: %r" % ph.get("phase_es"))
        if "fase REPOSICIÓN" not in (rg.get("flags_es") or []) and "PHASE_REPOSICION" in (rg.get("flags") or []):
            fails.append("regime.flags_es sin «fase REPOSICIÓN»")
        rules, rules_es = rg.get("rules") or {}, rg.get("rules_es") or {}
        if not rules or list(rules) != list(rules_es):
            fails.append("rules_es no tiene las mismas claves que rules")
        log = (cb.get("history") or {}).get("signal_log") or []
        old = (before["central_bank.json"].get("history") or {}).get("signal_log") or []
        n = 0
        for a, b in zip(old, log):
            if a.get("note") != b.get("note"):
                fails.append("signal_log[%s]: la note original ha cambiado" % a.get("date"))
            if isinstance(b.get("note"), str):
                n += 1
                if not b.get("detail_es"):
                    fails.append("signal_log[%s]: falta detail_es" % b.get("date"))
        if not n:
            fails.append("el Signal log del AUD no tiene entradas con note")
        thr_n = 0
        for fn in ("central_bank.json", "rates.json", "fiscal.json", "banking.json"):
            o = json.load(open(os.path.join(dst, fn), encoding="utf-8"))
            for p, v in _es_strings(o, fn):
                if BARE.search(v):
                    fails.append("%s: «%s» lleva SAFE/WATCH/STRESS suelto" % (p, v))
            def lv(x):
                nonlocal thr_n
                if isinstance(x, dict):
                    if isinstance(x.get("thresholds"), dict) and isinstance(x["thresholds"].get("levels"), dict) and any(k not in ("range_low", "range_high") for k in x["thresholds"]["levels"]):
                        thr_n += 1
                        if not x["thresholds"].get("levels_es"):
                            fails.append("%s: thresholds sin levels_es" % fn)
                    for y in x.values():
                        lv(y)
                elif isinstance(x, list):
                    for y in x:
                        lv(y)
            lv(o)
        for p, v in _es_strings(rg, "regime.json"):
            if BARE.search(v):
                fails.append("%s: «%s» lleva SAFE/WATCH/STRESS suelto" % (p, v))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    cfg = _load("config/aud.json")
    txt = json.dumps(cfg)
    if '"mean5_above_bps": 0' not in txt:
        fails.append("config/aud.json: friction_floor.mean5_above_bps = 0 no está")
    for x in fails:
        print("FAIL", x)
    print("tests_aud_t536u_labels: %d fallos (umbrales %d, entradas del log %d)" % (len(fails), thr_n, n))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
