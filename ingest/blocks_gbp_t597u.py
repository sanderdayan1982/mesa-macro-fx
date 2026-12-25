"""GBP daily/weekly readings and monthly or maintenance-period controls."""
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from math import ceil
from .quality import _add_bd
from zoneinfo import ZoneInfo

from . import series as S
from .blocks import _CONF_DOWN, confirm_state, entry
from .calendar_gbp import apply_osf_calendar, uk_holidays, weekly_report_freshness, weekly_report_lag, weekly_report_publication
from .funding_gbp import weekly_changes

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
        flows = weekly_changes(rows)
        derived[key] = entry(key, flows, label, "weekly", unit, cfg, "derived:" + ("RPWB67A" if key.startswith("str") else "RPWZ4TJ"))
        changes.append(flows)
    net = S.merge_series(S.add_series(*changes), hist[2], lambda repos, sales: round(repos - abs(sales), 4))
    card = entry("repo_apf_net_weekly", net, "STR and ILTR net change less APF sales", "weekly", unit, cfg,
                 "derived:RPWB67A,RPWZ4TJ,YWWZOG2")
    weekly_items = [item for item in series.values() if item.get("frequency") == "weekly"]
    weekly_items.extend(item for item in derived.values() if item.get("frequency") == "weekly")
    for item in (*weekly_items, card):
        if item.get("date"):
            lag = weekly_report_lag(item["date"], today, cfg)
            item["calendar_status"] = item["status"] = "stale" if lag["status"] == "LAG" else "fresh"
            ref = date.fromisoformat(item["date"])
            spec = cfg["t597u"]["weekly_report_clock"]
            item.update(published=weekly_report_publication(ref, cfg).isoformat(),
                        calendar_url=spec["origin"])
            if lag["status"] == "LAG":
                item["next_publication"] = lag["published"]
    derived["repo_apf_net_weekly"] = card
    score = _sign(card["value"]) if card.get("status") in CURRENT and card.get("value") is not None else None
    _vote(block, score, "Weekly settled repo and APF flows", "gbp_t597u_repo_apf")
    signals = block["signals"]
    signals["flags"] = [flag for flag in signals.get("flags", []) if flag != "REPO_DEPENDENCE_ELEVATED"]
    approved = cfg["t597u"]["pending"]
    increases = [derived[key] for key in ("str_weekly_change", "iltr_weekly_change")]
    jumps = [item["value"] > approved[key]["value"] for item, key in
             zip(increases, ("str_sharp_rise_m", "iltr_sharp_rise_m"))
             if item.get("value") is not None and item.get("status") in CURRENT]
    prices = [rates["derived"].get(key, {}) for key in ("overnight_minus_policy_bps", "sonia_p90_minus_policy_bps")]
    above = [item["value"] > 0 for item in prices if item.get("value") is not None and item.get("status") in CURRENT]
    signals["repo_tension_candidate"] = {"value": any(jumps) and any(above) if jumps and above else None,
                                         "thresholds": {key: approved[key] for key in ("str_sharp_rise_m", "iltr_sharp_rise_m")}}
    derived["balance_sheet_phase"]["origin"] = cfg["t597u"]["events"]["apf_sales"]["origin"]
    derived["balance_sheet_phase"]["qt_plan_en"] = cfg["t597u"]["events"]["apf_sales"]["plan"]
    if card.get("date"):
        block["as_of"] = card["date"]
    for key in ("overnight_minus_policy_bps", "sonia_p90_minus_policy_bps", "sonia_p10_minus_policy_bps",
                "sonia_p25_minus_policy_bps"):
        reading = rates["derived"].get(key)
        if reading:
            derived[key] = dict(reading, display_only=True)


