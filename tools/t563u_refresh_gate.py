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
Uso: python tools/t563u_refresh_gate.py --ccy nzd [--data-dir data/nzd] [--no-log]"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import texts_en as TE  # noqa: E402

EN_PANELS = ("cad", "aud", "nzd", "chf", "jpy")   # monedas cuya anotación inglesa está activa (ingest/run.py)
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

        def walk(o, p):
            if isinstance(o, dict):
                for k, v in o.items():
                    q = "%s.%s" % (p, k) if p else k
                    if isinstance(v, str):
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
    a = ap.parse_args()
    ccy = a.ccy.lower()
    fails = check_dir(a.data_dir or os.path.join(ROOT, "data", ccy), ccy)
    for x in fails[:40]:
        print("GATE FAIL", x)
    if fails and not a.no_log:
        log_incident(ccy, fails)
    print("t563u refresh gate %s: %s (%d fallos)" % (ccy, "PASS" if not fails else "FAIL", len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
