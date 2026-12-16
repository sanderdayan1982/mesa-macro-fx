"""Apply operation schedules before the publication gate and quality summary."""
from datetime import date, timedelta

from .quality import _add_bd, _holidays

UNKNOWN = {
    "calendar_unknown": True,
    "calendar_unknown_text": "Calendario oficial de operaciones no verificable",
    "calendar_unknown_en": "Official operations schedule could not be verified",
}


def apply(cfg, blocks, schedules, today):
    """Return the schedule notices indexed by full series path for quality.json."""
    policy = cfg.get("event_freshness") or {}
    holidays = _holidays(cfg, policy["holidays"]) if policy.get("holidays") else []
    notices = {}
    for path, spec in policy.get("series", {}).items():
        block, container, key = path.split(".")
        entry = ((blocks.get(block) or {}).get(container) or {}).get(key)
        if not isinstance(entry, dict):
            continue
        gbp = cfg.get("currency") == "GBP"
        if gbp and entry.get("reference_period") == "maintenance_period":
            if entry.get("calendar_unknown"):
                notices[path] = dict(UNKNOWN)
            continue
        entry.pop("scheduled_event_overdue", None)
        for field in UNKNOWN:
            entry.pop(field, None)
        schedule = schedules.get(spec.get("schedule")) or {}
        try:
            dates = [date.fromisoformat(day) for day in schedule.get("dates", [])]
        except (TypeError, ValueError):
            dates = []
        verified = schedule.get("verified") if gbp else bool(dates) and schedule.get("verified")
        last = entry.get("date")
        try:
            observation = date.fromisoformat(last)
        except (TypeError, ValueError):
            observation = None
        missed = []
        if gbp and spec.get("schedule") == "apf_maturities":
            history = entry.get("history") or {}
            recorded = {day for day, value in zip(history.get("dates", []), history.get("values", []))
                        if value is not None and value > 0}
            if observation and entry.get("value", 0) > 0:
                recorded.add(last)
            missed = [day.isoformat() for day in dates if day.isoformat() not in recorded
                      and _add_bd(day, policy["margin"]["business_days"], holidays) < today]
            if missed:
                entry.update(status="stale", calendar_status="stale", next_publication=min(missed),
                             scheduled_event_overdue=True)
            elif not recorded:
                del blocks[block][container][key]
            else:
                # t611u §3 (+ t618u): an event series, not «fresh» — the last APF maturity with the next official one after it,
                # from the BoE APF maturity profile (official schedule, never derived)
                last_recorded = max(recorded)
                ahead = sorted(day.isoformat() for day in dates if day.isoformat() > last_recorded)
                entry.update(status="reference", calendar_status="reference", frequency="event", event_series=True)
                if ahead:
                    entry.update(next_publication=ahead[0], next_event_date=ahead[0], next_event_origin=spec.get("origin"),
                                 next_event_es="próximo vencimiento oficial del APF: %s (perfil de vencimientos del APF, BoE)" % ahead[0],
                                 next_event_en="Next official APF maturity: %s (BoE APF maturity profile)" % ahead[0])
                else:
                    for field in ("next_publication", "next_event_date", "next_event_origin", "next_event_es", "next_event_en"):
                        entry.pop(field, None)
            if not verified:
                notices[path] = dict(UNKNOWN)
                if recorded or missed:
                    entry.update(UNKNOWN)
            continue
        if verified and (observation or gbp and spec.get("schedule") == "ctrf_activations"):
            missed = [day.isoformat() for day in dates
                      if (observation is None or observation < day)
                      and (_add_bd(day, policy["margin"]["business_days"], holidays) < today if gbp
                           else _add_bd(day, policy["margin"]["business_days"], holidays) <= today)]
        if gbp and missed and observation is None:
            entry.update(status="stale", calendar_status="stale", next_publication=min(missed), scheduled_event_overdue=True)
        if not verified:
            entry.update(UNKNOWN)
            notices[path] = dict(UNKNOWN)
        if not observation or entry.get("status") not in ("fresh", "source_current", "stale", "reference"):
            continue
        was_stale = entry.get("calendar_status") == "stale"
        if entry.get("status") == "stale" and not was_stale:
            continue  # An explicit non-calendar withholding reason still applies.
        if entry.get("withheld_cause"):
            continue
        if entry.get("status") == "reference":
            continue
        if missed or was_stale:
            entry["status"] = entry["calendar_status"] = "stale" if missed else "fresh"
            entry.pop("next_publication", None)
        if missed:
            entry["next_publication"] = min(missed)
            entry["scheduled_event_overdue"] = True
        if was_stale != bool(missed) and isinstance(entry.get("confidence"), (int, float)):
            nominal = cfg.get("status_rules", {}).get("nominal_period_days", {}).get(entry.get("frequency"), 7)
            penalty = 15 if missed or (entry.get("age_days") or 0) <= 3 * nominal else 30
            entry["confidence"] = max(0, min(100, entry["confidence"] + (-penalty if missed else penalty)))
    return notices