def fiscal_bands(cfg, series):
    """Score each complete week using only earlier complete weeks in the era."""
    spec = cfg["t599u"]["fiscal"]
    prior = []
    for day, value in S.clean(series):
        if day < spec["era_start"]["value"]:
            continue
        n = len(prior)
        # Invert the empirical distribution at each percentile, using observed values.
        ordered = sorted(prior) if n >= spec["min_observations"]["value"] else []
        cuts = {key: ordered[ceil(n * p / 100) - 1] if ordered else None
                for key, p in spec["percentiles"]["value"].items()}
        p20, p80 = cuts["p20"], cuts["p80"]
        score = None
        if p20 is not None and p80 is not None:
            score = -1 if value < 0 and value <= p20 else 1 if value > 0 and value >= p80 else 0
        yield dict(date=day, value=value, prior_weeks=n, score=score, **cuts)
        prior.append(value)


def fiscal_flow(cfg, block, today):
    derived = block["derived"]
    card = derived.get("exchequer_residual_weekly", {})
    day = card.get("date")
    freshness = weekly_report_freshness(date.fromisoformat(day), today, cfg) if day else {}
    history = card.get("history", {})
    series = zip(history.get("dates", []), history.get("values", []))
    reading = next((row for row in fiscal_bands(cfg, series) if row["date"] == day), {})
    # lote 1 (orden de Sander, 26-dic-2026): the week votes for as long as its card is fresh (t603u: expected publication + 1 business day of
    # IADB margin). Until now the vote went out on the publication day itself, before the source could have the new week.
    complete = bool(day and day <= today.isoformat() <= freshness["iadb_grace_through"])
    score = reading.get("score") if complete else None
    detail = cfg["t597u"]["layers"]["fiscal"]["A"]
    _vote(block, score, detail, "gbp_t599u_exchequer_weekly")
    block["signals"].pop("vote_gate", None)
    if score is None:
        block["signals"].update(label="SIN DATO NUEVO", label_en="NO NEW DATA")
    if not card:
        return
    spec = cfg["t599u"]["fiscal"]
    card.update(label=spec["label_en"], label_en=spec["label_en"], label_es=spec["label_es"],
                calendar_url=cfg["t597u"]["weekly_report_clock"]["origin"], partial_week=not complete)
    card.pop("display_only", None)
    if reading:
        card["thresholds"] = {key: reading[key] for key in ("p20", "p80", "prior_weeks")}
    if day:
        four_week = derived.get("exchequer_residual_4w", {})
        for item in (card, four_week):
            if item.get("date") == day:
                item.update(freshness)
                if freshness["status"] == "stale":
                    item["withheld_cause"] = "Weekly Report observation missing after the IADB grace period."
                else:
                    item.pop("withheld_cause", None)
    if complete:
        block["as_of"] = day


def _sign_text(value, decimals, lang):
    """Signed amount with the language's separators: − for negative, + for positive, plain 0."""
    number = Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    if number == 0:
        return "0"
    text = format(abs(number), ",.%df" % decimals)
    if lang == "es":
        text = text.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return ("−" if number < 0 else "+") + text


def _exact_decimals(total, p2, p1):
    """Fewest decimals at which the rounded pieces add up exactly to the rounded total (t605u: the breakdown must add up)."""
    for decimals in (0, 1, 2, 3, 6):
        unit = Decimal(1).scaleb(-decimals)
        rounded = [Decimal(str(x)).quantize(unit, rounding=ROUND_HALF_UP) for x in (total, p2, p1)]
        if rounded[0] == rounded[1] + rounded[2]:
            return decimals
    return 6


