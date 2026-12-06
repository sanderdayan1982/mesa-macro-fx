"""t537u · orden expresa de Sander 6-dic-2026: falla si algún JSON de data/aud o data/cad contiene una palabra repetida seguida
(expresión general \\b(\\w+)(\\s+\\1\\b)+, Unicode, sensible a mayúsculas) en cualquier campo de texto.
Lista blanca de clase (b) (repeticiones legítimas de la fuente o cifras): VACÍA. En el escaneo de t537u la única repetición
encontrada era «saldos saldos saldos» (clase a, generada por el traductor). Si aparece una legítima, se añade aquí con su motivo."""
from __future__ import annotations

import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RX = re.compile(r"\b(\w+)(\s+\1\b)+")
LISTA_BLANCA: dict = {}  # patrón → motivo (clase b); vacía a propósito


def _walk(o, path, out):
    if isinstance(o, dict):
        for k, v in o.items():
            _walk(v, path + "." + k, out)
    elif isinstance(o, list):
        for x in o:
            _walk(x, path + "[]", out)
    elif isinstance(o, str):
        for m in RX.finditer(o):
            if m.group(0) not in LISTA_BLANCA:
                out.append((path, m.group(0), o[max(0, m.start() - 20):m.end() + 20]))


def main() -> int:
    fails = []
    # sonda: el escáner detecta la repetición y no se queja de textos normales
    sonda = []
    _walk({"a": "saldos saldos ES"}, "x", sonda)
    ok = []
    _walk({"a": "saldos ES NORMAL 1938.0 · 1938.0"}, "x", ok)
    if not sonda or ok:
        fails.append("el escáner de palabras repetidas no distingue una repetición de un texto normal")
    n = 0
    for ccy in ("aud", "cad"):
        for fp in sorted(glob.glob(os.path.join(ROOT, "data", ccy, "*.json"))):
            try:
                o = json.load(open(fp, encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            n += 1
            found = []
            _walk(o, "", found)
            for path, pat, ctx in found:
                fails.append("data/%s/%s%s: «%s» repetido en «…%s…»" % (ccy, os.path.basename(fp), path, pat, ctx))
    for x in fails[:30]:
        print("FAIL", x)
    print("tests_t537u_duplicados: %d fallos (%d JSON de data/aud y data/cad)" % (len(fails), n))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
