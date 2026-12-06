"""t561u (orden de Sander, 6-dic-2026) · NZD · hueco 2: demanda china como tarjeta mensual de CONTEXTO (sin voto).

Fuente oficial y gratuita: Stats NZ «Overseas merchandise trade» (publicación mensual), fichero XLSX de la publicación,
hoja «Table 3 — Exports by destination», fila «CN People's Republic of China»: exportaciones de bienes (fob, incluidas
reexportaciones) en millones de NZ$, mes y «three months ended» del año actual y del anterior (provisional, «P»).
Licencia: Creative Commons Attribution 4.0 International (pie de cada página de Stats NZ). Descarga automática: robots.txt de
stats.govt.nz solo prohíbe /admin y /Security y pide «Crawl-delay: 10» (se respeta: 10 s entre peticiones).
Las exportaciones lácteas POR PAÍS no salen en la publicación mensual (Table 5 da lácteos en total, sin país): no se usan.
Calendario real: el mes M se publica hacia el día 18–20 del mes M+1 a las 10:45 de NZ (p. ej. octubre de 2026 el 19-nov-2026;
noviembre de 2026 anunciado para el 18-dic-2026)."""
from __future__ import annotations

import csv
import io
import os
import time
import urllib.request
from typing import List, Optional

BASE = "https://www.stats.govt.nz"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
UA = "mesa-macro-fx/1.0 (+https://github.com/sanderdayan1982/mesa-macro-fx)"
HIST = "STATSNZ:china_exports_3m.csv"
FIELDS = ["date", "month_value", "month_value_prev_year", "three_month_sum", "three_month_sum_prev_year", "three_month_yoy_pct", "source_url"]


def release_page(y: int, m: int) -> str:
    return "%s/information-releases/overseas-merchandise-trade-%s-%d/" % (BASE, MONTHS[m - 1].lower(), y)


def xlsx_url(y: int, m: int) -> str:
    M = MONTHS[m - 1]
    return "%s/assets/Uploads/Overseas-merchandise-trade/Overseas-merchandise-trade-%s-%d/Download-data/overseas-merchandise-trade-%s-%d.xlsx" % (BASE, M, y, M.lower(), y)


def parse_table3(blob: bytes) -> Optional[dict]:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(blob), read_only=True, data_only=True)
    ws = next((w for w in wb.worksheets if w.title.strip() == "Table 3"), None)
    if ws is None:
        return None
    for r in ws.iter_rows(values_only=True):
        if r and len(r) > 8 and str(r[1] or "").strip() == "CN":
            num = lambda x: float(x) if x not in (None, "", "..") else None
            prev3, cur3 = num(r[6]), num(r[7])
            return {"month_value_prev_year": num(r[3]), "month_value": num(r[4]), "three_month_sum_prev_year": prev3, "three_month_sum": cur3,
                    "three_month_yoy_pct": round((cur3 / prev3 - 1) * 100, 2) if cur3 and prev3 else None}
    return None


def fetch(y: int, m: int, timeout: int = 60) -> Optional[dict]:
    url = xlsx_url(y, m)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        blob = urllib.request.urlopen(req, timeout=timeout).read()
    except Exception:
        return None
    row = parse_table3(blob)
    if row:
        row.update({"date": "%04d-%02d-01" % (y, m), "source_url": url})
    return row


def read_hist(hist_dir: str) -> List[dict]:
    p = os.path.join(hist_dir, HIST)
    if not os.path.isfile(p):
        return []
    return list(csv.DictReader(open(p, encoding="utf-8")))


def update(hist_dir: str, today, back: int = 3, delay: float = 10.0) -> List[dict]:
    """carril mensual: intenta los últimos `back` meses que falten (respetando Crawl-delay: 10)."""
    rows = {r["date"]: r for r in read_hist(hist_dir)}
    y, m = today.year, today.month
    tried = 0
    for _ in range(back):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        d = "%04d-%02d-01" % (y, m)
        if d in rows:
            continue
        if tried:
            time.sleep(delay)
        tried += 1
        r = fetch(y, m)
        if r:
            rows[d] = r
    out = [rows[k] for k in sorted(rows)]
    with open(os.path.join(hist_dir, HIST), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in out:
            w.writerow({k: r.get(k) for k in FIELDS})
    return out