def fiscal_breakdown(cfg, fiscal, bank, today):
    """t605u: residual = piece 2 (net Treasury financing) + piece 1 (fiscal flow ex financing). Display only: the vote is still the residual."""
    spec = cfg["t605u"]["fiscal_breakdown"]
    derived = fiscal["derived"]
    residual, financing = derived.get("exchequer_residual_weekly", {}), derived.get("net_treasury_financing_weekly", {})
    read = lambda card: dict(zip(card.get("history", {}).get("dates", []), card.get("history", {}).get("values", [])))
    total_by_day, financing_by_day = read(residual), read(financing)
    common = sorted(day for day in total_by_day if day in financing_by_day)
    ex = [(day, round(total_by_day[day] - financing_by_day[day], 6)) for day in common]
    key = spec["key"]
    derived.pop(key, None)
    fiscal.pop("vote_breakdown", None)
    if not ex:
        return
    card = entry(key, ex, spec["label_en"], "weekly", cfg["units"]["balance_sheet"], cfg, "derived:exchequer_residual_weekly-net_treasury_financing_weekly")
    card.update(label_en=spec["label_en"], label_es=spec["label_es"], method_en=spec["method_en"], method_es=spec["method_es"],
                display_only=True, origin=spec["origin"], partial_week=False)
    card.update(weekly_report_freshness(date.fromisoformat(card["date"]), today, cfg))
    derived[key] = card
    sales = read(((bank or {}).get("series") or {}).get("apf_sales_weekly", {}))

    def piece3(day):
        value = sales.get(day)
        return None if value is None else (0.0 if not value else -abs(value))

    weeks = [{"date": day, "residual": total_by_day[day], "net_financing": financing_by_day[day], "fiscal_flow_ex_financing": value,
              "apf_sales": piece3(day)} for day, value in ex[-spec["weeks_shown"]["value"]:]]
    day = residual.get("date")
    texts = spec["text"]
    breakdown = {"date": day, "weeks": weeks, "identity_tolerance_m": 0, "origin": spec["origin"], "label_en": "Fiscal vote breakdown", "label_es": "Desglose del voto fiscal"}
    for lang in ("es", "en"):
        lines = texts[lang]
        if day in financing_by_day and day in total_by_day:
            p2, p1, total = financing_by_day[day], dict(ex)[day], total_by_day[day]
            decimals = _exact_decimals(total, p2, p1)
            line = lines["votes"].format(total=_sign_text(total, decimals, lang), p2=_sign_text(p2, decimals, lang), p1=_sign_text(p1, decimals, lang))
            moved = piece3(day)
            third = lines["piece3_missing"] if moved is None else lines["piece3_zero"] if moved == 0 else lines["piece3_moves"].format(p3=_sign_text(moved, 3 if moved != round(moved) else 0, lang))
            breakdown.update(total=total, piece2=p2, piece1=p1, piece3=moved, decimals=decimals)
            breakdown["text_" + lang] = line
            breakdown["piece3_" + lang] = third
        else:
            breakdown["text_" + lang] = lines["unavailable"]
            breakdown["piece3_" + lang] = ""
    fiscal["vote_breakdown"] = breakdown
    card["breakdown_es"], card["breakdown_en"] = breakdown["text_es"], breakdown["text_en"]


def finalize(cfg, blocks, hist_dir=None):
    now = datetime.now(ZoneInfo(cfg["timezone_source"]))
    bank, fiscal, rates, transmission = (blocks.get(key) for key in ("central_bank", "fiscal", "rates", "banking"))
    if bank and rates:
        bank_flows(cfg, bank, rates, now.date())
        bank["signals"]["repo_led"] = cfg["t597u"]["funding"]["repo_led"]
        bank["series"].pop("government_account", None)
        bank["series"].pop("ways_and_means", None)
        bank["series"].pop("dwf_usage", None)
        for key in ("str_outstanding_ops", "iltr_outstanding_ops"):
            bank["derived"].pop(key, None)
        for key in ("str_auction_result", "iltr_auction_result"):
            bank["series"].pop(key, None)
    if fiscal:
        for key in ("net_issuance_private_daily", "dmo_gilt_auction"):
            fiscal["derived"].pop(key, None)
        auction = cfg["blocks"]["fiscal"]["series"]["dmo_gilt_auction"]
        fiscal["series"]["dmo_gilt_auction"] = dict(
            entry("dmo_gilt_auction", [], auction["label"], "event", "ratio", cfg, "DMO:D2.1A"),
            origin=auction["source"], withheld_cause=auction["withheld_cause"], display_only=True)
        for key in ("net_issuance", "gilt_redemptions_private_next_4w", "gilt_coupons_private_next_4w", "tbill_maturities_next_4w"):
            if key in fiscal["derived"]:
                fiscal["derived"][key]["display_only"] = True
        fiscal_flow(cfg, fiscal, now.date())
        fiscal_breakdown(cfg, fiscal, bank, now.date())
        from .provisional_gbp import attach as provisional_attach
        provisional_attach(cfg, fiscal, hist_dir)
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
    annotate_entries(cfg, blocks)


