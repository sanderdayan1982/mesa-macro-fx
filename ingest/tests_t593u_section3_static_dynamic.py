"""t593u · orden expresa de Sander 8-dic-2026: test del test de tests_t548u_en §3 (estáticos frente a dependientes del dato).
1 · Si se borra un *_es estático (etiqueta / nota de método), §3 falla.
2 · Si cambia signals/label_es de INYECCIÓN a NEUTRAL, §3 pasa.
    t593u (decisión posterior): si se borra fiscal signals/label_es del CAD, §3 falla (rutas dependientes esperadas en el fixture).
3 · Si un dependiente del dato queda vacío o fuera del vocabulario permitido, §3 falla.
Se trabaja sobre copias temporales de data/cad y data/aud; el repo no se toca."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import tests_t548u_en as T  # noqa: E402


def _edit(root, rel, fn):
    p = os.path.join(root, rel)
    o = json.load(open(p, encoding="utf-8"))
    fn(o)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def _copy(tmp, name):
    root = os.path.join(tmp, name)
    for c in ("cad", "aud"):
        shutil.copytree(os.path.join(ROOT, "data", c), os.path.join(root, "data", c))
    return root


def main() -> int:
    fails, notes = [], []
    tmp = tempfile.mkdtemp(prefix="t593u_")
    try:
        base = _copy(tmp, "base")
        f0, n_static, n_dep = T.check_section3(base)
        if f0:
            fails.append("la copia sin cambios no pasa §3: %s" % f0[:3])
        notes.append("base: %d estáticos · %d dependientes del dato" % (n_static, n_dep))

        # 1 · borrar un *_es estático → §3 falla (dos estáticos: nota de método rules_es y levels_es de umbrales)
        for i, (rel, key) in enumerate((("data/cad/regime.json", "rules_es"),
                                        ("data/aud/central_bank.json", None))):
            r = _copy(tmp, "static%d" % i)
            if key:
                _edit(r, rel, lambda o: o.pop(key))
                what = rel + "/" + key
            else:
                def rm(o):
                    del o["series"]["es_balances_daily"]["thresholds"]["levels_es"]
                _edit(r, rel, rm)
                what = rel + "/series/es_balances_daily/thresholds/levels_es"
            f, _, _ = T.check_section3(r)
            if not any("estáticos" in x for x in f):
                fails.append("borrar el estático %s no hace fallar §3: %s" % (what, f))
            else:
                notes.append("borrar estático %s → §3 falla (ok)" % what)

        # 2 · signals/label_es INYECCIÓN → NEUTRAL → §3 pasa
        r = _copy(tmp, "dyn")
        before = json.load(open(os.path.join(r, "data/cad/central_bank.json"), encoding="utf-8"))["signals"].get("label_es")
        _edit(r, "data/cad/central_bank.json", lambda o: o["signals"].__setitem__("label_es", "INYECCIÓN"))
        f_inj, _, _ = T.check_section3(r)
        _edit(r, "data/cad/central_bank.json", lambda o: o["signals"].__setitem__("label_es", "NEUTRAL"))
        f_neu, _, _ = T.check_section3(r)
        if f_inj or f_neu:
            fails.append("signals/label_es INYECCIÓN→NEUTRAL hace fallar §3: %s / %s" % (f_inj, f_neu))
        else:
            notes.append("signals/label_es (era «%s») INYECCIÓN → NEUTRAL → §3 pasa (ok)" % before)
        # también el fiscal del CAD, que es el que cambió con el refresco del 7-dic
        r = _copy(tmp, "dyn2")
        _edit(r, "data/cad/fiscal.json", lambda o: o["signals"].__setitem__("label_es", "INYECCIÓN"))
        f_inj, _, _ = T.check_section3(r)
        _edit(r, "data/cad/fiscal.json", lambda o: o["signals"].__setitem__("label_es", "NEUTRAL"))
        f_neu, _, _ = T.check_section3(r)
        if f_inj or f_neu:
            fails.append("fiscal signals/label_es INYECCIÓN→NEUTRAL hace fallar §3: %s / %s" % (f_inj, f_neu))
        else:
            notes.append("fiscal signals/label_es INYECCIÓN → NEUTRAL → §3 pasa (ok)")

        # 3 · dependiente del dato vacío o fuera del vocabulario → §3 falla
        r = _copy(tmp, "vocab")
        _edit(r, "data/cad/fiscal.json", lambda o: o["signals"].__setitem__("label_es", "SUBE MUCHO"))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x for x in f):
            fails.append("signals/label_es fuera del vocabulario no hace fallar §3")
        r = _copy(tmp, "empty")
        _edit(r, "data/cad/regime.json", lambda o: o["regimes"]["fiscal"].__setitem__("label_es", ""))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x for x in f):
            fails.append("regimes/fiscal/label_es vacío no hace fallar §3")
        r = _copy(tmp, "nan")
        def nan(o):
            k = next(iter(o["signals"]["alerts"][0]["threshold_es"]))
            o["signals"]["alerts"][0]["threshold_es"][k] = float("nan")
        _edit(r, "data/cad/rates.json", nan)
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x for x in f):
            fails.append("threshold_es con NaN no hace fallar §3")
        r = _copy(tmp, "gone")
        _edit(r, "data/cad/fiscal.json", lambda o: o["signals"].pop("label_es"))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x and "fiscal.json/signals/label_es" in x for x in f):
            fails.append("borrar fiscal signals/label_es del CAD no hace fallar §3: %s" % f)
        else:
            notes.append("borrar fiscal signals/label_es del CAD → §3 falla (ok)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for x in notes:
        print("NOTA", x)
    for x in fails:
        print("FAIL", x)
    print("tests_t593u_section3_static_dynamic: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