def schedule(rows, *fields, verified=True):
    dates = set()
    for row in rows:
        for field in fields:
            try:
                dates.add(date.fromisoformat(row.get(field)).isoformat())
            except (ValueError, TypeError):
                continue
    return {"dates": sorted(dates), "verified": bool(dates) and verified}



def japanese_auctions(rows):
    return {
        key: schedule([row for row in rows if row.get("tenor") in tenors], "date")
        for key, tenors in (("10y", {"10y"}), ("30y", {"30y"}), ("superlong", {"20y", "30y", "40y"}))
    }


def new_zealand_tenders(tender_rows, listings, bonds):
    from .ops_nzd_t557u import week_end

    records = {
        kind: (listings.get(kind) or []) + [
            {"tender": row.get("tender_date"), "settlement": row.get("settlement_date"),
             "maturity": row.get("maturity")}
            for row in tender_rows if row.get("kind") == kind
        ]
        for kind in ("tbill", "bond")
    }
    bills, bonds_tenders = records["tbill"], records["bond"]
    bills_verified, bonds_verified = bool(listings.get("tbill")), bool(listings.get("bond"))
    result = {
        "bill_tender": schedule(bills, "tender", verified=bills_verified),
        "bond_tender": schedule(bonds_tenders, "tender", verified=bonds_verified),
        "all_tender": schedule(bills + bonds_tenders, "tender", verified=bills_verified and bonds_verified),
        "all_settled": schedule(bills + bonds_tenders, "settlement", verified=bills_verified and bonds_verified),
        "bill_maturity": schedule(bills, "maturity", verified=bills_verified),
        "bond_maturity": schedule(bonds, "maturity"),
        "bill_net": schedule(bills, "maturity", "settlement", verified=bills_verified),
        "bill_issue_week": schedule(bills, "settlement", verified=bills_verified),
        "bond_issue_week": schedule(bonds_tenders, "settlement", verified=bonds_verified),
    }
    result["bill_net_week"] = dict(result["bill_net"])
    for key in ("bill_issue_week", "bond_issue_week", "bill_net_week"):
        result[key]["dates"] = sorted({week_end(d) for d in result[key]["dates"]})
    return result


def canadian_operations(groups, available):
    term = groups.get("term_repo", [])
    rg = groups.get("rgam", [])
    issuance = [
        {"issue": row.get(prefix + "_ISSUE_DATE"), "maturity": row.get(prefix + "_MATURITY_DATE")}
        for key, prefix in (("tbill", "AUC_TBILL"), ("bond", "AUC_BOND"))
        for row in groups.get(key, [])
    ]
    return {
        "term_settled": schedule(term, "TR_SETTLEMENT_DATE", verified="term_repo" in available),
        "term_matured": schedule(term, "TR_MATURITY_DATE", verified="term_repo" in available),
        "term_net": schedule(term, "TR_SETTLEMENT_DATE", "TR_MATURITY_DATE", verified="term_repo" in available),
        "rg_matured": schedule(rg, "AUC_RGAM_MATURITY_DATE", verified="rgam" in available),
        "rg_settled": schedule(rg, "AUC_RGAM_SETTLEMENT_DATE", verified="rgam" in available),
        "rg_auction": schedule(rg, "AUC_RGAM_AUCTION_DATE", verified="rgam" in available),
        "private_issued": schedule(issuance, "issue", verified={"tbill", "bond"} <= available),
        "private_matured": schedule(issuance, "maturity", verified={"tbill", "bond"} <= available),
        # reparación 3 (16-dic-2026): vencimientos separados por instrumento (BoC Valet AUC_BOND_RESULTS / AUC_TBILL_RESULTS,
        # campo *_MATURITY_DATE) y operaciones overnight OR/ORR (fechas de operación y vencimiento publicadas por el BoC).
        "bond_matured": schedule(groups.get("bond", []), "AUC_BOND_MATURITY_DATE", verified="bond" in available),
        "tbill_matured": schedule(groups.get("tbill", []), "AUC_TBILL_MATURITY_DATE", verified="tbill" in available),
        "overnight_ops": schedule(groups.get("or", []) + groups.get("orr", []), "OR_SETTLEMENT_DATE", "OR_MATURITY_DATE",
                                  "ORR_SETTLEMENT_DATE", "ORR_MATURITY_DATE",
                                  verified=bool(groups.get("or") or groups.get("orr"))),
    }

