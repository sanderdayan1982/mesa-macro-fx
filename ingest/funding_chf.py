"""CHF funding stress replay with expanding, strictly prior era percentiles."""
from __future__ import annotations

import csv
from collections import deque
from datetime import date

from . import series as S


def replay(spec, spread, support_days, floor, holidays=()):
    sessions = int(spec["window"]["value"])
    minimum = int(spec["min_sessions"]["value"])
    percentiles = spec["percentiles"]["value"]
    window = deque(maxlen=sessions)
    prior, rows = [], []
    previous = "NORMAL"
    last_day = None
    n = 0
    for day, value in S.clean(spread):
        if day < spec["era_start"]["value"]:
            continue
        current = date.fromisoformat(day)
        if last_day is not None:
            from .quality import _next_bd

            if _next_bd(last_day, holidays) < current:
                window.clear()
        last_day = current
        window.append((day, value))
        n += 1
        if len(window) < sessions:
            continue
        average = round(sum(v for _, v in window) / sessions, 6)
        cuts = {key: S.percentile_value(prior, p) for key, p in percentiles.items()} if prior else {}
        thin = n < minimum
        observed_support = any(d in support_days for d, _ in window)
        level = "NORMAL"
        if cuts:
            above_p80 = value > cuts["p80"]
            if average > cuts["p80"] and average > spec["friction_floor"]["value"]:
                level = "FRICTION"
            enters = average > cuts["p97"] and average >= floor and above_p80 and observed_support
            holds = previous == "STRESS" and average >= cuts["p90"] and above_p80
            if not thin and (enters or holds):
                level = "STRESS"
        rows.append({"date": day, "daily_bps": value, "mean5_bps": average, "level": level,
                     "era_sessions": n, "era_thin": thin, "support_in_window": observed_support, **cuts})
        prior.append(average)
        previous = level
    return rows


def validation_csv(path, rows):
    import os

    tmp = str(path) + ".tmp"
    fields = ("date", "daily_bps", "mean5_bps", "level", "era_sessions", "era_thin",
              "p80", "p90", "p97", "support_in_window")
    with open(tmp, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)
