"""t561u (orden de Sander, 6-dic-2026) · NZD · hueco 2: demanda china como tarjeta mensual de CONTEXTO (sin voto).

Fuente oficial y gratuita: Stats NZ «Overseas merchandise trade» (publicación mensual), fichero XLSX de la publicación,
hoja «Table 3 — Exports by destination», fila «CN People's Republic of China»: exportaciones de bienes (fob, incluidas
reexportaciones) en millones de NZ$, mes y «three months ended» del año actual y del anterior (provisional, «P»).
Licencia: Creative Commons Attribution 4.0 International (pie de cada página de Stats NZ). Descarga automática: robots.txt de
stats.govt.nz solo prohíbe /admin y /Security y pide «Crawl-delay: 10» (se respeta: 10 s entre peticiones).
Las exportaciones lácteas POR PAÍS no salen en la publicación mensual (Table 5 da lácteos en total, sin país): no se usan.
Calendario real (t562u): la fecha de la PRÓXIMA publicación sale del calendario oficial de Stats NZ: cada página de la
publicación trae el bloque «Next release» («Overseas merchandise trade: November 2026 will be released on 18 December 2026»);
se guarda en history/nzd/STATSNZ:omt_release_calendar.csv junto con la fecha real de publicación (DateString de la página).
Nunca una regla «fin de mes». t562u: el enlace del XLSX se toma de la propia página de la publicación (el nombre del fichero cambia
de mayúsculas entre meses) para recuperar los meses que faltaban."""
from __future__ import annotations

import csv
import html as _html
import io
import os
import re
import time
import urllib.request
from datetime import date, datetime
from typing import List, Optional

BASE = "https://www.stats.govt.nz"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
UA = "mesa-macro-fx/1.0 (+https://github.com/sanderdayan1982/mesa-macro-fx)"
HIST = "STATSNZ:china_exports_3m.csv"
CAL = "STATSNZ:omt_release_calendar.csv"
CAL_FIELDS = ["month", "published", "next_release_month", "next_release", "source_url", "checked"]
CAL_URL = "https://www.stats.govt.nz/release-calendar/"
FIELDS = ["date", "month_value", "month_value_prev_year", "three_month_sum", "three_month_sum_prev_year", "three_month_yoy_pct", "source_url"]


def release_page(y: int, m: int) -> str:
    return "%s/information-releases/overseas-merchandise-trade-%s-%d/" % (BASE, MONTHS[m - 1].lower(), y)


def xlsx_url(y: int, m: int) -> str:
    M = MONTHS[m - 1]
    return "%s/assets/Uploads/Overseas-merchandise-trade/Overseas-merchandise-trade-%s-%d/Download-data/overseas-merchandise-trade-%s-%d.xlsx" % (BASE, M, y, M.lower(), y)


def _get(url: str, timeout: int = 60) -> Optional[bytes]:
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout).read()
    except Exception:
        return None


def _pdate(txt: str) -> Optional[date]:
    try:
        return datetime.strptime(txt.strip(), "%d %B %Y").date()
    except Exception:
        return None


def parse_release_page(blob: bytes) -> dict:
    """Página de la publicación → fecha real de publicación, próxima publicación oficial y enlace del XLSX principal."""
    t = _html.unescape(blob.decode("utf-8", "ignore")).replace("\\/", "/")
    m = re.search(r'"DateString":"(\d{1,2} [A-Za-z]+ \d{4})"', t)
    n = re.search(r"Overseas merchandise trade:\s*([A-Za-z]+) (\d{4})\s*(?:<[^>]*>\s*)*will be released on (\d{1,2} [A-Za-z]+ \d{4})", t)
    links = [u for u in re.findall(r'/assets/Uploads/Overseas-merchandise-trade/[^"\s<>\\]*\.xlsx', t)
             if "revisions" not in u.lower() and "low-value" not in u.lower()]
    return {"published": _pdate(m.group(1)) if m else None,
            "next_month": ("%s %s" % (n.group(1), n.group(2))) if n else None,
            "next_release": _pdate(n.group(3)) if n else None,
            "xlsx": (BASE + links[0]) if links else None}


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


