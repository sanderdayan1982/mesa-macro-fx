"""CHF funding stress replay with expanding, strictly prior era percentiles."""
from __future__ import annotations

import csv
from collections import deque
from datetime import date

from . import series as S
from .quality import _next_bd


def replay(spec, spread, support_days, floor, holidays=(), *, ceiling_spread=None, crisis_days=None):
    sessions = int(spec["window"]["value"])
    minimum = int(spec["min_sessions"]["value"])
    percentiles = spec["percentiles"]["value"]
    window = deque(maxlen=sessions)
    prior, rows = [], []
    previous = "NORMAL"
    last_day = None
    n = 0
    ceiling_spread = ceiling_spread or {}
    consecutive = 0
    for day, value in S.clean(spread):
        if day < spec["era_start"]["value"]:
            continue
        current = date.fromisoformat(day)
        was_crisis = previous == "CRISIS"
        if last_day is not None and _next_bd(last_day, holidays) != current:
            window.clear()
            previous = "NORMAL"
            consecutive = 0
        last_day = current
        window.append((day, value))
        n += 1
        ceiling = ceiling_spread.get(day)
        consecutive = consecutive + 1 if ceiling is not None and value >= ceiling else 0
        crisis = crisis_days is not None and consecutive >= crisis_days
        average = round(sum(v for _, v in window) / sessions, 6) if len(window) == sessions else None
        if average is None and not crisis and not was_crisis:
            continue
        cuts = {key: S.percentile_value(prior, p) for key, p in percentiles.items()} if prior else {}
        thin = n < minimum
        observed_support = any(d in support_days for d, _ in window)
        level = "NORMAL"
        if average is not None and cuts:
            above_p80 = value > cuts["p80"]
            if average > cuts["p80"] and average > spec["friction_floor"]["value"]:
                level = "FRICTION"
            enters = average > cuts["p97"] and average >= floor and above_p80 and observed_support
            holds = previous == "STRESS" and average >= cuts["p90"] and above_p80
            if not thin and average >= floor and (enters or holds):
                level = "STRESS"
        if crisis:
            level = "CRISIS"
        rows.append({"date": day, "daily_bps": value, "mean5_bps": average, "level": level,
                     "era_sessions": n, "era_thin": thin, "support_in_window": observed_support,
                     "crisis_3d": crisis, "ceiling_spread_bps": ceiling, **cuts})
        if average is not None:
            prior.append(average)
        previous = level
    return rows


def validation_csv(path, rows):
    import os

    tmp = str(path) + ".tmp"
    fields = ("date", "daily_bps", "mean5_bps", "level", "era_sessions", "era_thin",
              "p80", "p90", "p97", "support_in_window", "crisis_3d", "ceiling_spread_bps")
    with open(tmp, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)