def price_transmission(cfg, bank, rates, curves, now):
    """Compare all four prices on the same reference dates."""
    from .calendar_gbp import market_yield_clock
    from .blocks_gbp import sonia_entry

    derived = bank["derived"]
    spec = cfg["t597u"]["price_transmission"]
    for key, tenor in (("ois_2y", 2), ("ois_5y", 5)):
        card = entry(key, curves.get(key, []), f"GBP OIS spot yield ({tenor} years)", "daily", "%", cfg,
                     spec["latest_url"])
        if card["date"]:
            card.update(reference_date=card["date"], **market_yield_clock(cfg, card["date"], now))
        derived[key] = card
    derived["overnight_minus_policy_bps"] = dict(rates["derived"]["overnight_minus_policy_bps"], display_only=True)
    gilt = dict(rates["series"]["bond_5y"], display_only=True)
    if gilt["date"]:
        gilt.update(market_yield_clock(cfg, gilt["date"], now, iadb=True))
    derived["bond_5y"] = gilt
    inputs = [derived[key] for key in spec["inputs"]]
    history = [dict(zip(e.get("history", {}).get("dates", []), e.get("history", {}).get("values", []))) for e in inputs]
    common = sorted(set.intersection(*(set(h) for h in history)))
    score = []
    for prior, current in zip(common, common[1:]):
        # A sign is dimensionless, so percentage points and basis points need no scale conversion.
        score.append((current, _sign(sum(_sign(h[prior] - h[current]) for h in history))))
    card = sonia_entry("price_transmission", score, "Price transmission", "score", cfg,
                       "derived:SONIA spread, OIS 2y, OIS 5y, IUDSNPY", now=now)
    if card.get("date"):
        clocks = [market_yield_clock(cfg, card["date"], now, iadb=iadb) for iadb in (False, True)]
        deadline = max(datetime.fromisoformat(value) for value in
                       [card["next_publication_at"], *(clock["grace_through_at"] for clock in clocks)])
        card.update(status="stale" if now >= deadline else "fresh", calendar_status="stale" if now >= deadline else "fresh",
                    grace_through_at=deadline.isoformat())
    if any(e.get("status") not in CURRENT for e in inputs):
        if card.get("value") is not None:
            card.update(status="stale", calendar_status="stale")
        card["withheld_cause"] = "A dated source price is unavailable"
        due = [e["next_publication"] for e in inputs if e.get("status") not in CURRENT and e.get("next_publication")]
        if due:
            card["next_publication"] = min(due)
    card["level"] = "WATCH" if card.get("value") == -1 else "SAFE" if card.get("value") is not None else "NO DATA"
    price_level = "NORMAL" if card["level"] == "SAFE" else card["level"]
    card["price_inputs"] = {key: {"date": e.get("date"), "value": e.get("value"), "level": price_level}
                            for key, e in zip(spec["inputs"], inputs)}
    derived["price_transmission"] = card
    bank["as_of"] = max((e["date"] for e in inputs if e.get("date") and e.get("status") in CURRENT), default=bank["as_of"])


def latest_observations(blocks):
    """Newest dated numeric daily observation per layer, with slower controls if needed."""
    candidates = {}
    preferred = {
        "central_bank": {"overnight_minus_policy_bps", "repo_apf_net_weekly"},
        "fiscal": {"net_treasury_financing_weekly", "gross_marketable_debt"},
        "banking": {"price_transmission", "ois_2y"},
        "rates": {"overnight_rate", "funding_stress_5d"},
    }
    for name, block in blocks.items():
        entries = [(section, key, item) for section in ("series", "derived") for key, item in block.get(section, {}).items()
                   if item.get("status") in CURRENT | {"reference"} and item.get("date") and not item.get("display_only")
                   and isinstance(item.get("value"), (int, float)) and not isinstance(item["value"], bool)]
        if entries:
            candidates[name] = max(entries, key=lambda row: (row[2].get("frequency") == "daily",
                                    row[2].get("status") != "reference", row[2]["date"], row[1] in preferred.get(name, set())))
    return candidates


