"""t526u · AUD fiscal B: Department of Finance — Commonwealth Monthly Financial Statements (MFS), headline cash balance, receipts, payments.

Index: https://www.finance.gov.au/publications/commonwealth-monthly-financial-statements → one HTML page per month
(/publications/commonwealth-monthly-financial-statements/<año de publicación>/mfs-<mes>). Each page carries the heading
«Monthly Financial Statements for <Month> <Year>» and the AGGREGATES table; the first numeric column is the month's ACTUAL ($b).
Combined pages (e.g. «July-August») are skipped: a two-month total is not a monthly print (no imputation).
Series ids (history/aud/<id>.csv, $ million, dated at month end): MFS_RECEIPTS, MFS_PAYMENTS, MFS_HCB (headline cash balance),
MFS_UCB (underlying cash balance)."""
from __future__ import annotations

import calendar
import html as _html
import re
from typing import Dict, List, Optional, Tuple

INDEX = "https://www.finance.gov.au/publications/commonwealth-monthly-financial-statements"
BASE = "https://www.finance.gov.au"
ROWS = {"Receipts": "MFS_RECEIPTS", "Payments": "MFS_PAYMENTS", "Headline cash balance": "MFS_HCB", "Underlying cash balance": "MFS_UCB"}
_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}


def links(index_html: str) -> List[str]:
    out = sorted(set(re.findall(r'href="(/publications/commonwealth-monthly-financial-statements/\d{4}/mfs-[a-z\-]+)"', index_html)))
    return [BASE + x for x in out]


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " | ", fragment)))


def parse_page(page_html: str) -> Optional[Tuple[str, Dict[str, float]]]:
    """→ (month-end date ISO, {series_id: $ million}) or None (combined page / layout not recognised)."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page_html, flags=re.S)
    m = re.search(r"Monthly Financial Statements for ([A-Za-z\-–\s]+?) (\d{4})", _html.unescape(t))
    if not m:
        return None
    mon = m.group(1).strip().lower()
    if mon not in _MONTHS:
        return None  # «July-August» and similar combined pages
    y, mo = int(m.group(2)), _MONTHS[mon]
    d = "%04d-%02d-%02d" % (y, mo, calendar.monthrange(y, mo)[1])
    vals: Dict[str, float] = {}
    for tb in re.finditer(r"<table.*?</table>", t, re.S):
        tx = _text(tb.group(0))
        if "Headline cash balance" not in tx:
            continue
        cells = [c.strip() for c in tx.split("|")]
        cells = [c for c in cells if c]
        for i, c in enumerate(cells):
            key = re.sub(r"\(.\)$", "", c).strip()
            if key in ROWS and ROWS[key] not in vals:
                for nxt in cells[i + 1:i + 3]:
                    try:
                        vals[ROWS[key]] = round(float(nxt.replace(",", "")) * 1000.0, 1)  # $b → $ million
                        break
                    except ValueError:
                        continue
        break
    return (d, vals) if len(vals) == len(ROWS) else None


def fetch(get, max_pages: int = 24) -> Dict[str, List[Tuple[str, float]]]:
    """get(url) → str. Latest max_pages month pages from the index (newest first by publication-year folder + month)."""
    idx = get(INDEX)
    out: Dict[str, List[Tuple[str, float]]] = {v: [] for v in ROWS.values()}
    seen = 0
    for url in reversed(links(idx)):
        if seen >= max_pages:
            break
        seen += 1
        r = parse_page(get(url))
        if not r:
            continue
        d, vals = r
        for k, v in vals.items():
            out[k].append((d, v))
    return {k: sorted(set(v)) for k, v in out.items()}
