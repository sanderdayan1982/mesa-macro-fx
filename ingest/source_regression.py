"""t611u §1.1 (orden de Sander, 8-dic-2026) — regla común de regresión de fuente, para las 8 monedas.

Una descarga nueva que termina antes que lo ya guardado en history/, o que trae menos filas en el tramo común, NO se publica:
se publica el último dato oficial guardado, con el estado «held_source_regression» (nunca «fresh»), y se abre una incidencia en
quality.json («source_regressions», visible en /mesa/ STATUS) con la fuente, las filas antes y después y las fechas.
Si la descarga cambia valores de días que ya teníamos sin perder filas, es una revisión de verdad: se acepta y se anota en
revisions.json. Cada refresco vuelve a probar la fuente: en cuanto trae otra vez el tramo completo (o un dato nuevo que no pierde
filas) se vuelve al estado normal sin tocar nada a mano.

Dos niveles:
  · serie (append_history_csv, común a las 8 monedas): la serie descargada frente a su CSV de history/;
  · fichero por operación (GBP, ficheros del BoE): las filas de la descarga frente al archivo de filas de history/gbp/_boe_ops_rows/.
En modo fixtures la regla está apagada (los tests y los goldens no se tocan).

t614u (orden de Sander 9-dic-2026, opción A) — la regla se extiende a las series que DESAPARECEN de verdad: las que están en history/
con filas y la descarga no las trae (guard_missing). Se publica el último dato oficial guardado con «held_source_regression» (la serie
no se borra del JSON) y se abre la misma incidencia en /mesa/ (kind «disappeared»). Las series que salen por estar ATRASADAS
(la descarga las trae, pero antes de su publicación real) siguen la regla t514u (publish_clean), sin cambios."""
from __future__ import annotations

import json
import os
from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

HELD = "held_source_regression"
_STATE: dict = {"enabled": False, "ccy": None, "raw_ids": set()}
_EVENTS: List[dict] = []
_REVISIONS: List[dict] = []

MONTHS_ES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def configure(ccy: Optional[str], enabled: bool, raw_ids: Iterable[str] = ()) -> None:
    _STATE.update(enabled=bool(enabled), ccy=ccy, raw_ids=set(raw_ids))
    _EVENTS.clear()
    _REVISIONS.clear()


def enabled() -> bool:
    return bool(_STATE["enabled"])


def events() -> List[dict]:
    return list(_EVENTS)


def revisions() -> List[dict]:
    return list(_REVISIONS)


def resolve(name: str) -> List[dict]:
    """A regressed source made whole by its official backup (t611u §1.1.5): the held state clears by itself."""
    gone = [ev for ev in _EVENTS if ev.get("name") == name]
    _EVENTS[:] = [ev for ev in _EVENTS if ev.get("name") != name]
    return gone


def _day_es(day: str) -> str:
    d = date.fromisoformat(day[:10])
    return "%d-%s" % (d.day, MONTHS_ES[d.month - 1])


def _day_en(day: str) -> str:
    d = date.fromisoformat(day[:10])
    return "%d %s" % (d.day, MONTHS_EN[d.month - 1])


def _same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def classify(stored: Sequence[Tuple[str, float]], new: Sequence[Tuple[str, float]],
             counts_stored: Optional[Dict[str, int]] = None, counts_new: Optional[Dict[str, int]] = None) -> dict:
    """stored / new: (fecha ISO, valor). counts_*: filas por fecha (ficheros por operación; por defecto 1 por fecha).
    → {"state": "empty" | "ok" | "revision" | HELD, ...}"""
    new = [(d, v) for d, v in new if v is not None]
    if not new:
        return {"state": "empty"}
    if not stored:
        return {"state": "ok"}
    sd, nd = dict(stored), dict(new)
    cs = counts_stored or {d: 1 for d in sd}
    cn = counts_new or {d: 1 for d in nd}
    s_first, s_last, n_first, n_last = min(sd), max(sd), min(nd), max(nd)
    out = {"stored_last": s_last, "new_last": n_last, "rows_before": sum(cs.values()), "rows_after": sum(cn.values())}
    lo, hi = max(s_first, n_first), min(s_last, n_last)
    lost = sorted(d for d in sd if lo <= d <= hi and cn.get(d, 0) < cs.get(d, 1))
    if n_last < s_last or lost:
        missing = sorted(d for d in sd if d > n_last) if n_last < s_last else []
        return dict(out, state=HELD, lost_dates=lost, missing_after_new_last=missing)
    changed = [{"date": d, "old": sd[d], "new": nd[d]} for d in sorted(sd) if lo <= d <= hi and d in nd and not _same(sd[d], nd[d])]
    if changed:
        return dict(out, state="revision", changed=changed)
    return dict(out, state="ok")


