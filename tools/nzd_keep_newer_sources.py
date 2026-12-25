#!/usr/bin/env python3
"""p21dic0500 · NZD: un refresco NZD nunca publica fuentes oficiales más antiguas que las que ya están en main.

Incidente 21-dic-2026: refresh-nzd daily (commit 1686090, 04:01 UTC) guardó logs/nzd/raw/B2.xlsx oficial (relevo G8NET) hasta el
18-dic y añadió el 18-dic a history/nzd (D12, D3, t557u…). refresh-nzd weekly_mon se lanzó a la vez por workflow_dispatch y
actions/checkout sacó el SHA del evento (e18b46e, anterior al daily). Al publicar, «git pull --rebase» falló («You have unstaged
changes») y la recuperación copió data/nzd, history/nzd, logs/nzd, data/mesa y history/mesa de ese árbol viejo encima de 1686090
(commit df5edc0): B2.xlsx volvió al libro hasta el 17-dic y se perdieron las filas del 18-dic.

Regla (solo hacia delante, nunca inventa ni rellena):
  · logs/nzd/raw/<libro>.xlsx: si el libro que se va a publicar termina ANTES que el de la referencia (fecha máxima de la columna
    de fechas de sus hojas), o no es un XLSX legible, o se borró, se conserva el libro de la referencia.
  · history/nzd/*.csv con cabecera fecha,valor: las filas de la referencia con fecha POSTERIOR a la última fecha del fichero local
    se añaden tal cual (mismos bytes). Las filas locales y las revisiones de fechas ya presentes no se tocan.
Imprime una línea por fichero conservado. rc 0 siempre que la referencia exista (si no existe, rc 0 y aviso: no bloquea publicar).
Uso: python tools/nzd_keep_newer_sources.py --ref origin/main [--root .]
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import os
import re
import subprocess
import sys

RAW_GLOB = "logs/nzd/raw/*.xlsx"
HIST_GLOB = "history/nzd/*.csv"
DATE_RE = re.compile(rb"^(\d{4}-\d{2}-\d{2}),")


def git(root: str, *args: str, check: bool = True) -> bytes:
    p = subprocess.run(["git", "-C", root, *args], capture_output=True)
    if check and p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip())
    return p.stdout


def ref_blob(root: str, ref: str, path: str):
    p = subprocess.run(["git", "-C", root, "show", "%s:%s" % (ref, path)], capture_output=True)
    return p.stdout if p.returncode == 0 else None


def xlsx_max_date(blob: bytes):
    try:
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(blob), data_only=True)  # read_only falla con estos libros RBNZ (sin dimensión)
    except Exception:  # noqa — no es un XLSX legible
        return None
    best = None
    try:
        for ws in wb.worksheets:
            # solo la columna A (fecha de observación): otras columnas traen vencimientos futuros (p. ej. D3 hasta 2027)
            for row in ws.iter_rows(values_only=True):
                for v in row[:1]:
                    d = None
                    if isinstance(v, dt.datetime):
                        d = v.date()
                    elif isinstance(v, dt.date):
                        d = v
                    if d is not None and dt.date(1990, 1, 1) <= d <= dt.date(2100, 1, 1):
                        best = d if best is None or d > best else best
    finally:
        wb.close()
    return best


def csv_rows(blob: bytes):
    """[(fecha, línea_con_fin)] si todas las filas de datos empiezan por YYYY-MM-DD; None si no es una serie fecha,valor."""
    lines = blob.splitlines(keepends=True)
    if not lines:
        return None
    rows = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        m = DATE_RE.match(ln)
        if not m:
            return None
        rows.append((m.group(1).decode(), ln))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--root", default=".")
    ap.add_argument("--changed-list", default=None,
                    help="escribe aquí (uno por línea) solo los ficheros que esta ejecución modificó, para añadirlos al commit")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", a.ref + "^{commit}"], capture_output=True).returncode:
        print("[nzd-keep-newer] referencia %s no disponible: no se comprueba" % a.ref)
        return 0
    kept = 0
    changed = []
    ref_raw = git(root, "ls-tree", "-r", "--name-only", a.ref, "--", "logs/nzd/raw").decode().split("\n")
    books = sorted({p for p in ref_raw if p.endswith(".xlsx")})
    for path in books:
        rb = ref_blob(root, a.ref, path)
        if rb is None:
            continue
        lp = os.path.join(root, path)
        lb = open(lp, "rb").read() if os.path.exists(lp) else None
        if lb == rb:
            continue
        rmax = xlsx_max_date(rb)
        lmax = xlsx_max_date(lb) if lb is not None else None
        if rmax is None:
            continue
        if lmax is None or lmax < rmax:
            os.makedirs(os.path.dirname(lp), exist_ok=True)
            with open(lp, "wb") as fh:
                fh.write(rb)
            kept += 1
            changed.append(path)
            print("[nzd-keep-newer] %s: el libro a publicar llega a %s; se conserva el de %s que llega a %s" % (
                path, lmax or "nada legible", a.ref, rmax))
    ref_hist = [p for p in git(root, "ls-tree", "-r", "--name-only", a.ref, "--", "history/nzd").decode().split("\n") if p.endswith(".csv")]
    for path in sorted(ref_hist):
        lp = os.path.join(root, path)
        rb = ref_blob(root, a.ref, path)
        if rb is None:
            continue
        rrows = csv_rows(rb)
        if not rrows:
            continue
        if not os.path.exists(lp):
            continue  # borrado deliberado (p. ej. retirada a _retiradas/): no se recrea
        lb = open(lp, "rb").read()
        lrows = csv_rows(lb)
        if lrows is None:
            continue
        llast = max(d for d, _ in lrows) if lrows else ""
        extra = [ln for d, ln in rrows if d > llast]
        if not extra:
            continue
        out = lb
        if out and not out.endswith(b"\n"):
            out += b"\n"
        nl = b"\r\n" if lb.endswith(b"\r\n") or (not lb and rb.endswith(b"\r\n")) else b"\n"
        for ln in extra:
            out += ln.rstrip(b"\r\n") + nl
        with open(lp, "wb") as fh:
            fh.write(out)
        kept += 1
        changed.append(path)
        print("[nzd-keep-newer] %s: local termina %s; se añaden %d fila(s) de %s hasta %s" % (
            path, llast or "nada", len(extra), a.ref, max(d for d, _ in rrows)))
    print("[nzd-keep-newer] ficheros conservados/completados: %d" % kept)
    if a.changed_list:
        with open(a.changed_list, "w", encoding="utf-8") as fh:
            fh.write("".join(p + "\n" for p in changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