def australian_notices(html):
    """Forthcoming Transactions lists exact tender and settlement dates by instrument."""
    from datetime import datetime
    from .providers_nzd import _Tables

    names = {"Treasury Bonds": "tb", "Treasury Notes": "tn", "Treasury Indexed Bonds": "tib"}

    class Notices(_Tables):
        def __init__(self):
            super().__init__()
            self.heading = None
            self.kind = None
            self.kinds = []

        def handle_starttag(self, tag, attrs):
            super().handle_starttag(tag, attrs)
            if tag in ("h2", "h3", "h4"):
                self.heading = ""

        def handle_data(self, data):
            super().handle_data(data)
            if self.heading is not None:
                self.heading += data

        def handle_endtag(self, tag):
            super().handle_endtag(tag)
            if tag in ("h2", "h3", "h4") and self.heading is not None:
                self.kind = names.get(self.heading.strip())
                self.heading = None
            if tag == "table":
                self.kinds.append(self.kind)

    parser = Notices()
    parser.feed(html)
    rows = {}
    for kind, table in zip(parser.kinds, parser.tables):
        if not kind:
            continue
        for label, *values in table:
            field = {"Tender Date": "held", "Settlement Date": "settled"}.get(label)
            if not field:
                continue
            for value in values:
                try:
                    day = datetime.strptime(value.split(",")[-1].strip(), "%d %B %Y").date()
                except ValueError:
                    continue
                rows.setdefault(kind, []).append({field: day.isoformat()})
    return rows


def keep_announcements(path, snapshots, today):
    """Persist announced dates before a forthcoming-only page advances to the next week."""
    import json
    import os
    import tempfile

    try:
        with open(path, encoding="utf-8") as handle:
            previous = json.load(handle)
    except (OSError, ValueError):
        previous = {}
    if not isinstance(previous, dict):
        previous = {}
    merged, archive = {}, {}
    for key in previous.keys() | snapshots.keys():
        old = previous.get(key)
        old_dates = set(old) if isinstance(old, list) else set()
        new = snapshots.get(key) or {}
        current_dates = set(new.get("dates", []))
        if new.get("authoritative"):
            # t686u: calendario completo de la fuente (p. ej. vencimientos por operación del RBA): no se mezclan días archivados que la
            # fuente ya no tiene; solo se archivan sus fechas futuras
            merged[key] = {"dates": sorted(current_dates), "verified": new.get("verified", False)}
            upcoming = {day for day in current_dates if day >= today.isoformat()}
            if upcoming:
                archive[key] = sorted(upcoming)
            continue
        merged[key] = {"dates": sorted(old_dates | current_dates), "verified": new.get("verified", False)}
        # Completed operations already live in the source archives. Save the dates
        # known in advance, which otherwise disappear from the current announcements.
        upcoming = old_dates | {day for day in current_dates if day >= today.isoformat()}
        if upcoming:
            archive[key] = sorted(upcoming)
    if archive != previous:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path), delete=False) as handle:
            json.dump(archive, handle, indent=1, sort_keys=True)
            handle.write("\n")
        os.replace(handle.name, path)
    return merged


def australian_calendar(spec, history, today, getter=None):
    """Use the local copy during fixture runs or a short interruption of the weekly feed."""
    import json
    from pathlib import Path

    cache = Path(history) / "aofm_forthcoming.json"
    if getter:
        try:
            rows = australian_notices(getter(spec["url"], timeout=20))
            if rows:
                snapshot = {"date": today.isoformat(), "rows": rows}
                cache.write_text(json.dumps(snapshot, indent=1, sort_keys=True) + "\n", encoding="utf-8")
                return rows
        except Exception:
            pass  # The absence of a readable calendar is handled by apply().
    try:
        snapshot = json.loads(cache.read_text(encoding="utf-8"))
        if 0 <= (today - date.fromisoformat(snapshot["date"])).days < spec["cache_days"]:
            return snapshot["rows"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}


def british_operations(rows):
    gilts = rows.get("d1a", [])
    bills = rows.get("d22d", [])
    return {
        "str": schedule(rows.get("str", []), "operation_date"),
        "iltr": schedule(rows.get("iltr", []), "operation_date"),
        "gilt_issue": schedule(rows.get("d21e", []), "settlement"),
        "gilt_maturity": schedule(gilts, "redemption_date"),
        "bill_tender": schedule(bills, "tender_date"),
        "bill_issue": schedule(bills, "issue_date"),
        "bill_maturity": schedule(bills, "maturity_date"),
    }


def swiss_operations(records, ops):
    repo = [row for row in ops if str(row.get("side", "")).strip().upper() == "CT"
            and not str(row.get("type", "")).lower().startswith("snb bills")]
    mmdrc, bonds = records.get("mmdrc", []), records.get("bonds", [])
    return {
        "mmdrc_auction": schedule(mmdrc, "_date"),
        "mmdrc_settlement": schedule(mmdrc, "settlement"),
        "mmdrc_maturity": schedule(mmdrc, "maturity"),
        "bond_auction": schedule(bonds, "_date"),
        "bond_settlement": schedule(bonds, "settlement"),
        "repo_settlement": schedule(repo, "from"),
        "repo_maturity": schedule(repo, "to"),
    }


def german_auctions(rows):
    from .ops_eur import de_records

    auctions = [row for row in rows if row.get("process") != "Syn"]
    return {"de_auction": schedule(auctions, "date"),
            "de_settlement": schedule(de_records(rows), "settlement")}
