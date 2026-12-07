"""t548u · orden expresa de Sander 6-dic-2026 (t547u/t548u): el panel del CAD y del AUD pinta solo *_en.
1 · Paridad: cada clave de GEN_ES tiene su clave en GEN_EN y al revés (y lo mismo en cada tabla compañera ES/EN).
2 · Un código sin traducción sale tal cual y queda en la lista de faltantes (el test falla si no se detecta).
3 · Los JSON del CAD y del AUD siguen teniendo todos los *_es de main 42251399, con el mismo valor (los leen los bots especialistas), salvo los cuatro campos dinámicos documentados en t566u.
    t554u: fixture regenerado desde main f7a5334b con tools/t554u_es_fixture.py; las entradas de métrica (dict con value) no cuentan.
    t593u (orden expresa de Sander 8-dic-2026): §3 separa los *_es estáticos (igualdad exacta con el fixture) de los dependientes del dato
    (DATA_DEPENDENT_ES, lista escrita abajo): estos solo deben existir, no estar vacíos y usar el vocabulario permitido. El fixture se regeneró
    solo quitando los dependientes del dato (642 → 454; ningún estático cambia).
4 · labels_en_missing vacío: quality.json no lista faltantes y una pasada nueva del anotador inglés sobre una copia no encuentra ninguno."""
from __future__ import annotations

import gzip
import json
import math
import re
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import narrative as N  # noqa: E402

FIX = os.path.join(ROOT, "ingest", "fixtures", "t548u_identity", "es_fields_main.json.gz")


def _get(path):
    return _get_in(ROOT, path)


def _get_in(root, path):
    fn, _, rest = path.partition("/")
    while "/" in rest and not fn.endswith(".json"):
        a, _, rest = rest.partition("/")
        fn += "/" + a
    o = json.load(open(os.path.join(root, fn), encoding="utf-8"))
    for seg in rest.split("/"):
        m = re.fullmatch(r"(.*?)((?:\[\d+\])*)", seg)
        o = o[m.group(1)]
        for i in re.findall(r"\[(\d+)\]", m.group(2)):
            o = o[int(i)]
    return o


def _strip_en(o):
    """quita los gemelos *_en nuevos (y jefe_en): lo demás debe ser idéntico a main."""
    if isinstance(o, dict):
        return {k: _strip_en(v) for k, v in o.items() if not k.endswith("_en")}
    if isinstance(o, list):
        return [_strip_en(x) for x in o]
    return o


# ───────────── t593u · orden expresa de Sander 8-dic-2026: §3 estáticos frente a dependientes del dato ─────────────
# Campos *_es DEPENDIENTES DEL DATO (el motor los recalcula en cada refresco): solo se exige que existan, no estén vacíos y usen el
# vocabulario permitido. Lista escrita aquí, no deducida por heurística. Criterio: los que nombra la orden (signals/label_es,
# regimes/*/label_es, threshold_es, detail_es, alerts/*) más los que cambiaron en los 335 refrescos de datos del bot de CAD/AUD desde el
# fixture t554u (29fe79a0f): flags_es, level_es de omo_share_of_es (y su price_confirmation), level_es de tib_settled y la fila
# history/rows/omo_share_of_es. Los demás *_es (etiquetas, nombres, notas de método, levels_es, rules_es, changelog…) son estáticos.
DATA_DEPENDENT_ES = (
    ("signals/label_es", re.compile(r"/signals/label_es$")),
    ("regimes/*/label_es", re.compile(r"/regime\.json/regimes/[^/]+/label_es$")),
    ("threshold_es", re.compile(r"/threshold_es$")),
    ("detail_es (signal_log)", re.compile(r"/detail_es$")),
    ("alerts/*", re.compile(r"/alerts\[\d+\]/")),
    ("flags_es", re.compile(r"/flags_es$")),
    ("omo_share_of_es/level_es", re.compile(r"/derived/omo_share_of_es/level_es$")),
    ("omo_share_of_es/price_confirmation/level_es", re.compile(r"/omo_share_of_es/price_confirmation/level_es$")),
    ("tib_settled/level_es", re.compile(r"/derived/tib_settled/level_es$")),
    ("history/rows/omo_share_of_es (serie numérica)", re.compile(r"/history/rows/omo_share_of_es$")),
)


