"""JPY release context, daily price transmission and slow-reference comparisons."""
from __future__ import annotations
from pathlib import Path

from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

from . import series as S
from .blocks import _CONF_DOWN, confirm_state, entry
from .flows_jpy import is_jp_holiday
from .narrative import GEN_EN
from .ops_jpy import adjacent_session, business_days, daily_release_at, holidays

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
                source_codes = str(item.get("source_id") or "").split(",")
                source_dates = cfg.get("_jpy_source_publications", {})
                editions = [source_dates[key]["published"] for key in source_codes
                            if key in source_dates and source_dates[key]["reference_date"] == item.get("date")]
                if editions:
                    item["published"] = max(editions)
                if item.get("frequency") == "ten_day":
                    published = cfg.get("_jpy_account_publications", {}).get(item.get("date"))
                    if published and meta.get("table") == "boj_accounts":
                        item["published"] = published
                if meta.get("table") == "mof_treasury_receipts_payments":
                    published = cfg.get("_jpy_receipt_publications", {}).get(item.get("date"))
                    if published:
                        item["published"] = published
                if item.get("frequency") in ("ten_day", "monthly", "quarterly") and item.get("status") in CURRENT:
                    item["status"] = "reference"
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
        current = e.get("status") in CURRENT | {"reference"} and observed is not None
        b = DIRECTION[(change * sign > 0) - (change * sign < 0)] if current and change is not None and sign else None
        state = e.get("reconciliation_state") or confirm_state(a_direction or "NO SIGNAL", b, b is None)
        e.update(layer_block="B", role="reference_ten_day" if e.get("frequency") == "ten_day" else "reference_monthly", b_confirmation=state, b_confirmation_en=STATE_EN[state])
        if current:
            e["status"] = "reference"
        if state != "SIN DATO NUEVO" and observed:
            latest = max(latest or observed, observed)
        if b is not None:
            values.append((change * sign > 0) - (change * sign < 0))
            if published and a is not None and state != "CONTRADICE" and e.get("frequency") == "monthly":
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


def etf_pace_for(cfg, day):
    for phase in cfg["t581u"]["etf_sale_pace"]["phases"]:
        if phase["from"] <= day and (phase["to"] is None or day <= phase["to"]):
            return phase
    return None


def etf_pace_check(cfg, data, stocks=None):
    """Ten-day ETF sale = difference of the BoJ book-value stock (Accounts every ten days), against the
    BoJ's announced annual pace pro-rated to the days of the interval. Context only; it never votes."""
    spec = cfg["t581u"].get("etf_sale_pace")
    if not spec:
        return None
    if stocks is None:
        stocks = S.clean(data.get(spec["stock_series"], []))
        if not stocks:
            path = Path(__file__).resolve().parents[1] / "history" / "jpy" / (spec["stock_series"] + ".csv")
            if path.exists():
                import csv as _csv
                with path.open() as stream:
                    stocks = [(r["date"], float(r[spec["stock_series"]])) for r in _csv.DictReader(stream) if r.get(spec["stock_series"])]
    if len(stocks) < 2:
        return None
    (begin, previous), (end, current) = stocks[-2], stocks[-1]
    phase = etf_pace_for(cfg, end)
    if phase is None:
        return None
    days = (date.fromisoformat(end) - date.fromisoformat(begin)).days
    expected = -phase["value"] * days / 365
    sale = round(current - previous, 1)
    return dict(period_start=begin, period_end=end, days=days, sale=sale, expected_at_pace=round(expected, 1),
                ratio=round(sale / expected, 3) if expected else None, unit="JPY 100m, book value",
                pace_per_year=phase["value"], pace_origin=phase["origin"], stock_origin=spec["stock_origin"],
                display_only=True)