def fetch(y: int, m: int, timeout: int = 60, info: Optional[dict] = None, delay: float = 10.0) -> Optional[dict]:
    """El enlace del XLSX sale de la página de la publicación (t562u); si no, el patrón de nombre."""
    url = (info or {}).get("xlsx") or xlsx_url(y, m)
    blob = _get(url, timeout)
    if blob is None and url != xlsx_url(y, m):
        time.sleep(delay)
        url = xlsx_url(y, m)
        blob = _get(url, timeout)
    if blob is None:
        return None
    row = parse_table3(blob)
    if row:
        row.update({"date": "%04d-%02d-01" % (y, m), "source_url": url})
    return row


def read_calendar(hist_dir: str) -> List[dict]:
    p = os.path.join(hist_dir, CAL)
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.isfile(p) else []


def _write_calendar(hist_dir: str, rows: dict) -> None:
    with open(os.path.join(hist_dir, CAL), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAL_FIELDS)
        w.writeheader()
        for k in sorted(rows):
            w.writerow({c: rows[k].get(c) for c in CAL_FIELDS})


def missing_months(rows: dict) -> List[str]:
    """meses sin dato entre el primero y el último de la historia (nunca se interpola)."""
    ks = sorted(rows)
    if not ks:
        return []
    y, m = int(ks[0][:4]), int(ks[0][5:7])
    ye, me = int(ks[-1][:4]), int(ks[-1][5:7])
    out = []
    while (y, m) < (ye, me):
        d = "%04d-%02d-01" % (y, m)
        if d not in rows:
            out.append(d)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def read_hist(hist_dir: str) -> List[dict]:
    p = os.path.join(hist_dir, HIST)
    if not os.path.isfile(p):
        return []
    return list(csv.DictReader(open(p, encoding="utf-8")))


def update(hist_dir: str, today, back: int = 3, delay: float = 10.0, fill: int = 4) -> List[dict]:
    """carril mensual: últimos `back` meses que falten + hasta `fill` meses con hueco dentro de la historia (Crawl-delay: 10).
    También guarda el calendario oficial (fecha real de publicación y próxima publicación)."""
    rows = {r["date"]: r for r in read_hist(hist_dir)}
    cal = {r["month"]: r for r in read_calendar(hist_dir)}
    y, m = today.year, today.month
    todo = []
    for _ in range(back):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        d = "%04d-%02d-01" % (y, m)
        if d not in rows:
            todo.append(d)
    todo += [d for d in missing_months(rows) if d not in todo][:fill]
    tried = 0
    for d in sorted(todo):
        if tried:
            time.sleep(delay)
        tried += 1
        yy, mm = int(d[:4]), int(d[5:7])
        pg = _get(release_page(yy, mm))
        info = parse_release_page(pg) if pg else {}
        time.sleep(delay)
        r = fetch(yy, mm, info=info, delay=delay)
        if r:
            rows[d] = r
        if info.get("published"):
            cal[d] = {"month": d, "published": info["published"].isoformat(),
                      "next_release_month": info.get("next_month"),
                      "next_release": info["next_release"].isoformat() if info.get("next_release") else None,
                      "source_url": release_page(yy, mm), "checked": today.isoformat()}
    # la última publicación sin fila de calendario: refresca su bloque «Next release» (puede haberse movido)
    if rows and sorted(rows)[-1] not in todo:
        d = sorted(rows)[-1]
        if d not in cal or (cal[d].get("next_release") or "") < today.isoformat():
            if tried:
                time.sleep(delay)
            yy, mm = int(d[:4]), int(d[5:7])
            pg = _get(release_page(yy, mm))
            info = parse_release_page(pg) if pg else {}
            if info.get("published"):
                cal[d] = {"month": d, "published": info["published"].isoformat(), "next_release_month": info.get("next_month"),
                          "next_release": info["next_release"].isoformat() if info.get("next_release") else None,
                          "source_url": release_page(yy, mm), "checked": today.isoformat()}
    out = [rows[k] for k in sorted(rows)]
    with open(os.path.join(hist_dir, HIST), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in out:
            w.writerow({k: r.get(k) for k in FIELDS})
    _write_calendar(hist_dir, cal)
    return out
