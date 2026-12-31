"""t548u · orden expresa de Sander 6-dic-2026: como t547u toca código común (narrative.py, gate.py, liquidity_reporter.py), la salida de las otras
6 divisas (USD, EUR, GBP, JPY, CHF, NZD) debe quedar idéntica byte a byte a main, y la narrativa española del CAD y del AUD tampoco cambia.

Entradas y salida de referencia congeladas desde main 42251399 con tools/t548u_identity_fixture.py (ingest/fixtures/t548u_identity):
  · agent.json construido (narrative.build + gate.check) y boletín de liquidez de las 8 divisas;
  · CAD y AUD: además los JSON anotados en español (todos los *_es) y la lista de códigos sin traducción.
Determinista: no hay red ni reloj; se ejecuta en tools/smoke.sh."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import t548u_identity_fixture as FX  # noqa: E402

FIX = os.path.join(ROOT, "ingest", "fixtures", "t548u_identity")


def main() -> int:
    inputs = FX.read_gz(os.path.join(FIX, "inputs.json.gz"))
    # golden de main 42251399 generado con el mismo Python menor: desde 3.12, sum() de floats compensa el redondeo y cambia el último
    # dígito de algunas sumas (p. ej. 55.486927 vs 55.486926999999994) con el MISMO código; se compara código contra código, no versiones.
    gp = os.path.join(FIX, "golden_main_py%d%d.json.gz" % sys.version_info[:2])
    if not os.path.exists(gp):
        print("FAIL no hay golden de main para Python %d.%d (generarlo con tools/t548u_identity_fixture.py --code-root <main>)" % sys.version_info[:2])
        return 1
    # copia actualizada en t565u por orden de Claude/Sander: boletín alineado con el régimen
    # copia actualizada en t572u por orden de Sander: SAFE → NORMAL en el F6 en español
    # copia actualizada 2026-12-22: el boletín AUD lee net_issuance_private_5d (antes net_issuance_5d → sin dato)
    golden = FX.read_gz(gp)
    got = FX.compute(inputs)
    fails = []
    if set(got) != set(golden):
        fails.append("claves distintas: faltan %s · sobran %s" % (sorted(set(golden) - set(got)), sorted(set(got) - set(golden))))
    for k in sorted(golden):
        if k in got and got[k] != golden[k]:
            a, b = golden[k], got[k]
            i = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
            fails.append("%s difiere de main en el byte %d: main …%r… · rama …%r…" % (k, i, a[max(0, i - 60):i + 60], b[max(0, i - 60):i + 60]))
    others = sorted({k.split("/")[0] for k in golden} - {"cad", "aud"})
    for x in fails:
        print("FAIL", x)
    print("t548u identidad byte a byte: %d salidas (%s + CAD/AUD español) · %s" % (len(golden), ", ".join(c.upper() for c in others), "OK" if not fails else "%d FALLOS" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