def is_data_dependent(path):
    return any(rx.search(path) for _, rx in DATA_DEPENDENT_ES)


def _vocab():
    """Vocabulario permitido en español, sacado de las tablas de narrative.py (no escrito a ojo)."""
    states = set(N.REGIME_ES.values()) | set(N.GEN_ES.values()) | set(N.REG_ES.values())
    levels = set(N.LEVEL_ES_SERIES.values()) | set(N.LEVEL_ES_FUNDING.values())
    signals = set(N.SIGNAL_ES.values()) | set(N.TRANSMISSION_ES.values()) | set(N.ROLE_ES.values())
    phases = set(N.PHASE_ES.values())
    flags = ({"fase " + p for p in phases} | set(N.REPO_DEPENDENCE_ES.values())
             | {"FISCAL_DIVERGENTE", "TRANSMISION_DIVERGENTE"})  # códigos que annotate_flags copia tal cual
    return {"state": states, "level": levels | signals, "flags": flags}


def _finite_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _check_data_dependent(path, root):
    """None si el campo dependiente del dato cumple (existe, no vacío, vocabulario); si no, el motivo."""
    leaf = re.sub(r"\[\d+\]$", "", path.rsplit("/", 1)[-1])
    V = _vocab()
    try:
        cur = _get_in(root, path)
    except (KeyError, IndexError, TypeError, OSError):
        if path == "data/aud/fiscal.json/derived/tib_settled/level_es":  # t566u: puede estar retenida
            q = json.load(open(os.path.join(root, "data", "aud", "quality.json"), encoding="utf-8"))
            if (any((r["bloque"], r["clave"]) == ("fiscal", "tib_settled") for r in q.get("retenidas", []))
                    or any((r["block"], r["key"]) == ("fiscal", "tib_settled") for r in q.get("withheld", []))):
                return None
        return "ausente"
    if path == "data/aud/central_bank.json/history/rows/omo_share_of_es":  # t566u: serie numérica alineada con las fechas
        history = _get_in(root, "data/aud/central_bank.json/history")
        if isinstance(cur, list) and len(cur) == len(history["dates"]) > 0:
            return None
        return "serie no alineada con history.dates"
    if cur is None:
        # t593u · excepción 1 (comunicada a Sander): alertas de datos sin nivel: level_es = null solo si el propio level es null (lo escribe annotate_obj)
        parent = _get_in(root, path.rsplit("/", 1)[0])
        if leaf == "level_es" and isinstance(parent, dict) and "level" in parent and parent["level"] is None:
            return None
        return "vacío (null)"
    if isinstance(cur, str):
        if not cur.strip():
            return "vacío"
        if leaf == "detail_es" or leaf == "message_es":
            return None  # texto con cifras: basta con que exista y no esté vacío
        allowed = V["state"] if leaf == "label_es" else V["level"]
        return None if cur in allowed else "fuera del vocabulario «%s»" % cur[:60]
    if isinstance(cur, dict):
        if not cur:
            # t593u · excepción 2 (comunicada a Sander): alerta sin umbrales: threshold_es = {} solo si el propio threshold es {} (alertas informativas)
            parent = _get_in(root, path.rsplit("/", 1)[0])
            if leaf == "threshold_es" and isinstance(parent, dict) and parent.get("threshold") == {}:
                return None
            return "vacío"
        bad = [k for k, v in cur.items() if not _finite_number(v)]
        return "umbral no numérico %s" % bad if bad else None
    if isinstance(cur, list):
        if not cur:
            return "vacío"
        bad = [x for x in cur if not (isinstance(x, str) and x.strip() and x in V["flags"])]
        return "fuera del vocabulario %s" % bad[:3] if bad else None
    return "tipo inesperado %s" % type(cur).__name__


