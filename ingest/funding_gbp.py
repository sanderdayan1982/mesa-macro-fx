"""GBP funding from date-matched SONIA and Bank Rate."""
from collections import deque
from datetime import date, timedelta

from . import series as S
from .calendar_gbp import uk_holidays
from .quality import _next_bd


def replay(cfg, spread, support=(), *, proposed_floor=False, use_approved_floor=False):
    """Reproduce t597u by default or apply the approved t598u floor for voting."""
    spec = cfg["t597u"]["funding"]
    approved = cfg["t597u"]["pending"]["stress_abs_floor_bps"]
    floor = approved["value"]
    floor_enabled = proposed_floor or use_approved_floor and approved["status"] == "aprobado"
    closed = uk_holidays(cfg)
    window = deque(maxlen=spec["window"]["value"])
    prior, rows = [], []
    last_day, stress = None, False
    for day, value in S.clean(spread):
        if day < spec["era_start"]["value"]:
            continue
        current = date.fromisoformat(day)
        if last_day and current != _next_bd(last_day, closed):
            window.clear()
            stress = False
        last_day = current
        window.append((day, value))
        count = len(rows) + 1
        thin = count < spec["min_sessions"]["value"]
        avg = round(sum(v for _, v in window) / len(window), 6) if len(window) == window.maxlen else None
        cuts = {key: S.percentile_value(prior, p) for key, p in spec["percentiles"]["value"].items()}
        support_seen = any(d in support for d, _ in window)
        friction = False
        if avg is not None and prior and not thin:
            p80, p90, p97 = (cuts[key] for key in ("p80", "p90", "p97"))
            friction = avg > p80 and avg > spec["friction_floor_bps"]["value"]
            if stress:
                stress = avg >= p90 and value > p80
            else:
                stress = floor_enabled and avg > p97 and avg >= floor and value > p80 and support_seen
                if use_approved_floor:
                    stress = stress and value >= floor
        rows.append(dict(date=day, daily_bps=value, mean5_bps=avg, era_sessions=count, era_thin=thin,
                         support_in_window=support_seen, level="STRESS" if stress else "FRICTION" if friction else "NORMAL",
                         **cuts))
        if avg is not None:
            prior.append(avg)
    return rows


def support_days(ctrf_stock, ctrf_flows, verified_extra_operations=()):
    """Positive BoE weekly CTRF stock is dated only to the observed Wednesday."""
    days = {day for day, value in ctrf_stock if value > 0}
    days.update(day for day, value in ctrf_flows if value > 0)
    days.update(verified_extra_operations)
    return days


def band_cuts(cfg, width_bps):
    offsets = cfg["t597u"]["pending"]
    return {
        "floor_leak_low": offsets["lower_leak_bps"]["value"] / width_bps,
        "floor_leak_watch_low": offsets["lower_watch_bps"]["value"] / width_bps,
        "watch": offsets["upper_watch_bps"]["value"] / width_bps,
        "stress": offsets["stress_abs_floor_bps"]["value"] / width_bps,
    }


def band_level(value, cuts):
    if value <= cuts["floor_leak_low"]:
        return "FLOOR LEAK"
    if value < cuts["floor_leak_watch_low"]:
        return "FLOOR LEAK WATCH"
    if value >= cuts["stress"]:
        return "STRESS"
    return "WATCH" if value >= cuts["watch"] else "NORMAL"


def weekly_changes(stock):
    return [(cur, round(value - old, 4))
            for (prev, old), (cur, value) in zip(stock, stock[1:])
            if date.fromisoformat(cur) - date.fromisoformat(prev) == timedelta(days=7)]
