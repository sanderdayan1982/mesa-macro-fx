"""JPY funding from observed BoJ TONA, CDF rates and documented BoJ operations."""
from __future__ import annotations

from collections import deque
from datetime import date

from . import series as S
from .ops_jpy import _jgb_bucket, adjacent_session, holidays


def support_days(cfg: dict, final: dict, ops: list) -> set:
    """Positive CLF use or allotted JGB purchases off the official offer schedule."""
    days = {day for day, value in final.get("clf_new", []) if value > 0}
    days.update(day for day, value in final.get("loans", []) if value > 0)
    plan = cfg["t581u"]["purchase_plan"]
    for op in ops:
        day = op["date"]
        if op["kind"] != "jgb_purch" or not (op.get("allotted") or 0) > 0:
            continue
        if plan["from"] <= day <= plan["through"]:
            segment = _jgb_bucket(op.get("instrument_jp", ""), op.get("instrument_en", ""))
            if segment:
                segment = segment.removeprefix("jgb_purch_")
            if segment in plan["dates"] and day[5:] not in plan["dates"][segment]:
                days.add(day)
    return days


def replay(cfg: dict, spread, support=()) -> list:
    spec = cfg["t581u"]["funding"]
    floor = cfg["t581u"]["pending"]["funding_stress_absolute_floor_bps"]["value"]
    n = spec["window"]["value"]
    minimum = spec["min_sessions"]["value"]
    closed = holidays(cfg)
    window = deque(maxlen=n)
    history, rows = [], []
    stress = False
    previous = None
    for day, value in S.clean(spread):
        if day < spec["era_start"]["value"]:
            continue
        current = date.fromisoformat(day)
        if previous and current != adjacent_session(previous, 1, closed):
            # The BoJ calendar is only used for years with an explicit holiday schedule.
            # The earlier official archive supplies the ordered published session grid.
            if f"jp_holidays_{current.year}" in cfg.get("calendar", {}):
                stress = False
                window.clear()
        previous = current
        window.append((day, value))
        count = len(rows) + 1
        mean = round(sum(v for _, v in window) / n, 6) if len(window) == n else None
        observed_support = any(d in support for d, _ in window)
        cuts = {key: S.percentile_value(history, p) for key, p in spec["percentiles"]["value"].items()}
        level = "NORMAL"
        if mean is not None and history and count >= minimum:
            p80, p90, p97 = cuts["p80"], cuts["p90"], cuts["p97"]
            friction = mean > p80 and mean > spec["friction_floor"]["value"]
            if stress:
                stress = mean >= p90 and value > p80
            else:
                stress = mean > p97 and mean >= floor and value > p80 and observed_support
            level = "STRESS" if stress else "FRICTION" if friction else "NORMAL"
        rows.append(dict(date=day, daily_bps=value, mean5_bps=mean, level=level,
                         era_sessions=count, era_thin=count < minimum, support_in_window=observed_support, **cuts))
        if mean is not None:
            history.append(mean)
    return rows


def band_cuts(cfg: dict, width_bps: float) -> dict:
    pending = cfg["t581u"]["pending"]
    offsets = {
        "floor_leak_low": pending["funding_band_lower_leak_offset_bps"]["value"],
        "floor_leak_watch_low": pending["funding_band_lower_watch_offset_bps"]["value"],
        "watch": pending["funding_band_upper_watch_offset_bps"]["value"],
        "stress": pending["funding_stress_absolute_floor_bps"]["value"],
    }
    return {key: offset / width_bps for key, offset in offsets.items()}


def band_level(value: float, cuts: dict) -> str:
    if value <= cuts["floor_leak_low"]:
        return "FLOOR LEAK"
    if value <= cuts["floor_leak_watch_low"]:
        return "FLOOR LEAK WATCH"
    if value >= cuts["stress"]:
        return "STRESS"
    return "WATCH" if value >= cuts["watch"] else "NORMAL"
