"""t613u (orden de Sander, 9-dic-2026) · CAD sin publicar desde el 8-dic: rates.json.signals.label_es ausente.
Causa: ingest/funding_cad.py LABEL tiene cinco etiquetas de señal (NORMAL, FLOOR FRICTION, FUNDING STRESS, FUNDING CRISIS, NO SIGNAL) y
narrative.REGIME_ES solo traducía dos («FLOOR FRICTION» y «NO SIGNAL»). Con el dato del 8-dic la media de 5 días de CORRA − objetivo bajó de
3,8 a 2,0 pb, la señal pasó de FLOOR FRICTION a NORMAL y annotate_obj no escribió label_es; la barrera t563u/t548u §3 bloqueó el refresco.
1 · cada etiqueta de LABEL pasa por annotate_cad_data_dir (el anotador del CAD) y recibe label_es no vacío, dentro del vocabulario que exige tests_t548u_en §3.
2 · reproducción: la señal del CAD en NORMAL (como el refresco del 9-dic) pasa por annotate_obj y recibe label_es; §3 pasa.
3 · reproducción negativa: si label_es falta con la señal en NORMAL y la serie no está retenida, §3 sigue fallando (el test no se relaja).
4 · GEN_ES / GEN_ENUM (régimen general de gate.py y agent.json) no se amplían.
5 · alcance solo CAD: el anotador genérico (el del AUD) no escribe label_es para «NORMAL» (tests_t548u_identity exige la salida del AUD byte a byte).
Se trabaja sobre copias temporales de data/cad y data/aud; el repo no se toca."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import funding_cad as FC  # noqa: E402
from ingest import narrative as N  # noqa: E402
from ingest import tests_t548u_en as T  # noqa: E402

SIGNALS_PATH = "data/cad/rates.json/signals/label_es"


def _copy(tmp, name):
    root = os.path.join(tmp, name)
    for c in ("cad", "aud"):
        shutil.copytree(os.path.join(ROOT, "data", c), os.path.join(root, "data", c))
    return root


def _set_signal(root, label, with_es):
    d = os.path.join(root, "data", "cad")
    p = os.path.join(d, "rates.json")
    o = json.load(open(p, encoding="utf-8"))
    s = o["signals"]
    s["label"] = label
    s.pop("label_es", None)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    if with_es:
        N.annotate_cad_data_dir(d)  # el mismo anotador que ejecuta ingest/run.py para el CAD
    return json.load(open(p, encoding="utf-8"))["signals"]


def main() -> int:
    fails = []
    vocab = T._vocab()["state"]

    # 1 · todas las etiquetas de la señal de financiación del CAD se traducen
    tmp1 = tempfile.mkdtemp(prefix="t613u_a_")
    for level, label in FC.LABEL.items():
        with open(os.path.join(tmp1, "rates.json"), "w", encoding="utf-8") as f:
            json.dump({"signals": {"traffic_light": "GREEN", "score": 1.0, "label": label}}, f)
        N.annotate_cad_data_dir(tmp1)
        es = json.load(open(os.path.join(tmp1, "rates.json"), encoding="utf-8"))["signals"].get("label_es")
        if not (isinstance(es, str) and es.strip()):
            fails.append("1 · %s → «%s»: sin label_es" % (level, label))
        elif es not in vocab:
            fails.append("1 · %s → «%s»: label_es «%s» fuera del vocabulario de §3" % (level, label, es))

    # 2 · reproducción del refresco del 9-dic: señal NORMAL → label_es presente y §3 pasa
    tmp = tempfile.mkdtemp(prefix="t613u_")
    try:
        ok = _copy(tmp, "normal")
        sig = _set_signal(ok, FC.LABEL["SAFE"], with_es=True)
        if sig.get("label_es") != "NORMAL":
            fails.append("2 · la señal NORMAL no recibe label_es (recibe %r)" % sig.get("label_es"))
        f2, _, _ = T.check_section3(ok)
        if f2:
            fails.append("2 · §3 falla con la señal en NORMAL: %s" % f2[:2])

        # 2b · las cinco etiquetas pasan §3 como señal publicada
        for level, label in FC.LABEL.items():
            r = _copy(tmp, "lvl_" + level.replace(" ", "_"))
            _set_signal(r, label, with_es=True)
            f, _, _ = T.check_section3(r)
            if f:
                fails.append("2b · %s («%s») no pasa §3: %s" % (level, label, f[:2]))

        # 3 · sin label_es y sin serie retenida, §3 sigue fallando (el test no se ha relajado)
        bad = _copy(tmp, "missing")
        _set_signal(bad, FC.LABEL["SAFE"], with_es=False)
        f3, _, _ = T.check_section3(bad)
        if not any(SIGNALS_PATH in x for x in f3):
            fails.append("3 · con label_es ausente §3 debería fallar y no cita %s: %s" % (SIGNALS_PATH, f3[:2]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    shutil.rmtree(tmp1, ignore_errors=True)

    # 5 · alcance solo CAD
    o = {"traffic_light": "GREEN", "score": 1.0, "label": "NORMAL"}
    N.annotate_obj(o, "signals", [])
    if "label_es" in o:
        fails.append("5 · el anotador genérico (AUD) no debe escribir label_es para NORMAL: salida del AUD cambiaría")

    # 4 · el régimen general no se amplía
    for k in FC.LABEL.values():
        if k in ("NORMAL", "FUNDING STRESS", "FUNDING CRISIS") and (k in N.GEN_ES or k in N.GEN_ENUM or k in N.GEN_EN):
            fails.append("4 · «%s» no debe entrar en GEN_ES/GEN_EN/GEN_ENUM" % k)

    for f in fails:
        print("FAIL", f)
    print("tests_t613u_cad_signal_label_es: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
