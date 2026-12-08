"""GBP daily/weekly readings and monthly or maintenance-period controls."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import series as S
from .blocks import _CONF_DOWN, confirm_state, entry
from .calendar_gbp import apply_osf_calendar, weekly_report_lag

STATE_EN = {"CONFIRMA": "CONFIRMS", "SIN CONTRADICCIÓN": "NO CONTRADICTION",
            "CONTRADICE": "CONTRADICTS", "SIN DATO NUEVO": "NO NEW DATA"}
DIRECTION = {-1: "DRENA", 0: "ESTABLE", 1: "INYECTA"}
CURRENT = {"fresh", "source_current"}


def _sign(value):
    return (value > 0) - (value < 0)


def reference_mix(cfg, name, block, now):
    """A stays directional. Current B signals contribute exactly one majority vote."""
    layer = cfg["t597u"]["layers"][name]
    signals = block["signals"]
    a = signals.get("score") if signals.get("traffic_light") != "NONE" else None
    a_direction = DIRECTION[_sign(a)] if a is not None else None
    scores, checks = [], {}
    for key, multiplier in layer["references"].items():
        item = block["series"].get(key)
        if not item:
            continue
        if name == "central_bank":
            apply_osf_calendar(cfg, item, now.date())
        elif item.get("date"):
            calendar_kind = ("effective_rates" if item["source_id"] in ("CFMBJ95", "CFMBJ82") else "money_credit") if name == "banking" else "ons_psf"
            releases = cfg["t597u"]["reference_releases"][calendar_kind]
            day = item["date"][:7]
            published = releases["dates"].get(day)
            next_due = min((d for m, d in releases["dates"].items() if m > day), default=None)
            release_is_due = next_due and now.date().isoformat() >= next_due
            if next_due == now.date().isoformat():
                release_is_due = now.strftime("%H:%M") >= releases["time"]
            item.update(status="reference", calendar_status="fresh" if next_due and not release_is_due else "stale",
                        published=published, next_publication=next_due, role="reference_monthly",
                        origin=releases["origin"], layer_block="B")
        change = item.get("change_abs")
        b = _sign(change * multiplier) if item.get("date") and item.get("calendar_status") == "fresh" and change is not None else None
        state = confirm_state(a_direction or "NO SIGNAL", DIRECTION[b] if b is not None else None, b is None)
        item.update(b_confirmation=state, b_confirmation_en=STATE_EN[state])
        checks[key] = {"date": item.get("date"), "published": item.get("published"), "state": state, "state_en": STATE_EN[state]}
        if b is not None:
            scores.append(b)
    b_score = _sign(sum(scores)) if scores else None
    state = confirm_state(a_direction or "NO SIGNAL", DIRECTION[b_score] if b_score is not None else None, b_score is None)
    weight = cfg["t597u"]["reference_mix"]["B"] if b_score is not None and a is not None else 0
    confidence = "alta" if a is not None else "baja"
    flags = [flag for flag in signals.get("flags", []) if flag != layer.get("flag")]
    if state == "CONTRADICE" and layer.get("flag"):
        flags.append(layer["flag"])
        confidence = _CONF_DOWN[confidence]
    signals.update(b_confirmation=state, b_confirmation_en=STATE_EN[state], b_references=checks,
                   mix={"A": 1 - weight, "B": weight, "a_direction": a_direction,
                        "b_direction": DIRECTION[b_score] if b_score is not None else None},
                   confidence=confidence, flags=flags)
    if a is not None:
        signals["score"] = round((1 - weight) * a + weight * (b_score or 0), 4)
    block["derived"]["b_confirmation"] = {
        "label": "Reference confirmation", "label_es": "Confirmación de referencia",
        "status": "reference", "value": None, "date": max((x["date"] for x in checks.values() if x["date"]), default=None),
        "state": state, "state_en": STATE_EN[state],
    }


def _vote(block, score, detail, method):
    signals = block["signals"]
    signals.update(score=score, label="NO SIGNAL" if score is None else "INJECTION" if score > 0 else "DRAIN" if score < 0 else "NEUTRAL",
                   traffic_light="NONE" if score is None else "GREEN" if score > 0 else "RED" if score < 0 else "YELLOW",
                   detail=detail, components={}, alerts=[], method_tag=method)
    block["method_tag"] = method


def bank_flows(cfg, block, rates, today):
    unit = cfg["units"]["balance_sheet"]
    series = block["series"]
    derived = block["derived"]
    refs = [series.get(key, {}) for key in ("str_lending", "iltr", "apf_sales_weekly")]
    hist = [list(zip(x.get("history", {}).get("dates", []), x.get("history", {}).get("values", []))) for x in refs]
    changes = []
    for key, label, rows in (("str_weekly_change", "STR outstanding change", hist[0]),
                             ("iltr_weekly_change", "ILTR outstanding change", hist[1])):
        flows = [(cur, round(v - old, 4)) for (prev, old), (cur, v) in zip(rows, rows[1:])
                 if (date.fromisoformat(cur) - date.fromisoformat(prev)).days == 7]
        derived[key] = entry(key, flows, label, "weekly", unit, cfg, "derived:" + ("RPWB67A" if key.startswith("str") else "RPWZ4TJ"))
        changes.append(flows)
    net = S.merge_series(S.add_series(*changes), hist[2], lambda repos, sales: round(repos - abs(sales), 4))
    card = entry("repo_apf_net_weekly", net, "STR and ILTR net change less APF sales", "weekly", unit, cfg,
                 "derived:RPWB67A,RPWZ4TJ,YWWZOG2")
    for item in (*refs, card, derived["str_weekly_change"], derived["iltr_weekly_change"]):
        if item.get("date"):
            lag = weekly_report_lag(item["date"], today, cfg)
            item["calendar_status"] = item["status"] = "stale" if lag["status"] == "LAG" else "fresh"
    derived["repo_apf_net_weekly"] = card
    score = _sign(card["value"]) if card.get("status") in CURRENT and card.get("value") is not None else None
    _vote(block, score, "Weekly settled repo and APF flows", "gbp_t597u_repo_apf")
    if card.get("date"):
        block["as_of"] = card["date"]
    for key in ("overnight_minus_policy_bps", "sonia_p90_minus_policy_bps", "sonia_p10_minus_policy_bps",
                "sonia_p25_minus_policy_bps"):
        reading = rates["derived"].get(key)
        if reading:
            derived[key] = dict(reading, display_only=True)


def finalize(cfg, blocks):
    now = datetime.now(ZoneInfo(cfg["timezone_source"]))
    bank, fiscal, rates, transmission = (blocks.get(key) for key in ("central_bank", "fiscal", "rates", "banking"))
    if bank and rates:
        bank_flows(cfg, bank, rates, now.date())
        bank["signals"]["repo_led"] = cfg["t597u"]["funding"]["repo_led"]
        bank["series"].pop("government_account", None)
        bank["series"].pop("ways_and_means", None)
        bank["series"].pop("dwf_usage", None)
    if fiscal:
        net = fiscal["derived"].get("net_treasury_financing_weekly") or {}
        score = _sign(net["value"]) if net.get("status") in CURRENT and net.get("value") is not None and not net.get("partial_week") else None
        _vote(fiscal, score, "Net Treasury financing on settlement", "gbp_t597u_financing_cash_weekly")
        for key in ("net_spending", "net_spending_yoy", "cgncr_zscore", "fiscal_flow_3m_cum", "fiscal_big_month",
                    "fiscal_regime", "fiscal_regime_score"):
            fiscal["derived"].pop(key, None)
    if transmission:
        price = transmission["derived"].get("price_transmission") or {}
        score = price.get("value") if price.get("status") in CURRENT else None
        _vote(transmission, score, "Price transmission across SONIA, OIS and gilts", "gbp_t597u_price_transmission")
        for key in list(transmission["derived"]):
            if key not in {"price_transmission", "overnight_minus_policy_bps", "ois_2y", "ois_5y", "bond_5y"}:
                transmission["derived"].pop(key)
    if rates:
        rates["signals"]["method_tag"] = rates["method_tag"] = "gbp_t597u_funding"
    for name, block in blocks.items():
        reference_mix(cfg, name, block, now)