def _es_paths(root):
    """Todas las rutas *_es actuales de data/cad y data/aud (mismo recorrido que tools/t554u_es_fixture.py)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import t554u_es_fixture as F
    return F.build(root)


def check_section3(root=ROOT, fixture=None):
    """§3 · estáticos: igualdad exacta con el fixture · dependientes del dato: existen, no vacíos, vocabulario permitido."""
    raw = fixture if fixture is not None else json.load(gzip.open(FIX, "rt", encoding="utf-8"))
    # t593u: el fixture tiene dos partes: «static» (ruta → valor, igualdad exacta) y «data_dependent_paths» (solo rutas esperadas)
    es = raw["static"]
    expected_dep = list(raw["data_dependent_paths"])
    bad, n_static = [], 0
    for p, v in es.items():
        if isinstance(v, dict) and "value" in v:  # t554u: una entrada de métrica cuya clave acaba en _es (omo_share_of_es) no es una etiqueta
            continue
        if is_data_dependent(p):  # t593u: el fixture ya no los trae; si alguno quedara, no se compara exacto
            continue
        n_static += 1
        try:
            if not _matches_es_field_in(root, p, v):
                bad.append(p)
        except (KeyError, IndexError, TypeError, OSError):
            bad.append(p)
    fails = []
    if bad:
        fails.append("%d campos *_es estáticos de main perdidos o cambiados: %s" % (len(bad), bad[:5]))
    current = _es_paths(root)
    dep = sorted(p for p in current if is_data_dependent(p))
    dep_bad = []
    # t593u: los dependientes del dato «deben existir»: cada ruta esperada (guardada en el fixture, solo rutas) tiene que estar.
    # Única ausencia legítima vista en los refrescos desde el fixture t554u: tib_settled retenida (t566u), que se acepta si está retenida.
    for p in expected_dep:
        if p not in current and _check_data_dependent(p, root) is not None:
            dep_bad.append("%s: ruta dependiente esperada ausente" % p)
    for p in dep:
        why = _check_data_dependent(p, root)
        if why:
            dep_bad.append("%s: %s" % (p, why))
    # los dependientes del dato que la orden nombra deben seguir existiendo en los datos publicados
    for name, rx in DATA_DEPENDENT_ES:
        if name in ("signals/label_es", "regimes/*/label_es", "threshold_es") and not any(rx.search(p) for p in dep):
            dep_bad.append("%s: ningún campo" % name)
    if dep_bad:
        fails.append("%d campos *_es dependientes del dato ausentes, vacíos o fuera del vocabulario: %s" % (len(dep_bad), dep_bad[:5]))
    return fails, n_static, len(expected_dep)


# t566u · estos cuatro campos AUD siguen al refresco: se comprueban las fechas
# y la estructura de la serie, los códigos de umbral y la traducción del nivel.
_AUD_THRESHOLDS = {
    "data/aud/central_bank.json/signals/alerts[3]/threshold_es":
        ("omo_share_of_es", {"WATCH", "STRESS"}),
    "data/aud/rates.json/signals/alerts[2]/threshold_es":
        ("bbsw_minus_target_bps", {"WATCH", "STRESS", "CRISIS"}),
}


def _matches_es_field(path, reference):
    return _matches_es_field_in(ROOT, path, reference)


def _matches_es_field_in(root, path, reference):
    if path == "data/aud/central_bank.json/history/rows/omo_share_of_es":
        history = _get_in(root, "data/aud/central_bank.json/history")
        row = history["rows"]["omo_share_of_es"]
        return isinstance(row, list) and len(row) == len(history["dates"]) > 0
    if path in _AUD_THRESHOLDS:
        metric, codes = _AUD_THRESHOLDS[path]
        alerts = _get_in(root, path.split("alerts[", 1)[0] + "alerts")
        alert = next((a for a in alerts if a.get("metric") == metric), {})
        return (isinstance(alert.get("threshold"), dict)
                and set(alert["threshold"]) == codes
                and isinstance(alert.get("threshold_es"), dict)
                and alert["threshold_es"].keys() == reference.keys())
    if path == "data/aud/fiscal.json/derived/tib_settled/level_es":
        entries = _get_in(root, "data/aud/fiscal.json/derived")
        if "tib_settled" in entries:
            entry = entries["tib_settled"]
            level = entry["level"]
            label, missing = N.translate_level(level)
            return not missing and entry["level_es"] == label
        q = json.load(open(os.path.join(root, "data", "aud", "quality.json"), encoding="utf-8"))
        return (any((r["bloque"], r["clave"]) == ("fiscal", "tib_settled") for r in q.get("retenidas", []))
                or any((r["block"], r["key"]) == ("fiscal", "tib_settled") for r in q.get("withheld", [])))
    return _strip_en(_get_in(root, path)) == reference


def main() -> int:
    fails = []
    # 1 · paridad
    if set(N.GEN_ES) != set(N.GEN_EN):
        fails.append("GEN_ES/GEN_EN sin paridad: solo ES %s · solo EN %s" % (sorted(set(N.GEN_ES) - set(N.GEN_EN)), sorted(set(N.GEN_EN) - set(N.GEN_ES))))
    for name, es, en in N.PAIRS_ES_EN:
        if set(es) != set(en):
            fails.append("tabla %s ES/EN sin paridad: %s" % (name, sorted(set(es) ^ set(en))))
    # 2 · código sin traducción → sale tal cual y falla
    code = "T548U_CODIGO_SIN_TRADUCCION"
    en, miss = N.translate_regime(code, "en")
    if not miss or en != code:
        fails.append("translate_regime no marca un código sin traducción (%s, %s)" % (en, miss))
    tmp = tempfile.mkdtemp()
    try:
        d = os.path.join(tmp, "data", "aud")
        os.makedirs(d)
        json.dump({"regime": code, "series": {"x": {"label": "saldo de prueba sin inglés"}}}, open(os.path.join(d, "regime.json"), "w"))
        miss = N.annotate_en_data_dir(d, "aud", cfg={}, root=tmp, jefe={})
        if not any(code in m for m in miss) or not any("saldo de prueba" in m for m in miss):
            fails.append("annotate_en_data_dir no lista el código ni el texto sin inglés: %s" % miss)
        # 4b · una pasada nueva sobre una copia de los datos reales no encuentra faltantes
        for ccy in ("aud", "cad"):
            dst = os.path.join(tmp, "real", ccy)
            shutil.copytree(os.path.join(ROOT, "data", ccy), dst)
            m = N.annotate_en_data_dir(dst, ccy, root=ROOT)
            if m:
                fails.append("%s: textos sin inglés: %s" % (ccy, m[:5]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # 3 · *_es de main presentes y sin cambios (t593u: estáticos exactos; dependientes del dato: existen, no vacíos, vocabulario)
    f3, n_static, n_dep = check_section3()
    fails.extend(f3)
    # 4a · quality.json sin faltantes
    for ccy in ("aud", "cad"):
        q = json.load(open(os.path.join(ROOT, "data", ccy, "quality.json"), encoding="utf-8"))
        if q.get("labels_en_missing"):
            fails.append("%s: quality.labels_en_missing = %s" % (ccy, q["labels_en_missing"][:5]))
    for f in fails:
        print("FAIL", f)
    print("tests_t548u_en: %d fallos (§3: %d *_es estáticos exactos · %d dependientes del dato)" % (len(fails), n_static, n_dep))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
