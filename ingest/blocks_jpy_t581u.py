"""JPY release context, daily price transmission and slow-reference comparisons."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from statistics import mean

from . import series as S
from .blocks import _CONF_DOWN, confirm_state, entry
from .flows_jpy import is_jp_holiday
from .narrative import GEN_EN
from .ops_jpy import daily_release_at

CURRENT = {"fresh", "source_current"}
DIRECTION = {-1: "DRENA", 0: "ESTABLE", 1: "INYECTA"}
STATE_EN = {"CONFIRMA": "CONFIRMS", "SIN CONTRADICCIÓN": "NO CONTRADICTION",
            "CONTRADICE": "CONTRADICTS", "SIN DATO NUEVO": "NO NEW DATA"}
LAYER_EN = {"central_bank": "Central bank", "fiscal": "Treasury", "banking": "Price transmission",
            "rates": "Rates and money market", "portfolio_flows": "Portfolio flows"}


def monthly_definitive_mean(series, today):
    from calendar import monthrange

    grouped = defaultdict(dict)
    for day, value in series:
        grouped[day[:7]][day] = value
    output = []
    for month, observations in sorted(grouped.items()):
        y, m = map(int, month.split("-"))
        end = monthrange(y, m)[1]
        month_end = date(y, m, end)
        if month_end >= today:
            continue
        dates = [date(y, m, day) for day in range(1, end + 1)]
        expected = {d.isoformat() for d in dates if d.weekday() < 5 and not is_jp_holiday(d)}
        if expected <= observations.keys():
            output.append((month_end.isoformat(), round(mean(observations.values()), 3)))
    return output


def _get(block, key):
    return block.get("series", {}).get(key) or block.get("derived", {}).get(key) or {}


def annotate_entries(cfg, blocks):
    """JPY entries are authored in English; freeze the same label on every run."""
    for name, block in blocks.items():
        specs = cfg.get("blocks", {}).get(name, {})
        for section in ("series", "derived"):
            for key, item in block.get(section, {}).items():
                if not isinstance(item, dict):
                    continue
                meta = specs.get(section, {}).get(key, {})
                if "label" in item:
                    label = item["label"].replace("y/y", "year over year")
                    if label == key:
                        label = key.replace("_", " ").capitalize()
                    item["label_en"] = (item.get("label_en") or meta.get("label_en") or label).replace("y/y", "year over year")
                    if meta.get("label_es"):
                        item.setdefault("label_es", meta["label_es"])
                publication = cfg.get("_jpy_source_publications", {}).get(item.get("source_id"))
                if publication and publication["reference_date"] == item.get("date"):
                    item["published"] = publication["published"]
                if item.get("age_days") is not None:
                    item["age_days"] = max(0, item["age_days"])
                if item.get("level") == "SAFE":
                    item["level_en"] = "NORMAL"
                if item.get("frequency") == "daily" and item.get("date") and (
                    str(item.get("source_id", "")).startswith("label:") or item.get("source_id") == "boj:juq jd"
                ) and not item.get("data_version"):
                    item["scheduled_publication"] = daily_release_at(item["date"], "jd", cfg)


def apply_reference(cfg, name, block, today):
    spec = cfg["t581u"]["layers"][name]
    signals = block["signals"]
    a = signals.get("score") if signals.get("traffic_light") != "NONE" else None
    a_direction = DIRECTION[(a > 0) - (a < 0)] if a is not None else None
    latest, values, votes, checks = None, [], [], {}
    for key, sign in spec["references"].items():
        e = _get(block, key)
        if not e:
            continue
        published, observed = e.get("published"), e.get("date")
        change = e.get("change_abs")
        current = e.get("status") in CURRENT and observed is not None
        b = DIRECTION[(change * sign > 0) - (change * sign < 0)] if current and change is not None and sign else None
        state = confirm_state(a_direction or "NO SIGNAL", b, b is None)
        e.update(layer_block="B", role="reference_monthly", b_confirmation=state, b_confirmation_en=STATE_EN[state])
        if current:
            e["status"] = "reference"
        if b is not None:
            latest = max(latest or observed, observed)
            values.append((change * sign > 0) - (change * sign < 0))
            if published and a is not None and e.get("frequency") == "monthly":
                # A monthly observation can only contribute on its documented release day.
                if published[:10] == today.isoformat():
                    votes.append(values[-1])
        checks[key] = {"date": observed, "published": published, "state": state, "state_en": STATE_EN[state]}
    divergent = any(x["state"] == "CONTRADICE" for x in checks.values())
    direction = DIRECTION[(sum(values) > 0) - (sum(values) < 0)] if values else None
    state = "CONTRADICE" if divergent else confirm_state(a_direction or "NO SIGNAL", direction, direction is None)
    weight = cfg["t581u"]["reference_mix"]["B"] if votes else 0
    b_score = (sum(votes) > 0) - (sum(votes) < 0)
    confidence = "alta" if a is not None else "baja"
    if divergent:
        confidence = _CONF_DOWN[confidence]
        signals["flags"].append(spec["flag"])
    signals.update(b_confirmation=state, b_confirmation_en=STATE_EN[state], confidence=confidence,
                   b_references=checks, mix={"A": 1-weight, "B": weight, "a_direction": a_direction,
                                             "b_direction": DIRECTION[b_score] if votes else None})
    if a is not None:
        signals["score"] = round((1-weight)*a+weight*b_score, 4)
    block["derived"]["b_confirmation"] = {"label": "Reference confirmation", "label_es": "Confirmación de referencia",
        "status": "reference", "value": None, "date": latest, "state": state, "state_en": STATE_EN[state]}


def transaction_phase(cfg, blocks, data):
    cb = blocks["central_bank"]
    phases = cfg["t581u"].get("transactions", {})
    result = {}
    for name, spec in phases.items():
        series = [(day, value) for day, value in data.get("_boj_transactions", {}).get(name, []) if day >= spec["from"]]
        if not series:
            result[name] = dict(origin=spec["origin"], announced=spec["from"], state="No observed transactions",
                                revision=spec.get("revised"))
            continue
        sample = [abs(v) for _, v in series[:-1]]
        day, value = series[-1]
        cut = S.percentile_value(sample, 50)
        state = "Within period median" if cut is not None and abs(value) <= cut else "Above period median" if cut is not None else "Insufficient history"
        result[name] = dict(origin=spec["origin"], announced=spec["from"], date=day, value=value,
                            median_abs=cut, state=state, revision=spec.get("revised"))
    cb["derived"]["balance_sheet_phase"] = dict(
        label="Balance-sheet transactions by instrument", label_es="Transacciones del balance por instrumento",
        value=None, date=cb.get("as_of"), status="fresh", transaction_phases=result, display_only=True)


def _banknotes_stock(cfg, cb, data):
    coins = cfg["t581u"].get("coins")
    if not coins:
        return
    observations = data.get(coins["code"], [])
    if not observations or observations[-1][0][:7] != coins["reference_month"]:
        return
    coin_amount = observations[-1][1]
    base_without_cab = S.merge_series(data.get("mbase", []), data.get("cab", []), lambda base, cab: base-cab)
    series = [(day, round(value-coin_amount, 3)) for day, value in base_without_cab if day >= coins["published"]]
    if not series:
        return
    key = "banknotes_implied_daily"
    e = entry(key, series, "Implied banknotes outstanding · approximation", "daily",
              cfg["units"]["balance_sheet"], cfg, coins["origin"])
    e.update(display_only=True, reference_month=coins["reference_month"], component_published=coins["published"],
             label_es="Billetes en circulación implícitos · aproximación",
             formula="Definitive monetary base minus current account balances and the latest published monthly coin component")
    cb["derived"][key] = e


def finalize(cfg, blocks, data):
    today = date.today()
    cb, rates, bank = (blocks[key] for key in ("central_bank", "rates", "banking"))
    for key, label, series, frequency in (
        ("monetary_base_jd_monthly_mean", "Monthly mean of definitive monetary base", data.get("monetary_base_jd_monthly_mean", []), "monthly"),
        ("remaining_required_reserves_daily", "Remaining required reserves · daily average", data.get("rem_daily", []), "daily"),
    ):
        cb["derived"][key] = entry(key, series, label, frequency, cfg["units"]["balance_sheet"], cfg, "boj:juq jd")
    _banknotes_stock(cfg, cb, data)
    transaction_phase(cfg, blocks, data)
    schedule = data.get("_boj_holdings_maturities", [])
    if schedule:
        cb["derived"]["boj_jgb_maturities_ahead"] = {
            "label": "BoJ JGB portfolio maturities", "label_es": "Vencimientos de la cartera JGB del BoJ",
            "value": None, "date": cb.get("as_of"), "status": "fresh", "display_only": True,
            "calendar": schedule, "unit": cfg["units"]["balance_sheet"],
            "source_id": cfg["sources"]["boj_jgb_holdings_xlsx"]["index"],
        }
    balance = S.clean(data.get("ac_banknotes", []))
    observed = S.clean(data.get("banknotes", []))
    available = dict(observed)
    checks = []
    for (begin, previous), (end, current) in zip(balance, balance[1:]):
        d0, d1 = date.fromisoformat(begin), date.fromisoformat(end)
        dates = [d for d, _ in observed if begin < d <= end]
        from datetime import timedelta
        sessions = [d0 + timedelta(days=i) for i in range(1, (d1-d0).days+1)]
        expected = [d.isoformat() for d in sessions if d.weekday() < 5 and not is_jp_holiday(d)]
        if expected and all(day in available for day in expected):
            checks.append((end, round(current-previous+sum(available[d] for d in dates), 3)))
    cb["derived"]["banknotes_reconciliation"] = entry("banknotes_reconciliation", checks, "Banknotes reconciliation residual",
        "ten_day", cfg["units"]["balance_sheet"], cfg, "boj:acmai and juq")
    cb["derived"]["banknotes_reconciliation"]["display_only"] = True

    for key in ("tona", "tona_volume", "call_1w", "call_1m", "call_3m", "trr_on", "jgb_2y", "jgb_10y", "jgb_30y"):
        item = rates["series"].get(key)
        if item:
            bank["series"][key] = dict(item, display_only=True)
    funding = rates["derived"]["funding_stress_5d"]
    liquid = funding.get("level") == "NORMAL"
    severe = funding.get("level") in ("STRESS", "CRISIS")
    score = -1 if severe else 0
    current = funding["status"] in CURRENT and funding.get("level") != "NO DATA"
    bank["derived"]["price_transmission"] = dict(
        label="Money-market price transmission", label_es="Transmisión por precio monetario",
        value=score if current else None, date=funding.get("date"),
        status="fresh" if current else funding["status"], frequency="daily",
        level="WATCH" if current and not liquid else "SAFE" if current else "NO DATA",
        funding_level=funding.get("level"))
    bank["signals"].update(score=score if current else None,
                           traffic_light=("RED" if severe else "GREEN" if liquid else "YELLOW") if current else "NONE",
                           label=("DRAIN" if severe else "NEUTRAL") if current else "NO DATA",
                           flags=[], alerts=[], detail="Transmission from the overnight funding conditions")
    bank["as_of"] = funding.get("date") or bank["as_of"]
    annotate_entries(cfg, blocks)
    for name in ("central_bank", "fiscal", "banking"):
        apply_reference(cfg, name, blocks[name], today)
    annotate_entries(cfg, blocks)


def official_fx_reference(cfg, fiscal, monthly, quarterly):
    en = "MoF foreign exchange intervention · monthly total"
    es = "Intervención oficial en divisas del MoF · total mensual"
    fiscal["derived"]["mof_fx_intervention_monthly"] = {
        "label": en, "label_en": en, "label_es": es, "frequency": "monthly",
        "status": "reference", "unit": "JPY", "value": monthly["yen"], "date": monthly["date"],
        "period_start": monthly["start"], "published": monthly["published"], "source_id": monthly["source_url"],
        "display_only": True, "layer_block": "B"
    }
    en = "MoF foreign exchange intervention · daily detail released quarterly"
    es = "Intervención oficial en divisas del MoF · detalle diario trimestral"
    e = entry("mof_fx_intervention_quarterly", quarterly["series"], en, "quarterly", cfg["units"]["balance_sheet"], cfg,
              quarterly["source_url"])
    e.update(label_en=en, label_es=es, published=quarterly["published"], disclosed_through=quarterly["through"],
             source_csv=quarterly["csv_url"], status="reference", display_only=True, layer_block="B")
    fiscal["derived"]["mof_fx_intervention_quarterly"] = e


def annotate_agent(out, blocks, regime):
    direction = (regime.get("regimes", {}).get("general") or {}).get("confirmed", regime.get("regime", "NO SIGNAL"))
    latest = {}
    for name, block in blocks.items():
        observations = [(key, e) for sect in ("series", "derived") for key, e in block.get(sect, {}).items()
                        if e.get("status") == "fresh" and e.get("date") and not e.get("data_version")
                        and isinstance(e.get("value"), (int, float)) and not isinstance(e.get("value"), bool)]
        daily = [p for p in observations if p[1].get("frequency") == "daily"]
        def rank(point):
            key, item = point
            return item["date"], key in ("cab_daily", "net_issuance_private_daily", "price_transmission", "tona", "portfolio_repatriation_4w")
        if not observations:
            latest[name] = {"label_en": "No data", "label_es": "Sin dato"}
        else:
            _, e = max(daily or observations, key=rank)
            values = (e.get("history") or {}).get("values", [])
            changes = {f"change_{n}_sessions": round(values[-1]-values[-1-n], 4)
                       for n in (5,20) if len(values)>n and values[-1] is not None and values[-1-n] is not None}
            latest[name] = {"label_en": e["label_en"], "label_es": e.get("label_es"), "date": e["date"],
                            "value": e["value"], "unit": e.get("unit"), **changes}
    out["liquidity_bulletin_en"] = {"direction": direction, "direction_en": GEN_EN.get(direction, direction), "latest": latest}
    out["reference_confirmation"] = {name: block["signals"].get("b_confirmation") for name, block in blocks.items()
                                      if block["signals"].get("b_confirmation")}
