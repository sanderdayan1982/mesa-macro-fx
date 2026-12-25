"""t17dic (orden de Rumi, 17-dic-2026) · GBP · subastas de gilts del DMO (informe D2.1A).

fiscal.dmo_gilt_auction estaba retenida («fuente bloqueada por captcha (DMO)»). Ruta oficial nueva:
  · exportación Excel D2.1A: https://www.dmo.gov.uk/umbraco/surface/DataExport/GetDataExport?reportCode=D2.1A&exportFormatValue=xls
    (BIFF; la petición simple recibe a veces la página antibots 302 → se reintenta con la escalera Chrome ya usada para D1C/D2.2D);
  · respaldo (ruta antigua): PDF D2.1A https://www.dmo.gov.uk/umbraco/surface/PDFReport/GetDataExport?reportCode=D2.1A, mismo informe;
  · si ambas fallan: última copia buena guardada en history/gbp/dmo_gilt_auctions_D21A.csv (marcada), nunca un dato inventado.

La serie sigue display_only (no vota). «value» = efectivo total captado (£ millones), que es lo que lee liquidity_reporter.py;
bid-to-cover y tail van en campos aparte (bid_to_cover, tail_bp). Tail «N/A» (gilts indexados, precio único) = None, nunca 0."""
from __future__ import annotations

import csv
import os
import re
from datetime import date, datetime
from typing import Dict, List, Optional

XLS_URL = "https://www.dmo.gov.uk/umbraco/surface/DataExport/GetDataExport?reportCode=D2.1A&exportFormatValue=xls"
PDF_URL = "https://www.dmo.gov.uk/umbraco/surface/PDFReport/GetDataExport?reportCode=D2.1A"
HIST_NAME = "dmo_gilt_auctions_D21A.csv"
FIELDS = ["date", "gilt", "nominal_auction_m", "nominal_paof_m", "nominal_total_m", "cash_raised_m", "bid_to_cover", "aap",
          "yield_aap", "tail_bp"]
_MON = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def _num(x) -> Optional[float]:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace(",", "")
    if not s or s.upper() in ("N/A", "NA", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_xls(blob: bytes) -> List[dict]:
    import xlrd  # type: ignore
    wb = xlrd.open_workbook(file_contents=blob)
    sh = wb.sheet_by_index(0)
    out: List[dict] = []
    for r in range(sh.nrows):
        row = sh.row(r)
        if len(row) < 10 or row[0].ctype != xlrd.XL_CELL_DATE:
            continue
        d = xlrd.xldate_as_datetime(row[0].value, wb.datemode).date().isoformat()
        out.append({"date": d, "gilt": str(row[1].value).strip(),
                    "nominal_auction_m": _num(row[2].value), "nominal_paof_m": _num(row[3].value),
                    "nominal_total_m": _num(row[4].value), "cash_raised_m": _num(row[5].value),
                    "bid_to_cover": _num(row[6].value), "aap": _num(row[7].value), "yield_aap": _num(row[8].value),
                    "tail_bp": _num(row[9].value)})
    return sorted(out, key=lambda x: x["date"])


_PDF_DATE = re.compile(r"^\s*(\d{1,2}-[A-Za-z]{3}-\d{4})\s+(.*)$")
_NUMTOK = re.compile(r"^(N/A|NA|-|[-−]?[\d,.]+)$")


def _is_value(tok: str) -> bool:
    """Cifra de columna (lleva coma o punto decimal, o N/A). El año de vencimiento del nombre («2030») no lo es."""
    return bool(_NUMTOK.match(tok)) and not re.match(r"^\d{4}$", tok)


def _pdf_row(line: str) -> Optional[dict]:
    """Columnas desde la derecha: tail, yield, AAP, cover, cash, total nominal, [PAOF], nominal subasta; antes, el nombre.
    Sin PAOF hay 7 cifras; con PAOF, 8."""
    m = _PDF_DATE.match(line)
    if not m:
        return None
    toks = m.group(2).split()
    k = 0
    for t in reversed(toks):
        if _is_value(t):
            k += 1
        else:
            break
    if k not in (7, 8) or len(toks) - k < 1:
        return None
    vals = toks[len(toks) - k:]
    name = toks[:len(toks) - k]
    auction = _num(vals[0])
    paof = _num(vals[1]) if k == 8 else None
    total, cash, cover, aap, yld, tl = vals[-6:]
    dd, mon, yy = m.group(1).split("-")
    if mon.lower() not in _MON:
        return None
    d = date(int(yy), _MON[mon.lower()], int(dd)).isoformat()
    return {"date": d, "gilt": " ".join(name), "nominal_auction_m": auction, "nominal_paof_m": paof,
            "nominal_total_m": _num(total), "cash_raised_m": _num(cash), "bid_to_cover": _num(cover), "aap": _num(aap),
            "yield_aap": _num(yld), "tail_bp": _num(tl)}


def parse_pdf_text(text: str) -> List[dict]:
    out: List[dict] = []
    for line in text.splitlines():
        row = _pdf_row(line)
        if row:
            out.append(row)
    return sorted(out, key=lambda x: x["date"])


def parse_pdf(blob: bytes) -> List[dict]:
    import io
    import pdfplumber  # type: ignore
    parts = []
    with pdfplumber.open(io.BytesIO(blob)) as pdf:
        for p in pdf.pages:
            parts.append(p.extract_text(layout=True) or "")
    return parse_pdf_text("\n".join(parts))


def _download(url: str) -> bytes:
    blob = b""
    try:
        from .providers_chf import _http
        blob = _http(url, binary=True, timeout=120)
    except Exception:  # noqa
        blob = b""
    if blob[:4] in (b"\xd0\xcf\x11\xe0", b"%PDF"):
        return blob
    try:
        from .providers_nzd import _http as ladder
        blob = ladder(url, timeout=120, retries=2, binary=True)
    except Exception:  # noqa
        blob = b""
    return blob


def _read_hist(hist_dir: str) -> List[dict]:
    p = os.path.join(hist_dir, HIST_NAME)
    if not os.path.exists(p):
        return []
    rows = []
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({k: (r[k] if k in ("date", "gilt") else _num(r.get(k))) for k in FIELDS})
    return sorted(rows, key=lambda x: x["date"])


def _write_hist(hist_dir: str, rows: List[dict]) -> None:
    os.makedirs(hist_dir, exist_ok=True)
    with open(os.path.join(hist_dir, HIST_NAME), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in FIELDS})


