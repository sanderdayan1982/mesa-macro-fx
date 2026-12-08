"""t563u (orden de Sander, 6-dic-2026) · barrera de publicación de los refrescos (todas las monedas), antes del commit de datos.
Comprueba los JSON generados en data/<ccy>/ (no el navegador: ver «por qué» abajo):
  1) 0 «label_en missing»: toda entrada de serie (series / derived / series_v04 …, con label) lleva label_en, en las monedas con panel
     en inglés (las que anota ingest/run.py: cad, aud, nzd); y ningún texto «[label_en missing]» / «_en missing» en ninguna moneda;
  2) 0 «undefined» / «NaN» como texto en cualquier campo;
  3) 0 español en los campos *_en (ingest/texts_en.looks_spanish), en todas las monedas.
  4) los motivos y las etiquetas en inglés de withheld y retenidas están presentes en quality.json.
Si falla: sale con 1 y escribe la incidencia en logs/<ccy>/refresh_gate.json (el workflow no publica ese refresco: restaura el último
data/<ccy> bueno, guarda la incidencia y marca el run en rojo). Por qué JSON y no el test de panel con navegador: el navegador
(playwright + chromium) añade minutos y una dependencia frágil a cada refresco de las 8 monedas (varias veces al día), y 5 de las 8
monedas no tienen panel de 7 pestañas con test; el panel pinta exactamente estos campos, así que el chequeo de JSON cubre la causa.
t590u (orden de Sander, 7-dic-2026): el CAD de las 21:30Z del 7-dic pasó la barrera con equivalence_note_en y detail_en ausentes porque
la barrera solo exigía label_en en las entradas de serie y el español dentro de los *_en que existen (un gemelo vacío o ausente no se veía),
y no leía quality.labels_en_missing, donde el anotador ya había listado los tres textos. Desde t590u, además:
  5) quality.json con labels_en_missing / labels_es_missing no vacíos no pasa;
  6) un campo de texto X con gemelo X_en vacío no pasa (8 monedas); en las monedas con panel en inglés, un X de narrative.FREE_KEYS_EN
     en español sin X_en (ausente) tampoco pasa (equivalence_note_en incluido);
  7) pase nuevo del anotador inglés sobre una copia (= tests_t548u_en §4b) sin faltantes, e idempotente (= tests_t537u_idempotencia);
  8) con --run-tests, ejecuta antes de publicar los mismos tests que fallaron en main: el test de panel con navegador de la moneda
     (cad t531u, aud t536u, nzd t557u, chf t569u, jpy t581u) y, en las monedas que cubren (cad, aud), tests_t537u_idempotencia y tests_t548u_en.
Uso: python tools/t563u_refresh_gate.py --ccy nzd [--data-dir data/nzd] [--no-log] [--run-tests]"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import texts_en as TE  # noqa: E402
from ingest import narrative as N  # noqa: E402

EN_PANELS = ("cad", "aud", "nzd", "chf", "jpy", "gbp")   # monedas cuya anotación inglesa está activa (ingest/run.py)
SKIP_FILES = ("news.json", "oplog.json", "notify_state.json", "revisions.json")
ENTRY_SECTIONS = ("series", "derived", "series_v04")
MISSING_RX = re.compile(r"_en missing|LABEL_EN MISSING", re.I)
UNDEF_RX = re.compile(r"\b(undefined|NaN)\b")
QUOTE_URL_RX = re.compile(r"«[^»]*»|https?://\S+")   # igual que los tests de panel: las citas literales y las URL no cuentan


def _es(v: str) -> bool:
    return TE.looks_spanish(QUOTE_URL_RX.sub(" ", v))


def check_dir(data_dir: str, ccy: str) -> list:
    fails = []
    for fn in sorted(os.listdir(data_dir)) if os.path.isdir(data_dir) else []:
        if not fn.endswith(".json") or fn in SKIP_FILES:
            continue
        try:
            obj = json.load(open(os.path.join(data_dir, fn), encoding="utf-8"))
        except Exception as e:
            fails.append("%s: JSON ilegible (%s)" % (fn, e))
            continue
        if ccy in EN_PANELS and isinstance(obj, dict):
            for sec in ENTRY_SECTIONS:
                for k, e in (obj.get(sec) or {}).items() if isinstance(obj.get(sec), dict) else []:
                    if isinstance(e, dict) and isinstance(e.get("label"), str) and e["label"] and not (isinstance(e.get("label_en"), str) and e["label_en"]):
                        fails.append("%s %s.%s: label_en missing («%s»)" % (fn, sec, k, e["label"][:80]))

        if fn == "quality.json" and isinstance(obj, dict):
            # t590u: el anotador lista aquí lo que no tiene traducción; una lista no vacía no se publica
            for lk in ("labels_en_missing", "labels_es_missing"):
                for x in (obj.get(lk) or [])[:20]:
                    fails.append("%s %s: «%s»" % (fn, lk, str(x)[:120]))
            required = {
                "withheld": ("cause_en", "label_en"),
                "retenidas": ("causa_en", "serie_en", "capa_en"),
            }
            for section, fields in required.items():
                for i, row in enumerate(obj.get(section) or []):
                    for field in fields:
                        value = row.get(field) if isinstance(row, dict) else None
                        if not isinstance(value, str) or not value.strip():
                            fails.append("%s %s[%d]: %s missing" % (fn, section, i, field))

        if ccy in NARRATIVE_EN and fn not in ("agent.json",):
            fails.extend("%s %s" % (fn, x) for x in absent_twins(obj))

        def walk(o, p):
            if isinstance(o, dict):
                for k, v in o.items():
                    q = "%s.%s" % (p, k) if p else k
                    if isinstance(v, str):
                        if not k.endswith("_en") and v.strip() and (k + "_en") in o and not (isinstance(o[k + "_en"], str) and o[k + "_en"].strip()) \
                                and not isinstance(o[k + "_en"], (dict, list)):
                            fails.append("%s %s_en: vacío (texto «%s»)" % (fn, q, v[:80]))   # t590u: gemelo inglés vacío, 8 monedas
                        if MISSING_RX.search(v):
                            fails.append("%s %s: «%s»" % (fn, q, v[:80]))
                        if UNDEF_RX.search(v):
                            fails.append("%s %s: «undefined/NaN» en «%s»" % (fn, q, v[:80]))
                        if k.endswith("_en") and _es(v):
                            fails.append("%s %s: español en campo _en «%s»" % (fn, q, v[:100]))
                    elif isinstance(v, list) and k.endswith("_en"):
                        for i, x in enumerate(v):
                            if isinstance(x, str) and _es(x):
                                fails.append("%s %s[%d]: español en campo _en «%s»" % (fn, q, i, x[:100]))
                    if isinstance(v, (dict, list)):
                        walk(v, q)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, "%s[%d]" % (p, i))
        walk(obj, "")
    return fails


NARRATIVE_EN = ("cad", "aud", "nzd")   # t590u: monedas cuyo inglés escribe narrative.annotate_en_data_dir (ingest/run.py)


def absent_twins(o, path="") -> list:
    """t590u: mismo recorrido que narrative.annotate_free_en: un texto en español de FREE_KEYS_EN sin su X_en no se publica
    (así faltó equivalence_note_en en el CAD de las 21:30Z del 7-dic)."""
    out = []
    if isinstance(o, list):
        for i, x in enumerate(o):
            out += absent_twins(x, "%s[%d]" % (path, i))
        return out
    if not isinstance(o, dict):
        return out
    for k, v in o.items():
        if k in N._SKIP_FREE or N._twin(k, o) or k.endswith("_en"):
            continue
        q = "%s.%s" % (path, k) if path else k
        if k in N.FREE_KEYS_EN and (k + "_en") not in o:
            vals = [v] if isinstance(v, str) else v if isinstance(v, list) and all(isinstance(x, str) for x in v) else []
            if any(isinstance(x, str) and x and _es(x) for x in vals):
                out.append("%s_en missing (texto «%s»)" % (q, str(v)[:80]))
            if vals or isinstance(v, str):
                continue
        if isinstance(v, (dict, list)):
            out += absent_twins(v, q)
    return out


def annotation_pass(data_dir: str, ccy: str) -> list:
    """t590u: lo mismo que tests_t548u_en §4b y tests_t537u_idempotencia, para cualquier moneda con panel en inglés:
    una pasada nueva del anotador inglés sobre una copia no encuentra faltantes y una segunda pasada no cambia nada."""
    if ccy not in NARRATIVE_EN or not os.path.isdir(data_dir):
        return []
    fails = []
    tmp = tempfile.mkdtemp(prefix="t590u_gate_")
    try:
        d1, d2 = os.path.join(tmp, "uno", ccy), os.path.join(tmp, "dos", ccy)
        shutil.copytree(data_dir, d1)
        m1 = N.annotate_en_data_dir(d1, ccy, root=ROOT)
        for x in (m1 or [])[:20]:
            fails.append("pase del anotador inglés: sin inglés «%s»" % str(x)[:120])
        shutil.copytree(d1, d2)
        m2 = N.annotate_en_data_dir(d2, ccy, root=ROOT)
        if m1 != m2:
            fails.append("anotador inglés no idempotente: la lista de faltantes cambia al anotar dos veces")
        import filecmp
        for fn in sorted(os.listdir(d1)):
            if fn.endswith(".json") and not filecmp.cmp(os.path.join(d1, fn), os.path.join(d2, fn), shallow=False):
                fails.append("anotador inglés no idempotente: anotar dos veces cambia %s" % fn)
    except Exception as e:  # un anotador que revienta tampoco publica
        fails.append("pase del anotador inglés: error %s" % e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return fails


# t590u: los tests que fallaron en main tras el CAD de las 21:30Z del 7-dic, por moneda (los dos comunes cubren cad y aud)
PANEL_TESTS = {"cad": "tests_cad_t531u_panel", "aud": "tests_aud_t536u_panel", "nzd": "tests_nzd_t557u_panel",
               "chf": "tests_chf_t569u_panel", "jpy": "tests_jpy_t581u_panel", "gbp": "tests_gbp_t597u_panel"}
COMMON_TESTS = {"tests_t537u_idempotencia": ("cad", "aud"), "tests_t548u_en": ("cad", "aud")}


def tests_for(ccy: str) -> list:
    out = [PANEL_TESTS[ccy]] if ccy in PANEL_TESTS else []
    return out + [t for t, ccys in COMMON_TESTS.items() if ccy in ccys]


def run_tests(ccy: str) -> list:
    fails = []
    env = dict(os.environ, T531U_REQUIRE_BROWSER="1")
    for m in tests_for(ccy):
        try:
            r = subprocess.run([sys.executable, "-m", "ingest.%s" % m], cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
            rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired:
            rc, out = 124, "timeout"
        print("GATE TEST %s %d" % (m, rc))
        if rc != 0:
            lines = [x for x in out.splitlines() if x.startswith("FAIL")] or out.splitlines()[-3:]
            fails.append("test %s rc=%d: %s" % (m, rc, " | ".join(lines)[:300]))
    return fails


def log_incident(ccy: str, fails: list) -> str:
    d = os.path.join(ROOT, "logs", ccy)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "refresh_gate.json")
    try:
        cur = json.load(open(p, encoding="utf-8"))
    except Exception:
        cur = {"order": "t563u", "incidents": []}
    cur["incidents"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ccy": ccy,
                             "run": os.environ.get("GITHUB_RUN_ID"), "published": False, "kept": "last good data/%s" % ccy,
                             "n_fails": len(fails), "fails": fails[:50]})
    cur["incidents"] = cur["incidents"][-50:]
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cur, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", required=True)
    ap.add_argument("--data-dir")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--run-tests", action="store_true", help="t590u: ejecuta además los tests de panel / t537u / t548u de la moneda")
    a = ap.parse_args()
    ccy = a.ccy.lower()
    data_dir = a.data_dir or os.path.join(ROOT, "data", ccy)
    fails = check_dir(data_dir, ccy)
    fails += annotation_pass(data_dir, ccy)
    if a.run_tests:
        fails += run_tests(ccy)
    for x in fails[:40]:
        print("GATE FAIL", x)
    if fails and not a.no_log:
        log_incident(ccy, fails)
    print("t563u refresh gate %s: %s (%d fallos)" % (ccy, "PASS" if not fails else "FAIL", len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