def transaction_phase(cfg, blocks, data):
    cb = blocks["central_bank"]
    phases = cfg["t581u"].get("transactions", {})
    result = {}
    series_by_name = dict(data.get("_boj_transactions", {}))
    stock_codes = cfg["t581u"]["transaction_stock_codes"]
    for name, code in stock_codes.items():
        stocks = S.clean(data.get(code, []))
        series_by_name[name] = [
            (end, round(current - previous, 3))
            for (begin, previous), (end, current) in zip(stocks, stocks[1:])
            if (date.fromisoformat(begin) + timedelta(days=1)).strftime("%Y-%m") == end[:7]
        ]
    for name, spec in phases.items():
        today = date.today().isoformat()
        next_phase = spec.get("next_phase")
        start = next_phase if next_phase and next_phase <= today else spec["from"]
        series = [(day, value) for day, value in series_by_name.get(name, []) if start <= day <= today]
        phase = dict(origin=spec["origin"], phase_start=start, revision=spec.get("revised"), next_phase=next_phase)
        if not series:
            result[name] = dict(phase, state="No observed transactions")
            continue
        sample = [abs(v) for _, v in series[:-1]]
        day, value = series[-1]
        cut = S.percentile_value(sample, 50)
        state = "Within period median" if cut is not None and abs(value) <= cut else "Above period median" if cut is not None else "Insufficient history"
        result[name] = dict(phase, date=day, value=value, median_abs=cut, state=state, prior_observations=len(sample))
        if name in stock_codes:
            result[name].update(method="Monthly change in the BoJ's published stock (MD09 flow convention)",
                                data_source=f"https://www.stat-search.boj.or.jp/api/v1/getDataCode?db=MD09&code={stock_codes[name]}")
        else:
            result[name].update(method="Observed transaction flow",
                                data_source=cfg["t581u"]["funding"]["operations_origin"]
                                if name != "banknotes" else cfg["t581u"]["daily_release"]["origin"])
    pace = etf_pace_check(cfg, data)
    if pace and "etf" in result:
        result["etf"]["ten_day_sale_vs_pace"] = pace
    cb["derived"]["balance_sheet_phase"] = dict(
        label="Balance-sheet transactions by instrument", label_es="Transacciones del balance por instrumento",
        value=None, date=cb.get("as_of"), status="fresh", transaction_phases=result, display_only=True)


def _banknotes_stock(cfg, cb, data):
    coins = cfg["t581u"].get("coins")
    if not coins:
        return
    observations = data.get(coins["code"], [])
    release = cfg.get("_jpy_source_publications", {}).get(coins["code"])
    if not observations or not release or release["reference_date"] != observations[-1][0]:
        return
    observed, coin_amount = observations[-1]
    published = release["published"]
    base_without_cab = S.merge_series(data.get("mbase", []), data.get("cab", []), lambda base, cab: base-cab)
    series = [(day, round(value-coin_amount, 3)) for day, value in base_without_cab if day >= published]
    if not series:
        return
    key = "banknotes_implied_daily"
    e = entry(key, series, "Implied banknotes outstanding · approximation", "daily",
              cfg["units"]["balance_sheet"], cfg, coins["origin"])
    e.update(display_only=True, reference_month=observed[:7], component_published=published,
             label_es="Billetes en circulación implícitos · aproximación",
             formula="Definitive monetary base minus current account balances and the latest published monthly coin component")
    cb["derived"][key] = e


def _reconciliation_row(begin, end, previous, current, change, uncertainty):
    expected = previous + change
    residual = round(current - expected, 3)
    return {"from": begin, "date": end, "opening_balance": previous, "net_flow": round(change, 3),
            "expected_balance": round(expected, 3), "published_balance": current,
            "residual": residual, "rounding_bound": uncertainty,
            "state": "CONFIRMA" if abs(residual) <= uncertainty else "CONTRADICE"}


