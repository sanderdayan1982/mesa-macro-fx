"""t604u · BoE Weekly Report web page as the primary source of seven weekly series; IADB as the control.

The Bank publishes the Weekly Report page on the business day after the Wednesday reference (calendar_gbp); IADB follows days
later. The page is read once per edition, archived in history/gbp/_weekly_report_web.json, and every edition is compared with
IADB when IADB serves that date (tolerance in config, GBP_WEEKLY_CONTROL_BREACH on any difference). Nothing is estimated: a
series the page does not publish keeps its IADB timing."""
from __future__ import annotations

import html
import json
import os
import re
import time
from datetime import date, datetime, timezone
from typing import Dict, List, Optional, Tuple

from .calendar_gbp import weekly_report_lag

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
ARCHIVE = "_weekly_report_web.json"


def edition_url(reference: date, cfg: dict) -> str:
    base = cfg["t604u"]["weekly_report_web"]["base_url"]
    return "%s/%d/%d-%s-%d" % (base, reference.year, reference.day, MONTHS[reference.month - 1], reference.year)


def _cells(row: str) -> List[str]:
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
            for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]


def _head_date(text: str) -> Optional[date]:
    """t677u punto 2 (orden de Sander 13-dic-2026): la cabecera de la columna de referencia. La BoE la publicaba como «2 December 2026»
    y desde la edición del 9-dic-2026 como «09-12-2026» (https://www.bankofengland.co.uk/weekly-report/2026/9-december-2026, leído el
    13-dic-2026): el parser rechazaba la edición y las 31 series del Bank Return quedaban retenidas. Se aceptan los dos formatos y se
    compara la FECHA (nunca se acepta otra edición). Cualquier otro formato sigue siendo un rechazo visible."""
    t = (text or "").strip()
    m = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", t)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2}) (\d{1,2}) (\d{4})", t)  # t680u: «12 08 2026» (edición del 12-ago-2026)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", t)
    if m and m.group(2).lower() in MONTHS:
        try:
            return date(int(m.group(3)), MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)))
        except ValueError:
            return None
    return None


def parse_edition(page: str, reference: date, cfg: dict) -> Dict[str, float]:
    """{IADB code: £mn} for the reference column. Raises ValueError when the page is not the expected edition."""
    spec = cfg["t604u"]["weekly_report_web"]
    tables = re.findall(r"<table.*?</table>", page, re.S)
    if len(tables) != 1:
        raise ValueError("weekly report page: expected one table, found %d" % len(tables))
    rows = [_cells(r) for r in re.findall(r"<tr.*?</tr>", tables[0], re.S)]
    head = next((r for r in rows if len(r) >= 3 and r[1]), None)
    wanted = "%d %s %d" % (reference.day, MONTHS[reference.month - 1].capitalize(), reference.year)
    if head and _head_date(head[1]) is None:
        # t680u: formato de cabecera nuevo e ilegible → alerta en voz alta (Telegram + check), nunca silencio
        raise ValueError("UNREADABLE_HEADER weekly report page: header %r is not a known BoE date format" % head[1])
    if not head or _head_date(head[1]) != reference:
        raise ValueError("weekly report page: first column is %r, expected %r" % (head[1] if head else None, wanted))
    labels = {re.sub(r"^-\s*", "", r[0]).strip().lower(): r[1] for r in rows if len(r) >= 2}
    out: Dict[str, float] = {}
    for code, label in spec["rows"].items():
        raw = labels.get(label.lower())
        if raw is None:
            raise ValueError("weekly report page: row %r missing" % label)
        if raw.strip() in ("-", "–", ""):
            continue
        out[code] = float(raw.replace(",", ""))
    return out


def fetch_edition(reference: date, cfg: dict, http=None) -> Tuple[Optional[Dict[str, float]], str]:
    """One GET of the edition page (≥ 2.5 s after the IADB batch). (None, reason) when not yet published or not readable."""
    url = edition_url(reference, cfg)
    if http is None:
        import requests
        from .providers import UA

        def http(u):
            r = requests.get(u, headers=UA, timeout=60)
            return r.status_code, r.text
    time.sleep(cfg["t604u"]["weekly_report_web"]["pause_seconds"]["value"])
    try:
        code, text = http(url)
    except Exception as exc:  # lote 2 (26-dic-2026): sin respuesta no hay edición web; manda el IADB y el motivo queda en fetch_note y en el oplog
        return None, "UNREACHABLE (%s)" % type(exc).__name__
    if code == 404:
        return None, "not published yet (HTTP 404)"
    if code != 200:
        return None, "HTTP %s" % code
    if "captcha" in text.lower()[:4000]:
        return None, "REJECTED (challenge page; not stored)"
    try:
        return parse_edition(text, reference, cfg), "ok"
    except ValueError as exc:
        return None, str(exc)


