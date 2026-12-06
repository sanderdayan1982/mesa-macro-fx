"""t548u · orden expresa de Sander 6-dic-2026: prueba de identidad byte a byte del código común (narrative.py, gate.py, liquidity_reporter.py).

Congela las entradas de main (data/<ccy>/*.json de las 8 divisas + data/mesa/jefe.json) y la salida que el código de main produce con ellas:
  · USD, EUR, GBP, JPY, CHF, NZD: agent.json completo (narrative.build + gate.check) y el boletín de liquidez (liquidity_reporter);
  · CAD y AUD: lo mismo (la narrativa española) y los 7 JSON + el resto anotados en español (annotate_cad_data_dir / annotate_data_dir).
El test ingest/tests_t548u_identity.py recalcula todo con el código de la rama sobre las mismas entradas y compara bytes.

Uso (una vez, con el código de main):  python tools/t548u_identity_fixture.py --code-root <árbol de main> --data-root <árbol de main> --out ingest/fixtures/t548u_identity
"""
from __future__ import annotations

import argparse
import gzip
import importlib
import json
import os
import shutil
import sys
import tempfile

CCYS = ["usd", "eur", "gbp", "jpy", "chf", "nzd", "cad", "aud"]
OTHERS = ["usd", "eur", "gbp", "jpy", "chf", "nzd"]
SKIP_FILES = {"news.json", "oplog.json", "notify_state.json"}


def _dump(o) -> str:
    return json.dumps(o, indent=1, ensure_ascii=False) + "\n"


def pack_inputs(data_root: str) -> dict:
    """{"<ccy>/<file>.json": text} for the 8 currencies + mesa/jefe.json (texts as committed)."""
    out = {}
    for c in CCYS:
        d = os.path.join(data_root, "data", c)
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json") and fn not in SKIP_FILES:
                out["%s/%s" % (c, fn)] = open(os.path.join(d, fn), encoding="utf-8").read()
    out["mesa/jefe.json"] = open(os.path.join(data_root, "data", "mesa", "jefe.json"), encoding="utf-8").read()
    return out


def unpack(inputs: dict, root: str) -> None:
    for k, txt in inputs.items():
        p = os.path.join(root, "data", k)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt)


def compute(inputs: dict) -> dict:
    """Run the CURRENT `ingest` package (whatever is first on sys.path) on the frozen inputs. Returns {key: text}."""
    N = importlib.import_module("ingest.narrative")
    G = importlib.import_module("ingest.gate")
    LR = importlib.import_module("ingest.liquidity_reporter")
    res = {}
    tmp = tempfile.mkdtemp(prefix="t548u_")
    try:
        unpack(inputs, tmp)
        jefe = json.loads(inputs["mesa/jefe.json"])
        for c in CCYS:
            blocks, regime, prev, cal, al = N.load(c, tmp)
            out = N.build(c, blocks, regime, prev, jefe, cal, al)
            out["gate"] = G.check(out, blocks, regime)
            res["%s/agent.build.json" % c] = _dump(out)
            try:
                res["%s/liquidity_bulletin.json" % c] = _dump(LR.build_for_ccy(c, root=tmp, write_agent=False))
            except Exception as e:  # recorded as text: the branch must fail the same way
                res["%s/liquidity_bulletin.json" % c] = "ERROR %s\n" % type(e).__name__
        for c in ("cad", "aud"):
            d = os.path.join(tmp, "data", c)
            miss = N.annotate_cad_data_dir(d) if c == "cad" else N.annotate_data_dir(d)
            res["%s/labels_es_missing.json" % c] = _dump(miss)
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".json"):
                    res["%s/annotated/%s" % (c, fn)] = open(os.path.join(d, fn), encoding="utf-8").read()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


def write_gz(path: str, obj: dict) -> None:
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True)


def read_gz(path: str) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-root", required=True)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.abspath(a.code_root))
    inputs = pack_inputs(a.data_root)
    golden = compute(inputs)
    os.makedirs(a.out, exist_ok=True)
    write_gz(os.path.join(a.out, "inputs.json.gz"), inputs)
    write_gz(os.path.join(a.out, "golden_main.json.gz"), golden)
    print("inputs %d files · golden %d outputs" % (len(inputs), len(golden)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