def annotate_states(node, parent=None):
    """Add dynamic twins beside the engine codes using the common dictionaries."""
    from . import narrative as N

    if isinstance(node, list):
        for item in node:
            annotate_states(item, parent)
        return
    if not isinstance(node, dict):
        return
    common_levels_es = dict(N.LEVEL_ES_SERIES, NORMAL="NORMAL", FRICTION="FRICCIÓN",
                            **{"FLOOR LEAK": "FUGA DEL SUELO", "FLOOR LEAK WATCH": "VIGILANCIA DE FUGA DEL SUELO"})
    common_levels_en = dict(N.LEVEL_EN_SERIES, NORMAL="NORMAL", FRICTION="FRICTION",
                            **{"FLOOR LEAK": "FLOOR LEAK", "FLOOR LEAK WATCH": "FLOOR LEAK WATCH"})
    for key, value in list(node.items()):
        pair = None
        if key in {"regime", "raw_regime", "confirmed"} or parent == "state" and key in {"raw", "candidate"}:
            pair = (N.REGIME_ES, N.REGIME_EN)
        elif key in {"level", "reserves_level", "spread_level"}:
            pair = (common_levels_es, common_levels_en)
        elif key == "phase":
            pair = (N.PHASE_ES, N.PHASE_EN)
        elif key == "signal":
            pair = (N.SIGNAL_ES, N.SIGNAL_EN)
        elif key == "label" and parent == "signals":
            pair = (N.REGIME_ES | {"FLOOR INTACT": "SUELO ESTABLE", "FLOOR FRICTION": "FRICCIÓN DE SUELO",
                                   "FUNDING STRESS": "ESTRÉS DE FINANCIACIÓN", "SIN DATO NUEVO": "SIN DATO NUEVO"},
                    N.REGIME_EN | {"FLOOR INTACT": "FLOOR INTACT", "FLOOR FRICTION": "FLOOR FRICTION",
                                   "FUNDING STRESS": "FUNDING STRESS", "SIN DATO NUEVO": "NO NEW DATA"})
        if pair and isinstance(value, str):
            for suffix, mapping in zip(("_es", "_en"), pair):
                if value in mapping:
                    node[key + suffix] = mapping[value]
        if isinstance(value, (dict, list)) and not key.endswith(("_en", "_es")):
            annotate_states(value, key)


def annotate_entries(cfg, blocks):
    for block in blocks.values():
        for section in ("series", "derived"):
            for key, item in block.get(section, {}).items():
                translated = cfg["t597u"]["labels_es"].get(key)
                if translated:
                    item.setdefault("label_es", translated)
                if item.get("label"):
                    item.setdefault("label_en", item["label"])
                if item.get("level") == "SAFE":
                    item["level_en"] = "NORMAL"
                if item.get("age_days") is not None:
                    item["age_days"] = max(0, item["age_days"])
    rates = (blocks.get("rates") or {}).get("derived", {})
    band = rates.get("band_position")
    if band and band.get("thresholds") and not band["thresholds"].get("two_sided"):
        band["thresholds"] = {"levels": band["thresholds"], "two_sided": True, "direction": "higher_worse",
                              "levels_en": {"floor_leak_low": "FLOOR LEAK", "floor_leak_watch_low": "FLOOR LEAK WATCH",
                                            "watch": "WATCH", "stress": "STRESS"}}