def merge_and_control(cfg: dict, iadb_raw: Dict[str, list], merged: Dict[str, list], hist_dir: str, today: date,
                      fetch=None, offline: bool = False) -> dict:
    """Adds the published web edition to `merged` where IADB has not served it yet, and compares every archived edition with
    the raw IADB answer. Returns {"editions": [...], "rows": [...], "breaches": [...], "web_dates": {code: date}}."""
    spec = cfg["t604u"]["weekly_report_web"]
    path = os.path.join(hist_dir, ARCHIVE)
    archive = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    reference = date.fromisoformat(weekly_report_lag(None, today, cfg)["reference_date"])
    key = reference.isoformat()
    note = "archived"
    if key not in archive and not offline:
        values, note = (fetch or fetch_edition)(reference, cfg)
        if values:
            archive[key] = {"values": values, "url": edition_url(reference, cfg),
                            "read_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(archive, handle, indent=1, sort_keys=True)
    web_dates: Dict[str, str] = {}
    if key in archive:
        for code, value in archive[key]["values"].items():
            for target in [code] + spec["same_line"].get(code, []):
                series = merged.setdefault(target, [])
                if not any(day == key for day, _ in series):
                    series.append((key, value))
                    series.sort()
                    web_dates[target] = key
    tolerance = spec["tolerance_m"]["value"]
    rows, breaches = [], []
    if str(note).startswith("UNREADABLE_HEADER"):
        breaches.append({"code": "GBP_WEEKLY_HEADER_UNREADABLE", "date": key, "series": "weekly_report_web", "difference_m": None,
                         "url": edition_url(reference, cfg),
                         "cause_en": "BoE Weekly Report %s: unreadable header format (%s). The edition was not loaded; fix the parser." % (key, note),
                         "cause_es": "BoE Weekly Report %s: formato de cabecera ilegible (%s). La edición no se cargó; hay que arreglar el parser." % (key, note)})
    for day in sorted(archive):
        for source, web in archive[day]["values"].items():
            for code in [source] + spec["same_line"].get(source, []):
                iadb = dict(iadb_raw.get(code, [])).get(day)
                diff = None if iadb is None else round(iadb - web, 3)
                rows.append({"date": day, "code": code, "web_m": web, "iadb_control_m": iadb, "difference_m": diff,
                             "url": archive[day]["url"]})
                if diff is not None and abs(diff) > tolerance:
                    breaches.append({"code": "GBP_WEEKLY_CONTROL_BREACH", "date": day, "series": code, "difference_m": diff,
                                     "cause_en": "Weekly Report web %s on %s differs from IADB by %+.3f £mn (tolerance %s)." % (code, day, diff, tolerance),
                                     "cause_es": "Weekly Report web %s del %s difiere del IADB en %s M£ (tolerancia %s)." % (code, day, ("%+.3f" % diff).replace(".", ","), tolerance)})
    return {"reference": key, "fetch_note": note, "rows": rows, "breaches": breaches, "web_dates": web_dates}


def alert_lines(control: dict) -> List[str]:
    """t680u (orden de Sander 13-dic-2026): líneas de Telegram para cabecera ilegible y para cualquier diferencia web/IADB
    (en fecha común manda el IADB: la web solo entra donde el IADB aún no sirve esa fecha)."""
    out = []
    for b in control.get("breaches", []):
        out.append("<b>GBP · %s</b>\n%s" % (b["code"], b["cause_es"]))
    return out


def annotate(block: dict, cfg: dict, control: dict) -> None:
    """Card fields: source label when the latest value came from the web page, and the IADB control beside it."""
    spec = cfg["t604u"]["weekly_report_web"]
    by_key = {item.get("source_id"): item for item in block.get("series", {}).values()}
    latest = {}
    for row in control["rows"]:
        latest[(row["code"], row["date"])] = row
    for code, item in by_key.items():
        if code not in spec["rows"] and code not in sum(spec["same_line"].values(), []):
            continue
        row = latest.get((code, item.get("date")))
        if not row:
            continue
        item.update(source_label_en=spec["label_en"], source_label_es=spec["label_es"], source_url=row["url"],
                    iadb_control_m=row["iadb_control_m"], control_difference_m=row["difference_m"],
                    method_en=spec["label_en"] + " · " + spec["control_label_en"] + " " +
                    ("pending" if row["iadb_control_m"] is None else "%s (difference %s)" % (format(row["iadb_control_m"], ",.0f"), format(row["difference_m"], "+,.0f") if row["difference_m"] else "0")))
    block["weekly_report_web"] = {"reference": control["reference"], "fetch_note": control["fetch_note"],
                                  "label_en": spec["label_en"], "label_es": spec["label_es"],
                                  "control_label_en": spec["control_label_en"], "control_label_es": spec["control_label_es"],
                                  "rows": [r for r in control["rows"] if r["date"] >= sorted({x["date"] for x in control["rows"]})[-spec["panel_editions"]:][0]] if control["rows"] else [],
                                  "breaches": control["breaches"]}
