"""t677u · orden de Sander 13-dic-2026 (puntos 1 y 3: «golden de cada boletín actualizado»): actualiza SOLO las salidas
<ccy>/liquidity_bulletin.json del golden t548u (ingest/fixtures/t548u_identity/golden_main_py<XY>.json.gz) con el código de la rama,
sobre las mismas entradas congeladas. Si cualquier otra salida (agent.json, anotados CAD/AUD, etc.) difiere, para sin escribir nada.

Uso: python tools/t677u_update_bulletin_golden.py   (una vez por versión menor de Python con golden: 3.11 y 3.13)"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import t548u_identity_fixture as FX  # noqa: E402

FIX = os.path.join(ROOT, "ingest", "fixtures", "t548u_identity")


def main() -> int:
    gp = os.path.join(FIX, "golden_main_py%d%d.json.gz" % sys.version_info[:2])
    golden = FX.read_gz(gp)
    got = FX.compute(FX.read_gz(os.path.join(FIX, "inputs.json.gz")))
    if set(got) != set(golden):
        print("STOP claves distintas")
        return 1
    diff = sorted(k for k in golden if got[k] != golden[k])
    other = [k for k in diff if not k.endswith("/liquidity_bulletin.json")]
    if other:
        print("STOP difieren salidas que no son el boletín: %s" % other)
        return 1
    for k in diff:
        golden[k] = got[k]
    FX.write_gz(gp, golden)
    print("%s: %d boletines actualizados (%s); resto idéntico" % (os.path.basename(gp), len(diff), ", ".join(diff)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
