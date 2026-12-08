"""t611u §1.1.5 (orden de Sander t618u, 8-dic-2026) — respaldo oficial del ILTR: resultados por operación del BoE.

Fuente: la página oficial de mensajes de operaciones del BoE (www.bankofengland.co.uk/boeapps/mvcs/moneyops2.html), que publica
a las 10:40 de Londres los «Results of Indexed Long Term Repo operation» (importe adjudicado, pujas, por nivel, diferenciales y
vencimiento). La página solo trae los mensajes del día: cada resultado leído se archiva en history/gbp/_boe_iltr_results.json.

Comprobaciones antes de usar un resultado (si falla alguna, no se usa y se avisa; nunca se imputa):
  · la página se sirvió desde el dominio oficial del BoE (URL final);
  · la fecha del resultado coincide con un anuncio de la misma página («Date of operation») con el mismo vencimiento, y con una
    operación del calendario oficial ILTR guardado en config (t597u.calendar.iltr);
  · el total adjudicado cuadra con la suma de los tres niveles, y el total de pujas también.
Orden de las fuentes: el fichero (indexed-long-term-repo-omos-by-operation.xlsx) manda mientras está completo; si retrocede, se
rellenan con los resultados por operación los días que faltan. Si las dos fuentes traen el mismo día se comparan con tolerancia 0
y, si no cuadran, aviso (se queda el fichero). Cada fila lleva su fuente: boe_xlsx o boe_operation_results."""
from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, time, timezone
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

URL = "https://www.bankofengland.co.uk/boeapps/mvcs/moneyops2.html"
OFFICIAL_HOST = "www.bankofengland.co.uk"
XLSX, RESULTS = "boe_xlsx", "boe_operation_results"
FIELDS = ("allocated_m", "bids_a", "bids_b", "bids_c", "alloc_a", "alloc_b", "alloc_c", "spread_a", "spread_b", "spread_c")
RESULTS_TIME = time(10, 40)


class ResultsError(Exception):
    pass


def _d(ddmmyy: str) -> str:
    day, month, year = ddmmyy.split("/")
    year = int(year)
    return date(year + 2000 if year < 100 else year, int(month), int(day)).isoformat()


def _mn(text: str) -> float:
    return float(text.replace("Stg", "").replace("mn", "").replace(",", "").strip())


def fetch(url: str = URL, timeout: int = 60) -> Tuple[str, str]:
    """→ (html, final_url). Raises ResultsError when the page is not served from the official BoE domain."""
    from urllib.request import Request, urlopen
    from .providers import UA
    with urlopen(Request(url, headers=UA), timeout=timeout) as resp:
        final = resp.geturl()
        body = resp.read().decode("iso-8859-1", errors="replace")
    check_official(final)
    return body, final


def check_official(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname != OFFICIAL_HOST:
        raise ResultsError("ILTR results page not on the official BoE domain: %s" % (parts.hostname or url))


def parse(html: str, url: str, calendar: Dict[str, str]) -> Tuple[List[dict], List[str]]:
    """→ (rows in the xlsx schema + provenance, problems). A result is used only if every check passes."""
    check_official(url)
    blocks = [re.sub(r"<[^>]+>", "", b) for b in re.findall(r"<pre[^>]*>(.*?)</pre>", html, re.S | re.I)]
    announced = {}
    for b in blocks:
        if "Announcement of Indexed Long-Term Repo operation" in b:
            op = re.search(r"Date of operation\s+(\d\d/\d\d/\d\d)", b)
            mat = re.search(r"Maturity date\s+(\d\d/\d\d/\d\d+)", b)
            settle = re.search(r"Settlement date\s+(\d\d/\d\d/\d\d+)", b)
            if op and mat:
                announced[_d(op.group(1))] = {"maturity_date": _d(mat.group(1)), "settlement_date": _d(settle.group(1)) if settle else None}
    rows, problems = [], []
    for b in blocks:
        head = re.search(r"(\d\d:\d\d) (\d\d/\d\d/\d\d) Results of Indexed Long Term Repo operation", b)
        if not head:
            continue
        op_date = _d(head.group(2))
        try:
            term = re.search(r"^Term[ \t]+(.+)$", b, re.M).group(1).strip()
            maturity = _d(re.search(r"Maturity date\s+(\d\d/\d\d/\d{2,4})", b).group(1))
            total_bids = _mn(re.search(r"Total bids received\s+(Stg [\d,\.]+mn)", b).group(1))
            total_alloc = _mn(re.search(r"Total amount allotted\s+(Stg [\d,\.]+mn)", b).group(1))
            bids = [_mn(x) for x in re.findall(r"Stg [\d,\.]+mn", re.search(r"Bids received\s+(.+)", b).group(1))]
            alloc = [_mn(x) for x in re.findall(r"Stg [\d,\.]+mn", re.search(r"Amount allotted\s+(.+)", b).group(1))]
            spreads = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?)bps", re.search(r"Clearing spread above Bank Rate\s+(.+)", b).group(1))]
        except (AttributeError, ValueError) as exc:
            problems.append("ILTR results %s: page not readable (%s)" % (op_date, exc))
            continue
        ann = announced.get(op_date)
        if not ann or ann["maturity_date"] != maturity:
            problems.append("ILTR results %s: no matching announcement (operation date / maturity) on the same page" % op_date)
            continue
        if op_date not in calendar:
            problems.append("ILTR results %s: not an operation of the official ILTR calendar" % op_date)
            continue
        if ann.get("settlement_date") and calendar[op_date] != ann["settlement_date"]:
            problems.append("ILTR results %s: settlement %s differs from the official calendar %s" % (op_date, ann["settlement_date"], calendar[op_date]))
            continue
        if len(bids) != 3 or len(alloc) != 3 or len(spreads) != 3 or round(sum(alloc), 6) != total_alloc or round(sum(bids), 6) != total_bids:
            problems.append("ILTR results %s: totals do not reconcile with the three collateral levels" % op_date)
            continue
        row = {"operation_date": op_date, "term": term, "maturity_date": maturity, "allocated_m": str(total_alloc)}
        for i, lv in enumerate("abc"):
            row["bids_" + lv], row["alloc_" + lv], row["spread_" + lv] = str(bids[i]), str(alloc[i]), str(spreads[i])
        row.update(source=RESULTS, source_url=url, published_at_london=head.group(1), settlement_date=ann.get("settlement_date"))
        rows.append(row)
    return rows, problems


