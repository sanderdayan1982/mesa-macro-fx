"""t548u · orden expresa de Sander 6-dic-2026 (t547u/t548u): el panel del CAD y del AUD pinta solo *_en.
1 · Paridad: cada clave de GEN_ES tiene su clave en GEN_EN y al revés (y lo mismo en cada tabla compañera ES/EN).
2 · Un código sin traducción sale tal cual y queda en la lista de faltantes (el test falla si no se detecta).
3 · Los JSON del CAD y del AUD siguen teniendo todos los *_es de main 42251399, con el mismo valor (los leen los bots especialistas), salvo los cuatro campos dinámicos documentados en t566u.
    t554u: fixture regenerado desde main f7a5334b con tools/t554u_es_fixture.py; las entradas de métrica (dict con value) no cuentan.
4 · labels_en_missing vacío: quality.json no lista faltantes y una pasada nueva del anotador inglés sobre una copia no encuentra ninguno."""
from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import narrative as N  # noqa: E402

FIX = os.path.join(ROOT, "ingest", "fixtures", "t548u_identity", "es_fields_main.json.gz")


def _get(path):
    fn, _, rest = path.partition("/")
    while "/" in rest and not fn.endswith(".json"):
        a, _, rest = rest.partition("/")
        fn += "/" + a
    o = json.load(open(os.path.join(ROOT, fn), encoding="utf-8"))
    import re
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


# t566u · estos cuatro campos AUD siguen al refresco: se comprueban las fechas
# y la estructura de la serie, los códigos de umbral y la traducción del nivel.
_AUD_THRESHOLDS = {
    "data/aud/central_bank.json/signals/alerts[3]/threshold_es":
        ("omo_share_of_es", {"WATCH", "STRESS"}),
    "data/aud/rates.json/signals/alerts[2]/threshold_es":
        ("bbsw_minus_target_bps", {"WATCH", "STRESS", "CRISIS"}),
}


def _matches_es_field(path, reference):
    if path == "data/aud/central_bank.json/history/rows/omo_share_of_es":
        history = _get("data/aud/central_bank.json/history")
        row = history["rows"]["omo_share_of_es"]
        return isinstance(row, list) and len(row) == len(history["dates"]) > 0
    if path in _AUD_THRESHOLDS:
        metric, codes = _AUD_THRESHOLDS[path]
        alerts = _get(path.split("alerts[", 1)[0] + "alerts")
        alert = next((a for a in alerts if a.get("metric") == metric), {})
        return (isinstance(alert.get("threshold"), dict)
                and set(alert["threshold"]) == codes
                and isinstance(alert.get("threshold_es"), dict)
                and alert["threshold_es"].keys() == reference.keys())
    if path == "data/aud/fiscal.json/derived/tib_settled/level_es":
        entries = _get("data/aud/fiscal.json/derived")
        if "tib_settled" in entries:
            entry = entries["tib_settled"]
            level = entry["level"]
            label, missing = N.translate_level(level)
            return not missing and entry["level_es"] == label
        q = json.load(open(os.path.join(ROOT, "data", "aud", "quality.json"), encoding="utf-8"))
        return (any((r["bloque"], r["clave"]) == ("fiscal", "tib_settled") for r in q.get("retenidas", []))
                or any((r["block"], r["key"]) == ("fiscal", "tib_settled") for r in q.get("withheld", [])))
    return _strip_en(_get(path)) == reference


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
    # 3 · *_es de main presentes y sin cambios
    es = json.load(gzip.open(FIX, "rt", encoding="utf-8"))
    bad = []
    for p, v in es.items():
        if isinstance(v, dict) and "value" in v:  # t554u: una entrada de métrica cuya clave acaba en _es (omo_share_of_es) no es una etiqueta
            continue
        try:
            if not _matches_es_field(p, v):
                bad.append(p)
        except (KeyError, IndexError, TypeError, OSError):
            bad.append(p)
    if bad:
        fails.append("%d campos *_es de main perdidos o cambiados: %s" % (len(bad), bad[:5]))
    # 4a · quality.json sin faltantes
    for ccy in ("aud", "cad"):
        q = json.load(open(os.path.join(ROOT, "data", ccy, "quality.json"), encoding="utf-8"))
        if q.get("labels_en_missing"):
            fails.append("%s: quality.labels_en_missing = %s" % (ccy, q["labels_en_missing"][:5]))
    for f in fails:
        print("FAIL", f)
    print("tests_t548u_en: %d fallos (%d *_es de main comprobados)" % (len(fails), len(es)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
