"""Official JPY events and BoJ purchase settlement schedules."""
from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from .event_freshness import schedule
from .ops_jpy import adjacent_session, holidays


def purchase_schedules(cfg):
    plan = cfg["t581u"]["purchase_plan"]
    year = plan["from"][:4]
    closed = holidays(cfg)
    out = {}
    combined = []
    for segment, dates in plan["dates"].items():
        rows = [{"date": adjacent_session(date.fromisoformat(f"{year}-{day}"), 1, closed).isoformat()}
                for day in dates]
        out["boj_purchase_" + segment] = schedule(rows, "date")
        combined.extend(rows)
    out["boj_purchase_all"] = schedule(combined, "date")
    return out


def upcoming(cfg, blocks, now):
    tokyo = now.astimezone(ZoneInfo("Asia/Tokyo"))
    today = tokyo.date()
    end = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
    end = end.replace(day=monthrange(end.year, end.month)[1])
    first_day, last_day = today.isoformat(), end.isoformat()
    t = cfg["t581u"]
    rows = []

    def add(day, title, kind, origin, time="", **metadata):
        if first_day <= day <= last_day:
            rows.append({"date": day, "title": title, "title_en": title, "time_local": time,
                         "type": kind, "impact": "HIGH" if kind == "central_bank" else "MEDIUM",
                         "source_url": origin, "days_until": (date.fromisoformat(day)-today).days, **metadata})

    decision = "no fixed time (on conclusion, usually around midday JST)"
    mpm = t["events"]["mpm"]
    for meeting in mpm["dates"]:
        add(meeting[0], "BoJ Monetary Policy Meeting", "central_bank", mpm["origin"])
        add(meeting[-1], "BoJ Monetary Policy Meeting decision", "central_bank", mpm["origin"], decision)
        add(meeting[-1], "BoJ governor’s press conference", "central_bank", mpm["origin"])
    for event in blocks.get("fiscal", {}).get("auction_announcements", []):
        add(event["date"], "MoF auction · " + event["issue"], "fiscal", event["source_url"],
            settlement_date=event.get("settlement_date"),
            tentative=bool(event.get("tentative") or not event.get("settlement_date")))
    plan = t["purchase_plan"]
    offers = {}
    for segment, dates in plan["dates"].items():
        for day in dates:
            offers.setdefault(plan["from"][:4] + "-" + day, []).append(segment)
    closed = holidays(cfg)
    for day, segments in offers.items():
        settlement = adjacent_session(date.fromisoformat(day), 1, closed).isoformat()
        add(day, "BoJ outright JGB purchase offers", "central_bank", plan["origin"],
            segments=segments, settlement_date=settlement, tentative=True)
    releases = t["portfolio"]["release_calendar"]
    for day in sorted(set(releases["dates"].values())):
        add(day, "MoF weekly portfolio flows", "portfolio_flows", releases["origin"], t["portfolio"]["time_jst"]+" JST")
    for month in (today, end):
        last = month.replace(day=monthrange(month.year, month.month)[1])
        official = adjacent_session(last+timedelta(days=1), -1, closed)
        add(official.isoformat(), "MoF monthly foreign exchange intervention total", "fiscal", t["events"]["mof_monthly"]["origin"])
        if month.month % 2 == 0:
            pay = adjacent_session(month.replace(day=16), -1, closed)
            add(pay.isoformat(), "Regular public pension payment", "fiscal", t["events"]["pension"]["origin"])
    next_plan = plan["next_release"]
    add(next_plan["date"], "BoJ publication of next quarterly JGB purchase schedule", "central_bank",
        next_plan["origin"], next_plan["time"])
    return sorted(rows, key=lambda row: row["date"])
