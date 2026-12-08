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