def load(hist_dir: Optional[str], offline: bool = False) -> Dict[str, object]:
    """→ {rows, route, note}. route: xls | pdf | last_good_copy | fixture | none."""
    if offline:
        rows = _read_hist(hist_dir) if hist_dir else []
        if not rows:
            fx = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", "gbp_hist",
                              "gilt_auctions_D21A.csv")
            if os.path.exists(fx):
                with open(fx, encoding="utf-8") as f:
                    rows = sorted([{k: (r[k] if k in ("date", "gilt") else _num(r.get(k))) for k in FIELDS}
                                   for r in csv.DictReader(f)], key=lambda x: x["date"])
        return {"rows": rows, "route": "fixture" if rows else "none", "note": None}
    blob = _download(XLS_URL)
    rows: List[dict] = []
    if blob[:4] == b"\xd0\xcf\x11\xe0":
        try:
            rows = parse_xls(blob)
        except Exception:  # noqa
            rows = []
    if rows:
        if hist_dir:
            _write_hist(hist_dir, rows)
        return {"rows": rows, "route": "xls", "note": None}
    blob = _download(PDF_URL)
    if blob[:4] == b"%PDF":
        try:
            rows = parse_pdf(blob)
        except Exception:  # noqa
            rows = []
    if rows:
        if hist_dir:
            _write_hist(hist_dir, rows)
        return {"rows": rows, "route": "pdf", "note": "exportación xls D2.1A no disponible; respaldo PDF D2.1A oficial"}
    rows = _read_hist(hist_dir) if hist_dir else []
    return {"rows": rows, "route": "last_good_copy" if rows else "none",
            "note": "xls y PDF D2.1A no disponibles; última copia buena guardada" if rows else "xls y PDF D2.1A no disponibles"}


def _next_official_auction(cfg: dict, last_date: str) -> Optional[str]:
    dates = ((cfg.get("calendar") or {}).get("dmo_gilt_auction_dates") or [])
    later = [d for d in dates if isinstance(d, str) and d > last_date]
    return min(later) if later else None


def apply(cfg: dict, blocks: dict, hist_dir: Optional[str], offline: bool = False, today: Optional[str] = None) -> None:
    from .blocks import entry
    fiscal = blocks.get("fiscal")
    if not fiscal or not isinstance(fiscal.get("series"), dict):
        return
    got = load(hist_dir, offline)
    rows = [r for r in got["rows"] if r.get("cash_raised_m") is not None]
    prev = fiscal["series"].get("dmo_gilt_auction") or {}
    if not rows:
        return  # se queda la entrada retenida anterior (sin dato inventado)
    ser = [(r["date"], r["cash_raised_m"]) for r in rows]
    label = prev.get("label") or "DMO gilt auctions (bid-to-cover and tail)"
    e = dict(entry("dmo_gilt_auction", ser, label, "event", "GBP millions", cfg, "DMO:D2.1A"))
    last = rows[-1]
    e.update(display_only=True, bid_to_cover=last.get("bid_to_cover"), tail_bp=last.get("tail_bp"), gilt=last.get("gilt"),
             value_kind="cash_raised_m (efectivo total captado, £ millones)",
             origin=XLS_URL if got["route"] != "pdf" else PDF_URL, route=got["route"],
             auctions=[{k: r.get(k) for k in ("date", "gilt", "cash_raised_m", "bid_to_cover", "tail_bp")} for r in rows[-12:]])
    if got.get("note"):
        e["route_note"] = got["note"]
    if got["route"] == "last_good_copy":
        e["status"] = "stale" if e.get("status") == "fresh" else e.get("status")
    elif got["route"] in ("xls", "pdf"):
        # Official D2.1A is current through a scheduled pause: keep the real last auction date, never ffill.
        nxt = _next_official_auction(cfg, last["date"])
        asof = today or date.today().isoformat()
        if nxt and asof <= nxt:
            if e.get("status") == "stale" or e.get("calendar_status") == "stale":
                e["status"] = "reference"
                e["calendar_status"] = "reference"
            e["next_publication"] = nxt
            e["next_event_date"] = nxt
            e["pause_note"] = "DMO gilt auction pause: last official auction %s; next scheduled %s" % (last["date"], nxt)
            e["pause_note_es"] = "Pausa oficial de subastas de gilts del DMO: última subasta %s; siguiente %s" % (last["date"], nxt)
    e.setdefault("label_en", label)  # barrera t563u: toda serie publicada lleva label_en
    fiscal["series"]["dmo_gilt_auction"] = e
