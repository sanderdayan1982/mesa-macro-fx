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
        "calendar_label": "SONIA reference date · benchmark T+1 09:00 · IADB T+2 by 10:00 London",
        "published": iadb_due.date().isoformat(),
        "next_publication": next_due.date().isoformat(),
        "benchmark_publication_at": market_due.isoformat(),
        "iadb_publication_due_at": iadb_due.isoformat(),
        "next_publication_at": next_due.isoformat(),
    }


def weekly_report_lag(last: str | None, today: date, cfg: dict) -> dict:
    """Latest published Wednesday edition and the end of its IADB grace period."""
    clock = cfg["t597u"]["weekly_report_clock"]
    closed = uk_holidays(cfg)
    reference = today - timedelta(days=(today.weekday() - clock["reference_weekday"]) % 7)
    published = _add_bd(reference, clock["release_business_days"], closed)
    if published > today:
        reference -= timedelta(weeks=1)
        published = _add_bd(reference, clock["release_business_days"], closed)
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
    maturity_dates = set(spec["apf_maturities"]["verified_dates"])
    ahead = apf.get("apf_redemptions_ahead", [])
    maturity_dates.update(day for day, _ in ahead)
    osf = osf_publications(cfg)
    return {
        "apf_auctions": {"dates": [], "verified": paused},
        "apf_maturities": {"dates": sorted(maturity_dates), "verified": bool(ahead)},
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