def _event(level: str, source: str, name: str, verdict: dict, series: Sequence[str], extra: Optional[dict] = None) -> dict:
    ev = {"ccy": _STATE["ccy"], "level": level, "source": source, "name": name, "series": list(series),
          "rows_before": verdict["rows_before"], "rows_after": verdict["rows_after"],
          "stored_last": verdict["stored_last"], "new_last": verdict["new_last"],
          "lost_dates": verdict.get("lost_dates", []), "missing_after_new_last": verdict.get("missing_after_new_last", [])}
    if extra:
        ev.update(extra)
    ev["note_es"] = ("fuente retrocedió (%s re-publicó hasta el %s) · se mantiene el último dato oficial del %s"
                     % (ev.get("publisher_es") or source, _day_es(ev["new_last"]), _day_es(ev["stored_last"])))
    ev["note_en"] = ("source regressed (%s republished up to %s) · the last official value of %s is kept"
                     % (ev.get("publisher_en") or source, _day_en(ev["new_last"]), _day_en(ev["stored_last"])))
    return ev


def _count_rows(path: str) -> Tuple[int, Optional[str], Optional[float]]:
    """(rows, last date, last value) of a history/<ccy>/<name>.csv; (0, None, None) when absent or empty."""
    import csv
    rows: List[Tuple[str, float]] = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.reader(f):
                if len(r) == 2 and r[0] != "date":
                    try:
                        rows.append((r[0], float(r[1])))
                    except ValueError:
                        pass
    if not rows:
        return 0, None, None
    rows.sort()
    return len(rows), rows[-1][0], rows[-1][1]


def guard_missing(hist_dir: str, got: Dict[str, Sequence], expected: Dict[str, Sequence[str]], source: str,
                  publisher_es: Optional[str] = None, publisher_en: Optional[str] = None) -> List[dict]:
    """t614u: series that DISAPPEAR. `expected` = data key → the config entry keys it feeds; `got` = what this download returned.
    A key with rows in history/<ccy>/<key>.csv and nothing in `got` is a series that existed and did not arrive: it is NOT dropped,
    the last stored official datum is published as held_source_regression and an incident is opened (kind «disappeared»).
    Callers must pass only keys the download is certain to carry in full (an empty answer then means «gone», not «no new rows»);
    a series that arrives, even late or with no new rows, never reaches here. Recovery is automatic: the next download that carries
    the series records no event. No-op when the rule is off (fixtures mode)."""
    if not enabled():
        return []
    opened = []
    for name, entry_keys in expected.items():
        if [p for p in (got or {}).get(name, []) if p[1] is not None]:
            continue
        if any(ev.get("name") == name for ev in _EVENTS):
            continue
        path = os.path.join(hist_dir, "%s.csv" % name)
        n, last, value = _count_rows(path)
        if not n:
            continue  # never stored: nothing official to hold (a series that never existed is not «disappeared»)
        ev = {"ccy": _STATE["ccy"], "level": "series", "kind": "disappeared", "source": "history/%s/%s" % (_STATE["ccy"], os.path.basename(path)),
              "name": name, "series": [name] + list(entry_keys), "rows_before": n, "rows_after": 0, "stored_last": last, "new_last": None,
              "lost_dates": [], "missing_after_new_last": [], "stored_value": value}
        ev["note_es"] = ("la serie no llegó en la descarga (%s) · se mantiene el último dato oficial del %s"
                         % (publisher_es or source, _day_es(last)))
        ev["note_en"] = ("the series did not arrive in the download (%s) · the last official value of %s is kept"
                         % (publisher_en or source, _day_en(last)))
        ev["publisher_es"], ev["publisher_en"] = publisher_es or source, publisher_en or source
        _EVENTS.append(ev)
        opened.append(ev)
    return opened


def _revision_records(name: str, verdict: dict, source: str) -> List[dict]:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return [{"series": name, "date": c["date"], "old_value": c["old"], "new_value": c["new"], "delta": round(c["new"] - c["old"], 4),
             "delta_pct": round((c["new"] - c["old"]) / abs(c["old"]) * 100, 4) if c["old"] else None, "detected_at": now,
             "source": source, "rule": "t611u_source_revision"} for c in verdict.get("changed", [])]


def revision_key(r: dict) -> tuple:
    return (r.get("date"), round(float(r.get("old_value") or 0), 6), round(float(r.get("new_value") or 0), 6))