def _reconciliation_card(cfg, cb, key, reference, rows, label, origin):
    series = [(r["date"], r["residual"]) for r in rows]
    card = entry(key, series, label, "ten_day", cfg["units"]["balance_sheet"], cfg, origin)
    card.update(display_only=True, reconciliation_rows=rows[-12:])
    cb["derived"][key] = card
    ref = cb["series"].get(reference)
    if ref:
        row = rows[-1] if rows and rows[-1]["date"] == ref.get("date") else None
        ref["reconciliation_state"] = row["state"] if row else "SIN DATO NUEVO"


def reconcile_accounts(cfg, cb, data):
    accounts_origin = cfg["sources"]["boj_accounts"]["index"]
    ope_origin = cfg["t581u"]["funding"]["operations_origin"]
    holdings_origin = cfg["sources"]["boj_jgb_holdings_xlsx"]["index"]
    unit = cfg["units"]["balance_sheet"]
    closed = holidays(cfg)
    banknotes = dict(S.clean(data.get("banknotes", [])))
    balance = S.clean(data.get("ac_banknotes", []))
    banknote_rows = []
    for (begin, previous), (end, current) in zip(balance, balance[1:]):
        start = date.fromisoformat(begin) + timedelta(days=1)
        sessions = set(business_days(start.isoformat(), end)) - closed
        if sessions and sessions <= banknotes.keys():
            # Definitive flows are rounded to 100 units (10 billion yen).
            banknote_rows.append(_reconciliation_row(begin, end, previous, current,
                                                     -sum(banknotes[d] for d in sessions), 50 * len(sessions) + 0.1))
    _reconciliation_card(cfg, cb, "banknotes_reconciliation", "banknotes", banknote_rows,
                         "Banknotes reconciliation residual", accounts_origin)

    ops = data.get("_boj_operations", [])
    coverage = {r["date"] for r in ops}
    snapshots = data.get("_boj_holdings_snapshots", {})
    jgb_rows = []
    expected_dates = sorted(d for d, _ in data.get("ac_jgb_holdings", []))
    for begin, end in zip(expected_dates, expected_dates[1:]):
        if begin not in snapshots or end not in snapshots:
            continue
        start = adjacent_session(date.fromisoformat(begin), -1, closed)
        sessions = set(business_days(start.isoformat(), end)) - closed
        old, new = snapshots[begin], snapshots[end]
        purchases = [r for r in ops if r["kind"] == "jgb_purch" and begin < (r.get("start") or r["date"]) <= end]
        if not sessions <= coverage or not purchases or any(r.get("allotted") is None for r in purchases):
            continue
        maturities = old["maturities"]
        # A change in issue inventory is a comparable face-value check. acmai carries book values.
        repaid = sum(value for day, value in maturities.items() if begin < day <= end and day != "_unmapped")
        allotted = sum(r["allotted"] for r in purchases)
        row = _reconciliation_row(begin, end, old["face"], new["face"], allotted - repaid, 0.5 * len(purchases))
        row.update(purchases=allotted, maturities=repaid, published=new["published"],
                   unmapped_issues=len(maturities.get("_unmapped", [])))
        if row["unmapped_issues"] and row["state"] == "CONTRADICE":
            row["state"] = "SIN DATO NUEVO"
        jgb_rows.append(row)
    _reconciliation_card(cfg, cb, "jgb_reconciliation", "jgb_holdings", jgb_rows,
                         "JGB face-value reconciliation residual", holdings_origin)

    loan_ops = [r for r in ops if r["kind"] in {"pooled", "loans"}]
    loan_rows = []
    stock = []
    balance = S.clean(data.get("ac_boj_loans", []))
    if balance:
        series_end = max(coverage, default="")
        anchors = balance + [(series_end, None)] if series_end > balance[-1][0] else balance
        for (begin, previous), (end, current) in zip(anchors, anchors[1:]):
            # Start and repayment dates must come from the return. Require all offer sessions
            # in the interval. The residual can expose facilities outside this public ledger.
            start = date.fromisoformat(begin) + timedelta(days=1)
            sessions = sorted(set(business_days(start.isoformat(), end)) - closed)
            relevant = [r for r in loan_ops if begin < (r.get("start") or r["date"]) <= end
                        or begin < (r.get("end") or "") <= end]
            if not sessions or not set(sessions) <= coverage or any(
                r.get("allotted") is None or not r.get("start") or not r.get("end") for r in relevant
            ):
                continue
            change = 0
            for day in sessions:
                change += sum(r["allotted"] * ((r["start"] == day) - (r["end"] == day)) for r in relevant)
                stock.append((day, round(previous + change, 3)))
            if current is not None:
                loan_rows.append(_reconciliation_row(begin, end, previous, current, change,
                                                     0.1 + 0.5 * len(relevant)))
    _reconciliation_card(cfg, cb, "boj_loans_reconciliation", "boj_loans", loan_rows,
                         "BoJ loans reconciliation residual", accounts_origin)
    card = entry("boj_loans_reconstructed", stock, "BoJ loans · stock reconstructed from reported operations",
                 "daily", unit, cfg, ope_origin)
    card.update(display_only=True, accounting_anchor_source=accounts_origin,
                formula="Latest published acmai balance plus the net change from dated yen-loan allotments and repayments")
    cb["derived"]["boj_loans_reconstructed"] = card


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
    reconcile_accounts(cfg, cb, data)
    # t590u · decisión de Sander 7-dic-2026: QT del BoJ como dos series de contexto, sin voto (ingest/qt_jpy.py)
    from . import qt_jpy
    qt_jpy.attach(cfg, blocks, entry)

    for key in ("tona", "tona_volume", "call_1w", "call_1m", "call_3m", "trr_on", "jgb_2y", "jgb_10y", "jgb_30y"):
        item = rates["series"].get(key)
        if item and item.get("status") in CURRENT | {"reference"}:  # t586u: a withheld rate is listed once, in its own layer
            bank["series"][key] = dict(item, display_only=True)
    # The banking vote uses verified price readings. Thin call quotes and raw curves
    # remain visible at their own observation dates, alongside the classified inputs.
    bank["derived"].pop("transmission_signal", None)
    # t587u: only the published loans y/y (FAAPOBAL1@, major + regional banks) is shown; the calculated y/y of
    # FAAP@01 (major + regional + shinkin) left the panel and the bulletin (acta t587u explains the gap).
    bank["derived"].pop("loans_yoy_pct_calc", None)
    specs = cfg["t581u"]["price_transmission"]
    readings = {key: rates["derived"][key] for key in specs["inputs"]}
    current = {key: e for key, e in readings.items()
               if e["status"] in CURRENT and e.get("level") not in (None, "NO DATA")}
    funding_key = "funding_stress_5d"
    has_signal = funding_key in current
    levels = {e["level"] for e in current.values()}
    severe = bool(levels & {"STRESS", "CRISIS"})
    watch = bool(levels & {"FRICTION", "WATCH"})
    score = -1 if severe else 0
    funding = readings[funding_key]
    bank["derived"]["price_transmission"] = dict(
        label="Money-market price transmission", label_es="Transmisión por precio monetario",
        value=score if has_signal else None, date=funding.get("date"),
        status="fresh" if has_signal else funding["status"], frequency="daily",
        level=("STRESS" if severe else "WATCH" if watch else "NORMAL") if has_signal else "NO DATA",
        funding_level=funding.get("level"),
        price_inputs={key: {"date": e.get("date"), "value": e.get("value"),
                            "level": e["level"].replace("SAFE", "NORMAL")} for key, e in current.items()},
        source_id=specs["origin"])
    bank["signals"].update(score=score if has_signal else None,
                           traffic_light=("RED" if severe else "YELLOW" if watch else "GREEN") if has_signal else "NONE",
                           label=("DRAIN" if severe else "NEUTRAL") if has_signal else "NO DATA",
                           flags=[], alerts=[], detail="Transmission from TONA, Tokyo Repo Rate and the JGB curve")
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
