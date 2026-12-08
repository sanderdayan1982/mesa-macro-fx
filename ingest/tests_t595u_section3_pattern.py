"""t595u · orden expresa de Sander 8-dic-2026: test del test de tests_t548u_en §3 con el patrón de códigos de estado del motor
(ENGINE_STATE_ES_T595U, además de la lista DATA_DEPENDENT_ES de la t593u).
1 · INYECCIÓN → NEUTRAL en regime_es / confirmed_es / raw_regime_es / state.confirmed_es (régimen fiscal del CAD) → §3 pasa.
2 · NORMAL → VIGILANCIA en level_es (sovereign_bonds_wow_pct del CAD y una serie estática antes de la t595u) → §3 pasa.
3 · Borrar una etiqueta estática (levels_es de umbrales; etiqueta_es «CONTEXTO» de a31_context) → §3 falla.
4 · Borrar una ruta dependiente esperada (régimen fiscal del CAD regime_es; fiscal signals/label_es) → §3 falla.
Extra · código de estado fuera del vocabulario permitido → §3 falla.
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
    tmp = tempfile.mkdtemp(prefix="t595u_")
    try:
        base = _copy(tmp, "base")
        f0, n_static, n_dep = T.check_section3(base)
        if f0:
            fails.append("la copia sin cambios no pasa §3: %s" % f0[:3])
        notes.append("base: %d estáticos · %d dependientes del dato" % (n_static, n_dep))

        # 1 · INYECCIÓN → NEUTRAL en los cuatro campos del régimen fiscal del CAD
        r = _copy(tmp, "regime")
        paths = ["data/cad/regime.json/regimes/fiscal/regime_es",
                 "data/cad/regime.json/regimes/fiscal/confirmed_es",
                 "data/cad/regime.json/regimes/fiscal/raw_regime_es",
                 "data/cad/regime.json/regimes/fiscal/state/confirmed_es"]

        def set_regime(o):
            f = o["regimes"]["fiscal"]
            f["regime_es"] = f["confirmed_es"] = f["raw_regime_es"] = "NEUTRAL"
            f["state"]["confirmed_es"] = "NEUTRAL"

        def set_inj(o):
            f = o["regimes"]["fiscal"]
            f["regime_es"] = f["confirmed_es"] = f["raw_regime_es"] = "INYECCIÓN"
            f["state"]["confirmed_es"] = "INYECCIÓN"
        _edit(r, "data/cad/regime.json", set_inj)
        f_inj, _, _ = T.check_section3(r)
        _edit(r, "data/cad/regime.json", set_regime)
        f_neu, _, _ = T.check_section3(r)
        not_pat = [p for p in paths if not T.is_engine_state_es(p)]
        if f_inj or f_neu or not_pat:
            fails.append("régimen fiscal CAD INYECCIÓN→NEUTRAL en %s hace fallar §3: %s / %s · fuera del patrón %s"
                         % (paths, f_inj, f_neu, not_pat))
        else:
            notes.append("régimen fiscal CAD: regime_es, confirmed_es, raw_regime_es, state.confirmed_es INYECCIÓN → NEUTRAL → §3 pasa (ok)")

        # 2 · NORMAL → VIGILANCIA en level_es
        for rel, keys in (("data/cad/central_bank.json", ("derived", "sovereign_bonds_wow_pct")),
                          ("data/cad/central_bank.json", ("series", "reserves"))):
            r = _copy(tmp, "level_" + keys[1])
            p = rel + "/" + "/".join(keys) + "/level_es"

            def setlvl(val):
                def fn(o):
                    o[keys[0]][keys[1]]["level_es"] = val
                return fn
            _edit(r, rel, setlvl("NORMAL"))
            f_n, _, _ = T.check_section3(r)
            _edit(r, rel, setlvl("VIGILANCIA"))
            f_v, _, _ = T.check_section3(r)
            if f_n or f_v or not T.is_engine_state_es(p):
                fails.append("%s NORMAL→VIGILANCIA hace fallar §3: %s / %s" % (p, f_n, f_v))
            else:
                notes.append("%s NORMAL → VIGILANCIA → §3 pasa (ok)" % p)

        # 3 · borrar una etiqueta estática → §3 falla
        def rm_levels(o):
            del o["series"]["reserves"]["thresholds"]["levels_es"]

        def rm_ctx(o):
            del o["derived"]["a31_context"]["etiqueta_es"]
        for rel, fn, what in (("data/cad/central_bank.json", rm_levels, "series/reserves/thresholds/levels_es"),
                              ("data/aud/central_bank.json", rm_ctx, "derived/a31_context/etiqueta_es")):
            r = _copy(tmp, "static_" + what.split("/")[-1] + rel.split("/")[1])
            _edit(r, rel, fn)
            f, _, _ = T.check_section3(r)
            if not any("estáticos" in x for x in f):
                fails.append("borrar el estático %s/%s no hace fallar §3: %s" % (rel, what, f))
            else:
                notes.append("borrar estático %s/%s → §3 falla (ok)" % (rel, what))

        # 4 · borrar una ruta dependiente esperada → §3 falla
        r = _copy(tmp, "dep_regime")
        _edit(r, "data/cad/regime.json", lambda o: o["regimes"]["fiscal"].pop("regime_es"))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x and "regimes/fiscal/regime_es" in x for x in f):
            fails.append("borrar regimes/fiscal/regime_es del CAD no hace fallar §3: %s" % f)
        else:
            notes.append("borrar data/cad/regime.json/regimes/fiscal/regime_es → §3 falla (ok)")
        r = _copy(tmp, "dep_label")
        _edit(r, "data/cad/fiscal.json", lambda o: o["signals"].pop("label_es"))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x and "fiscal.json/signals/label_es" in x for x in f):
            fails.append("borrar fiscal signals/label_es del CAD no hace fallar §3: %s" % f)
        else:
            notes.append("borrar data/cad/fiscal.json/signals/label_es → §3 falla (ok)")

        # extra · código de estado fuera del vocabulario → §3 falla
        r = _copy(tmp, "vocab")
        _edit(r, "data/cad/regime.json", lambda o: o["regimes"]["fiscal"].__setitem__("regime_es", "SUBE MUCHO"))
        f, _, _ = T.check_section3(r)
        if not any("dependientes" in x and "fuera del vocabulario" in x for x in f):
            fails.append("regime_es fuera del vocabulario no hace fallar §3: %s" % f)
        else:
            notes.append("regime_es fuera del vocabulario → §3 falla (ok)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for x in notes:
        print("NOTA", x)
    for x in fails:
        print("FAIL", x)
    print("tests_t595u_section3_pattern: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