def guard_series(path: str, name: str, existing: Dict[str, float], series) -> bool:
    """append_history_csv hook. True = write the merge; False = regression (history untouched, event recorded)."""
    series = [(d, v) for d, v in (series or []) if v is not None]
    # only downloaded source series (config ids): computed series (flows, coupons, scores) can legitimately drop rows on
    # recomputation and are not a «download»; single-point appends (scores, snapshots) are not downloads either
    if not enabled() or not existing or len(series) < 2 or name not in _STATE["raw_ids"]:
        return True
    verdict = classify(sorted(existing.items()), series)
    if verdict["state"] == HELD:
        _EVENTS.append(_event("series", "history/%s/%s" % (_STATE["ccy"], os.path.basename(path)), name, verdict, [name],
                              {"stored_value": existing[verdict["stored_last"]]}))
        return False
    if verdict["state"] == "revision":
        _REVISIONS.extend(_revision_records(name, verdict, "%s download · %s (history/%s/%s)" % (
            (_STATE["ccy"] or "").upper(), name, _STATE["ccy"], os.path.basename(path))))
    return True


def _rows_index(rows: Sequence[dict], date_field: str, value_field: str):
    vals: Dict[str, float] = {}
    counts: Dict[str, int] = {}
    for r in rows:
        d = str(r.get(date_field) or "")[:10]
        if not d:
            continue
        try:
            v = float(r.get(value_field))
        except (TypeError, ValueError):
            v = 0.0
        vals[d] = vals.get(d, 0.0) + v
        counts[d] = counts.get(d, 0) + 1
    return vals, counts


def guard_rows(archive_path: str, kind: str, new_rows: List[dict], date_field: str, value_field: str,
               source: str, series: Sequence[str], publisher_es: str, publisher_en: str) -> List[dict]:
    """Operation-level files (GBP BoE workbooks). Returns the rows to use: the archive when the download regressed."""
    stored_rows = []
    if os.path.exists(archive_path):
        with open(archive_path, encoding="utf-8") as f:
            stored_rows = json.load(f).get("rows", [])
    if not enabled():
        return new_rows
    if not new_rows:
        return new_rows
    sv, sc = _rows_index(stored_rows, date_field, value_field)
    nv, nc = _rows_index(new_rows, date_field, value_field)
    verdict = classify(sorted(sv.items()), sorted(nv.items()), sc, nc) if stored_rows else {"state": "ok"}
    if verdict["state"] == HELD:
        _EVENTS.append(_event("rows", source, kind, verdict, series,
                              {"publisher_es": publisher_es, "publisher_en": publisher_en, "date_field": date_field}))
        return stored_rows
    if verdict["state"] == "revision":
        _REVISIONS.extend(_revision_records("boe_ops_%s" % kind, verdict, source))
    if new_rows != stored_rows:
        os.makedirs(os.path.dirname(archive_path), exist_ok=True)
        with open(archive_path, "w", encoding="utf-8") as f:
            json.dump({"kind": kind, "source": source, "date_field": date_field, "value_field": value_field,
                       "rows": new_rows}, f, ensure_ascii=False, indent=0)
            f.write("\n")
    return new_rows


CONTAINERS = ("series", "derived", "series_v04")


def apply_held(blocks: Dict[str, dict], today: Optional[str] = None) -> List[dict]:
    """Mark every entry fed by a regressed source as held_source_regression (never «fresh»). Returns the incidents."""
    out = []
    for ev in _EVENTS:
        marked = []
        for bname, blk in blocks.items():
            for c in CONTAINERS:
                cont = blk.get(c) if isinstance(blk, dict) else None
                if not isinstance(cont, dict):
                    continue
                for key, e in cont.items():
                    if not isinstance(e, dict) or "status" not in e:
                        continue
                    if key not in ev["series"] and e.get("source_id") not in ev["series"]:
                        continue
                    if ev["level"] == "series" and "stored_value" in ev and (e.get("date") or "") < ev["stored_last"]:
                        e.update(value=ev["stored_value"], date=ev["stored_last"])  # the last official value kept in history/
                    e.update(status=HELD, source_regression={k: ev[k] for k in ("source", "rows_before", "rows_after", "stored_last", "new_last")},
                             note_es=ev["note_es"], note_en=ev["note_en"])
                    if ev.get("kind"):
                        e["source_regression"]["kind"] = ev["kind"]  # t614u: «disappeared»
                    if "calendar_status" in e:
                        e["calendar_status"] = HELD
                    marked.append("%s.%s.%s" % (bname, c, key))
        if ev.get("kind") == "disappeared" and not marked:
            continue  # t614u: a vanished series that feeds no published entry has nothing to hold and nothing to show
        inc = {k: v for k, v in ev.items() if k not in ("stored_value",)}
        inc["entries"] = marked
        if today:
            inc["detected_at"] = today
        out.append(inc)
    return out
