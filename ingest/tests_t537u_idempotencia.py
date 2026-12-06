"""t537u · orden expresa de Sander 6-dic-2026: traducir o anotar dos veces el mismo texto o JSON da lo mismo que hacerlo una vez.
Cubre es_text del AUD, _message_es y detail_es_from_note del anotador común, y annotate_data_dir (AUD) / annotate_cad_data_dir (CAD)
sobre copias de data/aud y data/cad. Origen: el fallo de t526u dejó «saldos saldos saldos ES» al traducir de nuevo un texto ya traducido."""
from __future__ import annotations

import filecmp
import os
import shutil
import tempfile

from . import narrative as N
from . import blocks_aud_t526u as BA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXTOS = [
    "ES SAFE (above demand range) · ΔES d/d -5979.0 · BS liq BAND_LOW · OMO/ES 0.2574 · SF+25 0.0",
    "ES WATCH (inside demand range) · BS liq BAND_HIGH · NEUTRAL",
    "ES STRESS (below demand range) · phase REPOSICION",
    "saldos ES NORMAL (por encima del rango de demanda) · liquidez del balance banda baja",
    "NetLiq GREEN · reserves SAFE (in range) · phase QT",
]


def _same_dirs(a, b):
    bad = []
    for fn in sorted(os.listdir(a)):
        if fn.endswith(".json") and not filecmp.cmp(os.path.join(a, fn), os.path.join(b, fn), shallow=False):
            bad.append(fn)
    return bad


def main() -> int:
    fails = []
    for t in TEXTOS:
        for nombre, fn in (("AUD es_text", BA.es_text), ("_message_es", lambda x: N._message_es(x, False)),
                           ("_message_es(funding)", lambda x: N._message_es(x, True)), ("detail_es_from_note", N.detail_es_from_note)):
            uno = fn(t)
            dos = fn(uno)
            if uno != dos:
                fails.append("%s no es idempotente: «%s» → «%s»" % (nombre, uno, dos))
    # sondas: la reparación determinista junta la repetición y no toca otras
    if N.repair_repeats("saldos saldos saldos ES NORMAL") != "saldos ES NORMAL" or N.repair_repeats("1938.0 1938.0") != "1938.0 1938.0":
        fails.append("repair_repeats no hace lo que dice (solo la clase (a))")
    for ccy, fn in (("aud", N.annotate_data_dir), ("cad", N.annotate_cad_data_dir)):
        tmp = tempfile.mkdtemp(prefix="idem_")
        try:
            d1, d2 = os.path.join(tmp, "uno"), os.path.join(tmp, "dos")
            shutil.copytree(os.path.join(ROOT, "data", ccy), d1)
            m1 = fn(d1)
            shutil.copytree(d1, d2)
            m2 = fn(d2)
            if m1 != m2:
                fails.append("%s: la lista de faltantes cambia al anotar dos veces" % ccy)
            for f in _same_dirs(d1, d2):
                fails.append("%s: anotar dos veces cambia %s" % (ccy, f))
            if ccy == "cad":  # el CAD publicado ya está anotado: anotar de nuevo no cambia nada
                for f in _same_dirs(os.path.join(ROOT, "data", "cad"), d1):
                    fails.append("cad: anotar data/cad publicado cambia %s" % f)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    for x in fails:
        print("FAIL", x)
    print("tests_t537u_idempotencia: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
