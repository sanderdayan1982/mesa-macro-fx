"""Freshness of every published series, one by one (lote 1, orden de Sander, 26-dic-2026).

The block badges of /mesa/ answer «did the block refresh?»; a block can be fresh with one of its sources silent for weeks (France in the
euro-area flow since 2026-10-21). This module looks at each series on its own rhythm (config/series_freshness.json) and publishes the counts
and the names in quality.json → series_freshness. It never changes a value, a status or a vote."""
from __future__ import annotations
import json
import os
from datetime import date, timedelta
from typing import Dict, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIOD_MONTHS = {"monthly": 1, "quarterly": 3, "annual": 12}
SOURCE_SILENT = ("unavailable", "stale", "degraded")


def _day(s) -> Optional[date]:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _period_end(d: date, freq: str) -> date:
    n = PERIOD_MONTHS.get(freq)
    if not n or d.day != 1:
        return d
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1) - timedelta(days=1)


def measure(ccy: str, blocks: Dict[str, dict], withheld: Optional[list] = None, today: Optional[date] = None, cfg: Optional[dict] = None) -> dict:
    """{total, on_time, waiting_official, events, late, late_series: [...]}; total = on_time + waiting_official + events + late"""
    today = today or date.today()
    if cfg is None:
        with open(os.path.join(ROOT, "config", "series_freshness.json"), encoding="utf-8") as f:
            cfg = json.load(f)
    limits, events = cfg["limits_days"], set((cfg.get("events") or {}).get(ccy.lower()) or [])
    n = {"on_time": 0, "waiting_official": 0, "events": 0}
    late = []
    for bname, b in blocks.items():
        for box in ("series", "derived"):
            for k, e in ((b or {}).get(box) or {}).items():
                d = _day(e.get("date")) if isinstance(e, dict) and e.get("value") is not None else None
                lim = limits.get((e or {}).get("frequency")) if d else None
                if lim is None:
                    continue
                age = (today - _period_end(d, e["frequency"])).days
                nxt = _day(e.get("next_publication"))
                if k in events:
                    n["events"] += 1
                elif age <= lim:
                    n["on_time"] += 1
                elif nxt and nxt >= today:
                    n["waiting_official"] += 1
                else:
                    late.append({"block": bname, "key": k, "label": e.get("label_en") or e.get("label") or k, "date": d.isoformat(), "age_days": age, "limit_days": lim,
                                 "reason": "no new print from the source"})
        gap = (b or {}).get("coverage_gap") or {}
        for iss, d in sorted((gap.get("issuers") or {}).items()):
            late.append({"block": bname, "key": "issuance_%s" % iss, "label": "%s auction results" % iss, "date": d, "age_days": (today - date.fromisoformat(d)).days,
                         "limit_days": None, "reason": "source not reachable; out of the flow on both sides" + ("" if gap.get("votes") else "; the layer does not vote")})
    for w in withheld or []:
        d = _day(w.get("date"))
        if d and w.get("status") in SOURCE_SILENT and w.get("key") not in events and not any(x["block"] == w["block"] and x["key"] == w["key"] for x in late):
            late.append({"block": w["block"], "key": w["key"], "label": w.get("label_en") or w.get("label") or w["key"], "date": d.isoformat(), "age_days": (today - d).days,
                         "limit_days": None, "reason": "held back: late against its official calendar"})
    late.sort(key=lambda x: (-x["age_days"], x["key"]))
    return {"measured_on": today.isoformat(), "total": sum(n.values()) + len(late), **n, "late": len(late), "late_series": late}