def narrative_slots(blocks, regime, streaks, ledger, f5, header):
    from . import narrative as N

    latest = latest_observations(blocks)
    es_labels = {
        "overnight_rate": "SONIA", "overnight_minus_policy_bps": "SONIA menos Bank Rate",
        "gross_marketable_debt": "Deuda bruta negociable",
        "reserves": "Reservas bancarias", "apf_gilt_stock": "Saldo de gilts del APF", "apf_sales_weekly": "Ventas de gilts del APF",
        "coupons_private_paid": "Cupones de gilts", "funding_stress_5d": "Media de cinco sesiones de SONIA menos Bank Rate",
        "price_transmission": "Transmisión por precio", "ois_2y": "OIS GBP a dos años", "ois_5y": "OIS GBP a cinco años",
        "bond_5y": "Gilt a cinco años",
    }

    def value(item, field, raw):
        unit = item.get("unit")
        if unit in ("GBP millions", "GBP billions"):
            bn = raw / 1000 if unit == "GBP millions" else raw
            scale, tag, decimals = (1000, " tn", 2) if abs(bn) >= 1000 else (1, " bn", 1)
            return "£" + ledger.num(bn / scale, field, "money", tag.strip(), decimals) + tag
        kind, suffix = {"bps": ("bps", " bp"), "%": ("rate", "%")}.get(unit, ("ratio", ""))
        return ledger.num(raw, field, kind, unit or "") + suffix

    def metric(name, section, key, item, delta=False):
        if not item.get("date") or not isinstance(item.get("value"), (int, float)):
            return ""
        field = f"{name}.{section}.{key}"
        label = N._t(es_labels.get(key, item.get("label_es", item.get("label", key))), item.get("label_en", item.get("label", key)))
        ledger.structural.append(label)
        parts = [f"{label} {value(item, field + '.value', item['value'])} ({item['date']})"]
        if delta and item.get("frequency") == "daily":
            for n, period in ((5, N._t("cinco sesiones", "five sessions")), (20, N._t("veinte sesiones", "twenty sessions"))):
                change = N._delta(item, n)
                if change is not None:
                    parts.append(f"Δ {period} {value(item, field + f'.delta_{n}', change)}")
        return " · ".join(parts)

    def lead(name, fallback):
        return metric(name, *latest[name], delta=True) if name in latest else fallback

    def control(name, section, key):
        item = (blocks.get(name) or {}).get(section, {}).get(key) or {}
        if item.get("status") in CURRENT | {"reference"}:
            text = metric(name, section, key, item)
            if text:
                return N._t("Control ", "Control ") + text
        return ""

    def line(slot, name, fallback, *rest):
        return f"F{slot}. " + " · ".join(x for x in [lead(name, fallback), *rest] if x) + "."

    reg = regime.get("regimes", {})
    cb = N._t("Banco central", "Central bank")
    fi = N._t("Tesoro", "Treasury")
    issuance = blocks.get("fiscal", {}).get("derived", {}).get("net_issuance", {})
    f4 = metric("fiscal", "derived", "net_issuance", issuance) if issuance.get("status") in CURRENT else ""
    coupons = blocks.get("fiscal", {}).get("derived", {}).get("gilt_coupons_private_5d", {})
    if f4 and coupons.get("status") in CURRENT and coupons.get("value") and coupons.get("date") == issuance.get("date"):
        # t604u: coupons in the same window are cited apart, never added to net issuance
        f4 += " · " + metric("fiscal", "derived", "gilt_coupons_private_5d", coupons)
    if not f4:
        f4 = N._t("Emisión neta de cinco sesiones sin dato disponible", "Five-session net issuance unavailable")
    return " · ".join((lead("rates", N._t("Libra esterlina", "Pound sterling")), header)), [
        line(1, "central_bank", cb, control("central_bank", "series", "reserves"),
             f"{cb} {N._reg_txt(reg.get('central_bank', {}).get('regime'))}, {N._ordinal(streaks['central_bank'], ledger, 'streaks.central_bank')}"),
        line(2, "central_bank", cb, control("central_bank", "series", "apf_gilt_stock"), control("central_bank", "series", "apf_sales_weekly")),
        line(3, "fiscal", fi, control("fiscal", "derived", "exchequer_residual_weekly"),
             f"{fi} {N._reg_txt(reg.get('fiscal', {}).get('regime'))}, {N._ordinal(streaks['fiscal'], ledger, 'streaks.fiscal')}"),
        f"F4. {f4}.",
        "F5. " + lead("rates", "") + (" · " if "rates" in latest else "") + f5.removeprefix("F5. "),
        line(6, "rates", "SONIA", control("rates", "derived", "funding_stress_5d")),
        line(7, "banking", N._t("Transmisión por precio", "Price transmission")),
    ]