def _same(a: dict, b: dict) -> List[str]:
    bad = []
    for f in FIELDS + ("maturity_date",):
        x, y = a.get(f), b.get(f)
        try:
            eq = float(x) == float(y)
        except (TypeError, ValueError):
            eq = str(x) == str(y)
        if not eq:
            bad.append("%s %s≠%s" % (f, x, y))
    return bad


def merge(xlsx_rows: List[dict], results_rows: List[dict]) -> Tuple[List[dict], List[str], List[str]]:
    """→ (rows, filled operation dates, mismatches). The workbook wins on a shared day (tolerance 0, warn otherwise)."""
    by_day = {}
    for r in xlsx_rows:
        by_day.setdefault(r.get("operation_date"), r)
    out = [dict(r, source=r.get("source") or XLSX) for r in xlsx_rows]
    filled, mismatches = [], []
    for r in sorted(results_rows, key=lambda x: x["operation_date"]):
        d = r["operation_date"]
        if d in by_day:
            bad = _same(by_day[d], r)
            if bad:
                mismatches.append("ILTR %s: workbook vs operation results differ (tolerance 0): %s" % (d, "; ".join(bad)))
            continue
        out.append(dict(r))
        by_day[d] = r
        filled.append(d)
    out.sort(key=lambda x: (x.get("operation_date") or "", x.get("maturity_date") or ""))
    return out, filled, mismatches


def latest_due(calendar: Dict[str, str], now: datetime) -> Optional[str]:
    """Latest official ILTR operation whose results should be out (10:40 London on the operation day)."""
    london = now.astimezone(ZoneInfo("Europe/London"))
    due = [d for d in calendar if date.fromisoformat(d) < london.date()
           or (d == london.date().isoformat() and london.time() >= RESULTS_TIME)]
    return max(due) if due else None


def archive_load(path: str) -> List[dict]:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("rows", [])
    return []


def archive_save(path: str, rows: List[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"source": URL, "rule": "t611u §1.1.5 · official BoE ILTR results by operation (page carries only the day's messages)",
                   "rows": sorted(rows, key=lambda r: r["operation_date"])}, f, ensure_ascii=False, indent=1)
        f.write("\n")


def backup(cfg: dict, hist_dir: str, xlsx_rows: List[dict], live: bool, now: Optional[datetime] = None,
           page: Optional[Tuple[str, str]] = None) -> dict:
    """Read the official page (live), archive new results, merge them under the workbook, and say whether ILTR is up to date."""
    calendar = cfg["t597u"]["calendar"]["iltr"]
    path = os.path.join(hist_dir, "_boe_iltr_results.json")
    archived = archive_load(path)
    problems: List[str] = []
    if live or page:
        try:
            html, url = page or fetch()
            got, problems = parse(html, url, calendar)
        except Exception as exc:  # never block the lane
            got, problems = [], ["boe_iltr_results: %s" % exc]
        known = {r["operation_date"] for r in archived}
        new = [r for r in got if r["operation_date"] not in known]
        for r in got:
            prior = next((a for a in archived if a["operation_date"] == r["operation_date"]), None)
            if prior and _same(prior, r):
                problems.append("ILTR results %s: page differs from the archived result (tolerance 0)" % r["operation_date"])
        if new and live:
            archive_save(path, archived + new)
        archived = archived + new
    rows, filled, mismatches = merge(xlsx_rows, archived)
    last = max((r["operation_date"] for r in rows if r.get("operation_date")), default=None)
    due = latest_due(calendar, now or datetime.now(timezone.utc))
    return {"rows": rows, "filled": filled, "mismatches": mismatches, "problems": problems, "last_operation": last,
            "latest_due": due, "up_to_date": bool(last and due and last >= due)}


def day_sources(rows: List[dict], dates: List[str]) -> Dict[str, str]:
    """Source of each day of an ILTR series (operation day and its maturity day)."""
    src = {}
    for r in rows:
        for d in (r.get("operation_date"), r.get("maturity_date")):
            if d:
                src.setdefault(d, r.get("source") or XLSX)
    wanted = set(dates)
    return {d: s for d, s in sorted(src.items()) if d in wanted}
