"""t589u · CAD: the BoC weekly layer (central_bank.json) must not lag the latest weekly date published in Valet.

Rule (order t589u, margin from config sources.valet.params.bc_layer_lag_margin_business_days, origin in the same block):
  - layer date >= Valet latest date                      -> OK
  - layer behind, last successful Valet check of the layer
    (central_bank.valet_checked_at) <= margin business days old -> OK (Valet published after the last check)
  - otherwise                                             -> LAG (fail)
Business days: Mon–Fri outside calendar.ca_market_holidays* (official list already in config/cad.json)."""
from __future__ import annotations
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from .quality import _holidays

LAYER_SERIES = ("reserves", "liquidity_repos")


def business_days_between(d0: date, d1: date, hol: List[str]) -> int:
    """business days in (d0, d1]"""
    n, d = 0, d0
    while d < d1:
        d += timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in hol:
            n += 1
    return n


def check(cb: dict, valet_latest: Dict[str, Optional[str]], cfg: dict, now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    margin = int(cfg["sources"]["valet"]["params"]["bc_layer_lag_margin_business_days"])
    hol = _holidays(cfg)
    ser = cb.get("series") or {}
    chk = cb.get("valet_checked_at")
    out = {"ok": True, "margin_business_days": margin, "valet_checked_at": chk, "rows": []}
    for key in LAYER_SERIES:
        s = ser.get(key) or {}
        sid, ld = s.get("source_id"), s.get("date")
        vd = valet_latest.get(sid)
        row = {"series": key, "id": sid, "layer_date": ld, "valet_date": vd, "status": "OK"}
        if vd and (not ld or ld < vd):
            age = None
            if chk:
                age = business_days_between(datetime.fromisoformat(chk).astimezone(timezone.utc).date(), now.astimezone(timezone.utc).date(), hol)
            row["check_age_business_days"] = age
            if age is None or age > margin:
                row["status"] = "LAG"
                out["ok"] = False
            else:
                row["status"] = "WITHIN_MARGIN"
        out["rows"].append(row)
    return out
