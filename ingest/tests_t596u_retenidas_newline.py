"""t596u · orden expresa de Sander 8-dic-2026: test del arreglo de la barrera del AUD.
1 · §3 y series retenidas (generaliza la excepción t566u de tib_settled):
    a · una ruta *_es de una serie que quality.json lista en «retenidas» puede faltar → §3 pasa
        (caso real: data/aud/central_bank.json/derived/omo_matured_daily, retenida bajo el calendario rba_maturity);
    b · la misma ruta falta y la serie NO está retenida → §3 falla;
    c · la excepción vale solo para esa serie: con omo_matured_daily retenida, borrar otra serie no retenida → §3 falla.
2 · liquidity_reporter._wj escribe siempre el salto de línea final; dos escrituras seguidas dan bytes idénticos y terminan en «\\n».
Se trabaja sobre copias temporales; el repo no se toca."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import tests_t548u_en as T  # noqa: E402
from ingest import liquidity_reporter as LR  # noqa: E402

OMO = "omo_matured_daily"
OMO_PATH = "data/aud/central_bank.json/derived/omo_matured_daily/level_es"


def _load(root, rel):
    return json.load(open(os.path.join(root, rel), encoding="utf-8"))


def _save(root, rel, o):
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _copy(tmp, name):
    root = os.path.join(tmp, name)
    for c in ("cad", "aud"):
        shutil.copytree(os.path.join(ROOT, "data", c), os.path.join(root, "data", c))
    return root


def _drop_series(root, block, key):
    rel = "data/aud/%s.json" % block
    o = _load(root, rel)
    for cont in ("derived", "series", "series_v04"):
        (o.get(cont) or {}).pop(key, None)
    _save(root, rel, o)


def _set_withheld(root, block, key, on):
    rel = "data/aud/quality.json"
    q = _load(root, rel)
    ret = [r for r in q.get("retenidas", []) if (r.get("bloque"), r.get("clave")) != (block, key)]
    wh = [r for r in q.get("withheld", []) if (r.get("block"), r.get("key")) != (block, key)]
    if on:
        ret.append({"bloque": block, "clave": key, "causa": "t596u test: la fuente no ha publicado según su calendario real"})
        wh.append({"block": block, "key": key, "status": "unavailable"})
    q["retenidas"], q["withheld"] = ret, wh
    _save(root, rel, q)


def main() -> int:
    fails, notes = [], []
    tmp = tempfile.mkdtemp(prefix="t596u_")
    try:
        base = _copy(tmp, "base")
        f0, _, _ = T.check_section3(base)
        if f0:
            fails.append("la copia sin cambios no pasa §3: %s" % f0[:3])

        # 1a · omo_matured_daily retenida y ausente → §3 pasa
        r = _copy(tmp, "retenida")
        _drop_series(r, "central_bank", OMO)
        _set_withheld(r, "central_bank", OMO, True)
        f, _, _ = T.check_section3(r)
        if f or not T.is_withheld_series_path(OMO_PATH, r):
            fails.append("omo_matured_daily retenida y ausente hace fallar §3: %s" % f)
        else:
            notes.append("omo_matured_daily retenida en quality.json y ausente → §3 pasa (ok)")

        # 1b · omo_matured_daily ausente y NO retenida → §3 falla
        r = _copy(tmp, "no_retenida")
        _drop_series(r, "central_bank", OMO)
        _set_withheld(r, "central_bank", OMO, False)
        f, _, _ = T.check_section3(r)
        if not any("omo_matured_daily/level_es" in x for x in f):
            fails.append("omo_matured_daily ausente sin estar retenida no hace fallar §3: %s" % f)
        else:
            notes.append("omo_matured_daily ausente y no retenida → §3 falla (ok)")

        # 1c · la excepción es solo de esa serie: otra serie no retenida ausente → §3 falla
        r = _copy(tmp, "otra")
        _drop_series(r, "central_bank", OMO)
        _set_withheld(r, "central_bank", OMO, True)
        _drop_series(r, "central_bank", "omo_dealt_daily")
        _set_withheld(r, "central_bank", "omo_dealt_daily", False)
        f, _, _ = T.check_section3(r)
        if not any("omo_dealt_daily" in x for x in f) or any("omo_matured_daily/level_es" in x for x in f):
            fails.append("con omo_matured_daily retenida, borrar omo_dealt_daily (no retenida) no se detecta bien: %s" % f)
        else:
            notes.append("omo_matured_daily retenida + omo_dealt_daily no retenida ausente → §3 falla solo por omo_dealt_daily (ok)")

        # tib_settled (excepción original) sigue cubierta por la generalización
        r = _copy(tmp, "tib")
        _drop_series(r, "fiscal", "tib_settled")
        _set_withheld(r, "fiscal", "tib_settled", True)
        f, _, _ = T.check_section3(r)
        if f:
            fails.append("tib_settled retenida y ausente hace fallar §3: %s" % f)
        else:
            notes.append("tib_settled retenida y ausente → §3 pasa (ok)")

        # 2 · _wj: salto de línea final e idempotencia
        obj = {"b": [1, 2], "a": "ñ"}
        p = os.path.join(tmp, "w", "agent.json")
        LR._wj(p, obj)
        b1 = open(p, "rb").read()
        LR._wj(p, json.load(open(p, encoding="utf-8")))
        b2 = open(p, "rb").read()
        if not b1.endswith(b"\n"):
            fails.append("_wj no escribe el salto de línea final")
        if b1 != b2:
            fails.append("dos escrituras seguidas de _wj no dan bytes idénticos")
        if not any(x.startswith("_wj") for x in fails):
            notes.append("_wj: termina en salto de línea y dos escrituras seguidas dan bytes idénticos (ok)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for x in notes:
        print("NOTA", x)
    for x in fails:
        print("FAIL", x)
    print("tests_t596u_retenidas_newline: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
