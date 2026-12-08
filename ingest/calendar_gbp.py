"""Publication clocks for GBP reference dates."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .quality import _add_bd, _holidays


def uk_holidays(cfg: dict) -> list[str]:
    return _holidays(cfg, "uk_bank_holidays")


def sonia_freshness(last: date, now: datetime, cfg: dict) -> dict:
    """SONIA is dated by the underlying transaction day, including in IADB."""
    clock = cfg["t597u"]["sonia_clock"]
    closed = uk_holidays(cfg)
    london = ZoneInfo(clock["timezone"])
    local_now = now.astimezone(london)
    reference = _add_bd(last, 1, closed)

    def publication(day, rule):
        return datetime.combine(
            _add_bd(day, rule["business_days"], closed), time.fromisoformat(rule["time"]), london
        )

    market_due = publication(last, clock["benchmark"])
    iadb_due = publication(last, clock["iadb"])
    next_due = publication(reference, clock["iadb"])
    return {
        "status": "stale" if local_now >= next_due else "fresh",
        "age_days": max(0, (local_now.date() - last).days),
        "calendar": "boe_sonia_iadb",
        "calendar_url": clock["origin"],
        "calendar_label": "SONIA for day D: free source (IADB) at 10:00 London on the 2nd business day after D (D+1 publication is for paying licensees)",
        "published": iadb_due.date().isoformat(),
        "next_publication": next_due.date().isoformat(),
        "benchmark_publication_at": market_due.isoformat(),
        "iadb_publication_due_at": iadb_due.isoformat(),
        "next_publication_at": next_due.isoformat(),
    }


def sonia_reference_for(day: date, cfg: dict) -> date:
    """t611u §1.2: the reference date D whose SONIA appears in the free source (IADB) on ``day`` (D + 2 business days)."""
    closed = uk_holidays(cfg)
    lag = cfg["t597u"]["sonia_clock"]["iadb"]["business_days"]
    reference = day - timedelta(days=1)
    while _add_bd(reference, lag, closed) > day or reference.weekday() >= 5 or reference.isoformat() in closed:
        reference -= timedelta(days=1)
    return reference


def weekly_report_publication(reference: date, cfg: dict) -> date:
    """Expected publication of the Wednesday edition: the next England and Wales business day, unless the BoE
    Christmas/New Year table says otherwise (t603u)."""
    clock = cfg["t597u"]["weekly_report_clock"]
    listed = clock.get("exceptions", {}).get(reference.isoformat())
    if listed:
        return date.fromisoformat(listed["published"])
    return _add_bd(reference, clock["release_business_days"], uk_holidays(cfg))


def weekly_report_lag(last: str | None, today: date, cfg: dict) -> dict:
    """Latest published Wednesday edition and the end of its IADB grace period."""
    clock = cfg["t597u"]["weekly_report_clock"]
    closed = uk_holidays(cfg)
    reference = today - timedelta(days=(today.weekday() - clock["reference_weekday"]) % 7)
    published = weekly_report_publication(reference, cfg)
    while published > today:
        reference -= timedelta(weeks=1)
        published = weekly_report_publication(reference, cfg)
    deadline = _add_bd(published, clock["iadb_margin_business_days"], closed)
    current = bool(last and last >= reference.isoformat())
    return {
        "status": "CURRENT" if current else "WITHIN_MARGIN" if today <= deadline else "LAG",
        "reference_date": reference.isoformat(),
        "published": published.isoformat(),
        "iadb_grace_through": deadline.isoformat(),
        "latest_iadb_observation": last,
        "origin": clock["origin"],
    }


def weekly_report_freshness(last: date, today: date, cfg: dict) -> dict:
    """The first edition after the observation sets its expiry, even if later editions are pending."""
    clock = cfg["t597u"]["weekly_report_clock"]
    closed = uk_holidays(cfg)
    days_to_reference = (clock["reference_weekday"] - last.weekday()) % 7 or 7
    next_reference = last + timedelta(days=days_to_reference)
    published = weekly_report_publication(last, cfg)
    next_publication = weekly_report_publication(next_reference, cfg)
    deadline = _add_bd(next_publication, clock["iadb_margin_business_days"], closed)
    status = "fresh" if today <= deadline else "stale"
    return {"status": status, "calendar_status": status, "calendar_url": clock["origin"],
            "published": published.isoformat(), "next_publication": next_publication.isoformat(),
            "iadb_grace_through": deadline.isoformat()}


def osf_publications(cfg: dict) -> dict[str, str]:
    """Observations are labelled by the start of the maintenance period."""
    spec = cfg["t597u"]["events"]["osf"]
    result = {}
    for previous, following in zip(spec["period_starts"], spec["period_starts"][1:]):
        start = date.fromisoformat(following)
        first_wednesday = start + timedelta(days=(2 - start.weekday()) % 7)
        published = first_wednesday + timedelta(weeks=spec["release_wednesday"] - 1)
        result[previous] = published.isoformat()
    return result


def event_schedules(cfg: dict, apf: dict, today: str) -> dict:
    """An explicit BoE pause is a readable calendar with no scheduled auctions."""
    spec = cfg["t597u"]["events"]
    route = spec["apf_sales"]
    paused = route["paused_from"] <= today
    ahead = apf.get("apf_maturity_dates")
    if ahead is None:
        ahead = [day for day, value in apf.get("apf_redemptions_ahead", []) if value > 0]
    osf = osf_publications(cfg)
    return {
        "apf_auctions": {"dates": [], "verified": paused},
        "apf_maturities": {"dates": ahead, "verified": apf.get("apf_profile_verified", bool(ahead))},
        "osf_maintenance": {"dates": sorted(osf.values()), "verified": bool(osf)},
        "ctrf_activations": {"dates": spec["ctrf"]["announced_operations"], "verified": True},
    }


def apply_osf_calendar(cfg: dict, entry: dict, today: date) -> None:
    releases = osf_publications(cfg)
    day = entry.get("date")
    entry.update(role="reference_monthly", layer_block="B", display_only=True,
                 reference_period="maintenance_period", origin=cfg["t597u"]["events"]["osf"]["origin"])
    if day is None:
        return
    published = releases.get(day)
    next_release = min((d for ref, d in releases.items() if ref > day), default=None)
    entry.update(status="reference", calendar_status="fresh" if next_release and today.isoformat() <= next_release else "stale",
                 published=published, next_publication=next_release)
    if next_release is None:
        entry.update(calendar_unknown=True, calendar_unknown_en="OSF maintenance period publication schedule unavailable")


def market_yield_clock(cfg: dict, day: str, now: datetime, *, iadb=False) -> dict:
    spec = cfg["t597u"]["price_transmission"]
    if iadb:
        spec = spec["iadb_gilt"]
    london = ZoneInfo(cfg["timezone_source"])
    closed = uk_holidays(cfg)
    ref = date.fromisoformat(day)
    released = _add_bd(ref, spec["release_business_days"], closed)
    following = _add_bd(released, 1, closed)
    grace_date = _add_bd(following, spec["margin_business_days"], closed)
    cut = time.fromisoformat(spec["release_time"])
    deadline = datetime.combine(grace_date, cut, london)
    status = "stale" if now >= deadline else "fresh"
    return {
        "calendar": "boe_iadb_gilt" if iadb else "boe_yield_curve",
        "calendar_url": spec["origin"],
        "published": released.isoformat(),
        "next_publication": following.isoformat(),
        "next_publication_at": datetime.combine(following, cut, london).isoformat(),
        "grace_through_at": deadline.isoformat(),
        "status": status,
        "calendar_status": status,
    }


def upcoming(cfg, schedules, now):
    from calendar import monthrange

    london = ZoneInfo(cfg["timezone_source"])
    operator = ZoneInfo(cfg["timezone_operator"])
    today = now.astimezone(london).date()
    month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
    end = month.replace(day=monthrange(month.year, month.month)[1])
    t = cfg["t597u"]
    plan = t["calendar"]
    closed = uk_holidays(cfg)
    rows = []

    def add(day, title, kind, origin, at=None, tentative=False, **meta):
        if today <= day <= end:
            item = {"date": day.isoformat(), "title": title, "title_en": title, "type": kind,
                    "impact": "HIGH" if kind == "central_bank" else "MEDIUM",
                    "source_url": origin, "days_until": (day - today).days, "tentative": tentative, **meta}
            if at:
                local = datetime.combine(day, time.fromisoformat(at), london)
                item["time_local"] = local.strftime("%H:%M London")
                item["time_wat"] = local.astimezone(operator).strftime("%H:%M WAT")
            rows.append(item)

    for d in cfg["calendar"]["mpc_decision_dates_2026"] + cfg["calendar"]["mpc_decision_dates_2027_provisional"]:
        title = "MPC decision, Summary and minutes"
        if d in cfg["calendar"]["mpc_mpr_dates_2026"]:
            title += " and Monetary Policy Report"
        add(date.fromisoformat(d), title, "central_bank", plan["mpc_origin"], "12:00", tentative=True)
    for d, settle in plan["iltr"].items():
        add(date.fromisoformat(d), "Indexed Long-Term Repo", "central_bank", plan["iltr_origin"], settlement_date=settle)
    for d, maturity in plan["str"].items():
        add(date.fromisoformat(d), "Short-Term Repo", "central_bank", plan["str_origin"],
            settlement_date=d, maturity_date=maturity)
    ons = t["reference_releases"]["ons_psf"]
    for day in ons["dates"].values():
        add(date.fromisoformat(day), "ONS Public Sector Finances", "fiscal",
            plan["ons"].get(day, ons["origin"]), ons["time"])
    for day in schedules.get("bill_tender", {}).get("dates", []):
        add(date.fromisoformat(day), "DMO Treasury bill tender", "fiscal", plan["bill_origin"])
    for day in schedules.get("bill_maturity", {}).get("dates", []):
        add(date.fromisoformat(day), "Treasury bill maturities", "fiscal", plan["bill_origin"])
    for day in schedules.get("apf_maturities", {}).get("dates", []):
        add(date.fromisoformat(day), "APF gilt maturities", "central_bank", t["events"]["apf_maturities"]["origin"])
    day = today
    while day <= end:
        key = day.isoformat()
        if key in closed:
            add(day, "UK bank holiday", "holiday", cfg["calendar"]["uk_bank_holidays_source"])
        elif day.weekday() < 5:
            clock = t["sonia_clock"]
            # t611u §1.2: the SONIA for day D reaches the free source (IADB) at 10:00 London on the second business day after D;
            # the 09:00 D+1 benchmark publication is for paying licensees and is not listed.
            reference = sonia_reference_for(day, cfg)
            add(day, "SONIA for %s in the free source (IADB, D+2 business days)" % reference.isoformat(), "rates", clock["origin"],
                clock["iadb"]["time"], reference_date=reference.isoformat())
            if day.weekday() == 3:
                add(day, "BoE Weekly Report (Wednesday positions)", "central_bank", plan["weekly_origin"],
                    tentative=key in plan["tentative_weekly"])
                if key > plan["str_verified_through"] and key not in plan["str"]:
                    add(day, "Short-Term Repo", "central_bank", t["funding"]["operations_origin"],
                        tentative=True, settlement_date=key)
        day += timedelta(days=1)
    notice = t["events"]["apf_sales"]
    return sorted(rows, key=lambda row: (row["date"], row.get("time_local", ""), row["title"])), {
        "apf": {"label_en": "No operations scheduled (paused, Market Notice 17-Sep-2026)", "source_url": notice["origin"]},
        "dmo": {"label_en": "Future gilt auctions and bill tenders pending DMO calendar access",
                "source_url": plan["bill_origin"]},
    }
