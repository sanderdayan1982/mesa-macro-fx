"""t569u + t570u (órdenes de Sander 05/07-dic-2026) · CHF · punto 0 de la orden base (ORDEN_ENZO_CHF_PROXIES.md): arreglos previos.

  0.1 Los tipos del SNB (oficial, remuneración hasta / por encima del umbral, factor umbral, tipo especial) y el SARON se leen del fichero vivo
      del SNB interestRates.xlsx (sale el mismo día; SARON T-1). El cubo snbgwdzid queda como histórico: se publica en paquete semanal el
      lunes a las 10:00 CET (no «daily T-1»). Un mismo reloj para todo el cubo (calendario snb_weekly_mon) y otro para todo el fichero
      (snb_rates_daily_t1): un tipo que solo cambia por decisión de política no caduca mientras su fuente esté al día.
  0.2 zirepo: edición mensual con filas diarias (calendario snb_zirepo_edition) y fecha real del dato.
  0.4 Base monetaria: un solo registro (central_bank.monetary_base = snbmoba:N2, «Utilisation: monetary base» = N1 + GB); se quita el
      duplicado banking.monetary_base_monthly.
Las claves de datos 'snbgwdzid:*' se amplían en memoria con las filas de interestRates.xlsx (los CSV de history/chf/snbgwdzid:* siguen
siendo solo del cubo; el fichero vivo tiene su propio histórico 'snbrates:*')."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from . import quality as Q
from . import series as S
from .series import Series

# cubo snbgwdzid → columna de interestRates.xlsx (mismas magnitudes y unidades: % y factor)
XLSX_OF_CUBE = {"snbgwdzid:LZ": "snbrates:SNBLZ", "snbgwdzid:ENG": "snbrates:Sondersatz", "snbgwdzid:ZIGBL": "snbrates:SNBGIRO1",
                "snbgwdzid:ZIG": "snbrates:SNBGIRO2", "snbgwdzid:ZIABP": "snbrates:Zinsabschlag", "snbgwdzid:FREI": "snbrates:SNBFBF",
                "snbgwdzid:SARON": "snbrates:SARH"}
CAL_DAILY, CAL_CUBE, CAL_ZIREPO = "snb_rates_daily_t1", "snb_weekly_mon", "snb_zirepo_edition"


def _today() -> date:
    return datetime.now(timezone.utc).date()


def merge_daily_file(data: Dict[str, Series]) -> Dict[str, dict]:
    """Amplía cada serie del cubo con las filas del fichero del día (el fichero manda en las fechas que cubre). → {clave: {último del cubo,
    último del fichero, fuente del último dato, diferencias en el solape}}."""
    out = {}
    for ck, xk in XLSX_OF_CUBE.items():
        cube, xl = S.clean(data.get(ck, [])), S.clean(data.get(xk, []))
        if not xl:
            continue
        cd = dict(cube)
        diffs = [(d, cd[d], v) for d, v in xl if d in cd and abs(cd[d] - v) > 1e-9]
        merged = dict(cube)
        merged.update(dict(xl))
        data[ck] = S.clean(sorted(merged.items()))
        out[ck] = {"cube_last": cube[-1][0] if cube else None, "file_last": xl[-1][0], "last_from": "interestRates.xlsx" if (not cube or xl[-1][0] >= cube[-1][0]) else "snbgwdzid",
                   "overlap_mismatches": diffs[:5], "overlap_mismatch_count": len(diffs)}
    return out


def _apply(e: dict, cal: str, cfg: dict) -> None:
    if not isinstance(e, dict) or not e.get("date") or e.get("status") in ("unavailable", "incoherent", "reference"):
        return
    r = Q.real_calendar_freshness(date.fromisoformat(str(e["date"])[:10]), _today(), cal, cfg)
    e["status"] = r["status"] if e.get("status") not in ("degraded", "incoherent") else e["status"]
    e["calendar_status"] = r["status"]
    for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
        e.pop(k, None)
        if r.get(k):
            e[k] = r[k]


def point0(cfg: dict, blocks: Dict[str, dict], merged: Dict[str, dict]) -> dict:
    """Aplica 0.1, 0.2 y 0.4 sobre los bloques ya construidos. → resumen para el oplog."""
    done: List[str] = []
    for bname in ("central_bank", "rates"):
        for k, e in ((blocks.get(bname) or {}).get("series") or {}).items():
            sid = (e or {}).get("source_id") or ""
            if sid in XLSX_OF_CUBE:
                m = merged.get(sid) or {}
                from_file = m.get("last_from") == "interestRates.xlsx" and m.get("file_last") == e.get("date")
                e["source_id"] = XLSX_OF_CUBE[sid] if from_file else sid
                e["source_history_id"] = sid
                e["source_note"] = ("interestRates.xlsx (fuente del día, SNB) · histórico del cubo snbgwdzid (paquete semanal del lunes 10:00 CET)" if from_file
                                    else "cubo snbgwdzid (paquete semanal del lunes 10:00 CET); interestRates.xlsx no disponible en esta ejecución")
                e["frequency"] = "daily"
                _apply(e, CAL_DAILY if from_file else CAL_CUBE, cfg)
                done.append("%s.%s" % (bname, k))
            elif sid.startswith("zirepo:"):
                _apply(e, CAL_ZIREPO, cfg)
                e["equivalence_note"] = "SNB zirepo: edición mensual con filas diarias; fecha real del último dato (no del día de publicación)"
                done.append("%s.%s" % (bname, k))
    bk = (blocks.get("banking") or {}).get("series") or {}
    dup = bk.pop("monetary_base_monthly", None) is not None
    mb = ((blocks.get("central_bank") or {}).get("series") or {}).get("monetary_base")
    if isinstance(mb, dict):
        mb["label"] = "Monetary base (SNB, monthly average: banknotes in circulation + sight deposits of domestic banks)"
        mb["label_es"] = "Base monetaria (SNB, media mensual: billetes en circulación + depósitos a la vista de bancos nacionales)"
    return {"calendars_applied": done, "monetary_base_duplicate_removed": dup, "merged": merged}


def efv_records(workbook):
    from .providers_chf import EfvAuctionsProvider, xlsx_sheets

    return [row for year, cells in xlsx_sheets(workbook).items()
            if year.isdecimal() and int(year) >= 2019 for row in EfvAuctionsProvider._table(cells)]


def fetch_markets(cfg, raw_dir, source_error):
    import json
    from pathlib import Path
    from subprocess import SubprocessError
    from .providers import ProviderError
    from .providers_chf import SnbDailyOperationsProvider as Provider, _http

    sources = cfg["t569u"]["market_sources"]
    loaders = {
        "repos": lambda: Provider.fetch_pdf(sources["repos"], Provider.repos),
        "bills": lambda: Provider.fetch_pdf(sources["bills"], Provider.bills),
        "bills_calendar": lambda: Provider.bills_calendar(_http(sources["bills_calendar"], timeout=45)),
        "notices": lambda: Provider.support_notices(_http(sources["notices"], timeout=20, retries=1)),
    }
    for url in cfg["t569u"]["release_calendar"]["value"]:
        year = url.rsplit("_", 1)[-1].split(".")[0]
        loaders["snb_calendar_" + year] = lambda url=url: Provider.publication_calendar(_http(url, timeout=20, retries=1))
    for key, url in cfg["t569u"]["efv_calendars"].items():
        kind, year = key.rsplit("_", 1)
        if int(year) >= _today().year:
            loaders[key] = lambda url=url, kind=kind: Provider.fetch_pdf(url, lambda layout: Provider.efv_calendar(layout, kind))
    out = {}
    for key, load in loaders.items():
        path = Path(raw_dir) / ("t569u_" + key + ".json")
        try:
            out[key] = load()
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(out[key]), encoding="utf-8")
            tmp.replace(path)
        except (ProviderError, OSError, SubprocessError, ValueError):
            source_error(key, RuntimeError("SNB publication unavailable or unreadable"))
            if path.exists():
                out[key] = json.loads(path.read_text(encoding="utf-8"))
    return out


def _entry(cfg, key, values, en, es, frequency, unit, source, calendar=None, **metadata):
    from .blocks import entry

    out = entry(key, values, en, frequency, unit, cfg, source_id=source, freshness_calendar=calendar)
    out.update(label_en=en, label_es=es, **metadata)
    return out


def _approx(cfg, key, values, en, es, frequency, unit, source, calendar=None):
    return _entry(cfg, key, values, en + " · approximation", es + " · aproximación", frequency, unit,
                  source, calendar, approximation=True, validation="CALIBRACION_CHF.md")


def period_start(day):
    first = day.replace(day=20)
    return first if day >= first else Q._shift_month(first, -1)


def _edition_date(day, lag, dates=(), release_day=None, historical_rule=None):
    month = Q._shift_month(day.replace(day=1), lag)
    if release_day is not None:  # legacy synthetic clocks
        return month.replace(day=release_day).isoformat()
    if dates and month.isoformat()[:7] < dates[0][:7]:
        # The 2026–2027 feeds do not attest individual earlier releases.
        if historical_rule == "last_working_day":
            return _last_business_day(month, ()).isoformat()
        if historical_rule == "first_working_day_after_20":
            return Q._next_bd(month.replace(day=20), ()).isoformat()
        if historical_rule == "first_working_day":
            return Q._next_bd(month - timedelta(days=1), ()).isoformat()
    return next((d for d in dates if d[:7] == month.isoformat()[:7]), None)


def _published_monthly(rows, release=None, **timing):
    actual = release or {}
    dated = [(actual["published"] if actual.get("observation") == d else
              _edition_date(date.fromisoformat(d), **timing), v) for d, v in rows]
    return sorted((d, v) for d, v in dated if d)


def reserve_compliance(gu, requirement, timing):
    from statistics import mean
    from .funding_cad import step_value

    available = _published_monthly(requirement, **timing)
    values, group, last_period = [], [], None
    for d, v in gu:
        day = date.fromisoformat(d)
        period = period_start(day)
        if period != last_period:
            group = []
            last_period = period
        group.append(v)
        ga = step_value(available, d)
        if ga:
            values.append((d, round(100 * (v if day.day == 19 else mean(group)) / ga, 4)))
    return values


def monetary_base(gi, banknotes, timing):
    from statistics import mean
    from .funding_cad import step_value

    available = _published_monthly(banknotes, **timing)
    values, group, last_month = [], [], None
    for d, v in gi:
        if d[:7] != last_month:
            group = []
            last_month = d[:7]
        group.append(v)
        notes = step_value(available, d)
        if notes is not None:
            values.append((d, round(mean(group) + notes, 4)))
    return values


def _central_bank_approximations(cfg, cb, data, today, releases):
    series, derived = cb["series"], cb["derived"]
    gu = S.clean(data.get("snbgwdmigirow:GU", []))
    ga = S.clean(data.get("bamire:TB|GA", []))
    gi = S.clean(data.get("snbgwdchfsgw:GI", []))
    timing = cfg["t569u"]["release_timing"]
    series["reserve_compliance_monthly"] = series.pop("min_reserve_compliance_pct")
    series["reserve_compliance_monthly"].update(
        label_en="Minimum reserve compliance · monthly reference", label_es="Cumplimiento de reservas mínimas · referencia mensual")
    compliance = reserve_compliance(gu, ga, {**timing["bamire"]["value"], "release": releases.get("bamire:TB|GA")})
    series["min_reserve_compliance_pct"] = _approx(
        cfg, "min_reserve_compliance_pct", compliance, "Minimum reserve compliance", "Cumplimiento de reservas mínimas",
        "weekly", "%", "snbgwdmigirow:GU + bamire:TB|GA", CAL_CUBE)
    derived["excess_to_required_ratio"] = _approx(
        cfg, "excess_to_required_ratio", [(d, v / 100) for d, v in compliance],
        "Eligible sight deposits / minimum reserves", "Depósitos a la vista computables / reservas mínimas",
        "weekly", "x", "snbgwdmigirow:GU + bamire:TB|GA", CAL_CUBE)
    derived["excess_to_required_ratio"]["display_only"] = True
    base = [(d, v) for d, v in monetary_base(gi, S.clean(data.get("snbbipo:N", [])), {**timing["snbbipo"]["value"], "release": releases.get("snbbipo:N")})
            if d[:7] == today.isoformat()[:7] or (gi and gi[-1][0][:7] == today.isoformat()[:7])]
    series["monetary_base"] = _approx(cfg, "monetary_base", base, "Monetary base (month-to-date average)",
                                      "Base monetaria (media del mes)", "weekly", "CHF mn",
                                      "snbgwdchfsgw:GI + snbbipo:N", CAL_CUBE)
    series["sight_deposits_domestic_weekly"].update(
        label_en="Domestic banks’ sight deposits (weekly average)",
        label_es="Depósitos a la vista de bancos nacionales (media semanal)")
    series["other_sight_deposits_weekly"].update(
        label_en="Other sight deposits (mix: Confederation, foreign and others)",
        label_es="Otros depósitos a la vista (mezcla: Confederación, extranjeros y otros)", display_only=True)
    series["other_sight_deposits_weekly"].pop("equivalence_note", None)
    series["secured_loans"].update(label_en="Secured loans", label_es="Préstamos garantizados")
    for key in ("sight_deposits_domestic_monthly",):
        series.pop(key, None)


def _market_entries(cfg, cb, data, markets, today):
    from collections import defaultdict

    derived = cb["derived"]
    source = cfg["t569u"]["market_sources"]
    saron = dict(S.clean(data.get("snbgwdzid:SARON", [])))
    policy = dict(S.clean(data.get("snbgwdzid:LZ", [])))
    published, repos = markets.get("repos", (None, []))
    by_day = defaultdict(list)
    for row in repos:
        operation = dict(row)
        day = row["date"]
        if operation["spread_bps"] is None and operation["rate_pct"] is not None and day in policy:
            operation["spread_bps"] = round(100 * (operation["rate_pct"] - policy[day]), 4)
        by_day[day].append(operation)

    days = []
    if published and by_day:
        d = date.fromisoformat(min(by_day))
        end = min(today, date.fromisoformat(published) - timedelta(days=1))
        holidays = Q._holidays(cfg, "ch_holidays")
        while d <= end:
            key = d.isoformat()
            if key in by_day or (d.weekday() < 5 and key not in holidays):
                ops = by_day[key]
                ct = any(r["side"] == "CT" for r in ops)
                cp = any(r["side"] == "CP" for r in ops)
                days.append({"date": key, "ct": ct, "cp": cp, "repo_supply_en": "Reported" if cp else "≈0",
                             "repo_supply_es": "Publicado" if cp else "≈0", "operations": ops})
            d += timedelta(days=1)

    derived["snb_operations"] = _entry(
        cfg, "snb_operations", [(row["date"], int(row["cp"])) for row in days],
        "SNB operations (no amounts)", "Operaciones del SNB (sin importe)", "daily", "binary", source["repos"],
        CAL_DAILY, observations=days[-30:])
    if published and derived["snb_operations"].get("date"):
        derived["snb_operations"]["published"] = published

    bills = []
    for row in markets.get("bills", []):
        d = row["date"]
        if d <= today.isoformat():
            spread = round(100 * (row["yield_pct"] - saron[d]), 4) if d in saron else None
            bills.append(dict(row, spread_bps=spread))
    for key, term28, label, es in (
        ("snb_bills_28d_yield", True, "SNB Bills 28-day marginal yield", "Rendimiento marginal de SNB Bills a 28 días"),
        ("snb_bills_long_yield", False, "SNB Bills longer maturities", "SNB Bills a plazos largos"),
    ):
        auctions = sorted((r for r in bills if (r["term_days"] == 28) == term28), key=lambda r: (r["date"], r["term_days"]))
        derived[key] = _entry(cfg, key, [(r["date"], r["yield_pct"]) for r in auctions], label, es,
                              "weekly", "%", source["bills"], auctions=auctions[-20:])
        if auctions:
            derived[key]["published"] = Q._next_bd(date.fromisoformat(auctions[-1]["date"]), Q._holidays(cfg, "ch_holidays")).isoformat()
    spread_key = "bills_yield_minus_saron_bps"
    derived[spread_key] = _entry(cfg, spread_key, [(r["date"], r["spread_bps"]) for r in bills if r["term_days"] == 28],
                                 "SNB Bills 28-day marginal yield − same-day SARON", "Rendimiento marginal de SNB Bills a 28 días − SARON del día",
                                 "weekly", "bps", source["bills"])
    calendar = {r["isin"]: r for r in bills + markets.get("bills_calendar", []) if r["maturity_date"] > today.isoformat()}
    cb["series"]["bills_maturity_ladder"] = _entry(
        cfg, "bills_maturity_ladder", [], "SNB Bills maturity schedule", "Calendario de vencimientos de SNB Bills",
        "event", "ISIN", source["bills_calendar"], scheduled=sorted(calendar.values(), key=lambda r: r["maturity_date"]),
        display_only=True)
    for row in cb["series"]["bills_maturity_ladder"]["scheduled"]:
        row.pop("yield_pct", None)
        row.pop("spread_bps", None)
    return {row["date"] for row in days if row["cp"]}


def finalize(cfg, blocks, data, merged, efv, markets, today, hist_dir=None, releases=None):
    releases = releases or {}
    timing = {}
    for key, spec in cfg["t569u"]["release_timing"].items():
        dates = {d[:7]: d for d in spec["value"]["dates"]}
        for name, calendar in markets.items():
            if name.startswith("snb_calendar_"):
                dates.update((d[:7], d) for d in calendar[spec["publication_set"]])
        timing[key] = {**spec, "value": {**spec["value"], "dates": sorted(dates.values())}}
    cfg = {**cfg, "t569u": {**cfg["t569u"], "release_timing": timing}}
    result = point0(cfg, blocks, merged)
    _central_bank_approximations(cfg, blocks["central_bank"], data, today, releases)
    support = _market_entries(cfg, blocks["central_bank"], data, markets, today)
    support.update(d for d in markets.get("notices", []) if d <= today.isoformat())
    fiscal = blocks["fiscal"]
    fiscal["series"].pop("mmdrc_3m_yield_monthly", None)
    from .providers_chf import EfvAuctionsProvider as Provider, _serial_to_iso

    records = Provider.mmdrc_3m(efv.get("mmdrc", []), cfg["t569u"]["mmdrc_tenor_days"]["value"])
    values = Provider.series_mmdrc([r for r in records if r["_date"] <= today.isoformat()])
    key = "mmdrc_3m_yield"
    mmdrc = _approx(cfg, key, values["mmdrc_yield"], "Three-month Treasury bill auction yield",
                    "Rendimiento de subasta de letras del Tesoro a tres meses", "weekly", "%",
                    cfg["sources"]["efv_mmdrc_auctions"]["url"])
    auctions = {r["_date"]: _serial_to_iso(r["settlement"]) for r in records if r.get("settlement")}
    mmdrc["settlement_date"] = auctions.get(mmdrc["date"])
    if mmdrc.get("date"):
        mmdrc["published"] = mmdrc["date"]  # EFV result release on auction day after close
    mmdrc["scheduled"] = [{"date": d, "settlement_date": settle} for d, settle in sorted(auctions.items())
                           if settle and settle > today.isoformat()]
    blocks["rates"]["series"][key] = mmdrc
    fiscal["series"]["mmdrc_3m_auction_yield"] = mmdrc
    fiscal["derived"]["mmdrc_bid_to_cover"] = _entry(
        cfg, "mmdrc_bid_to_cover", values["mmdrc_btc"], "Treasury bill demand", "Demanda de letras del Tesoro",
        "weekly", "x", cfg["sources"]["efv_mmdrc_auctions"]["url"])
    _check_band(cfg, blocks, data)
    _, funding_rows = _rates_entries(cfg, blocks, data, support, hist_dir)
    mortgage = _banking_entries(cfg, blocks["banking"], data, releases)
    retire(cfg, blocks)
    for name, block in blocks.items():
        block["methodology"] = "t569u"
        block["equivalence_note"] = cfg["t569u"]["layers"][name]["summary_en"]
    _calendars_and_phases(cfg, blocks, efv, markets, today)
    weekly = _weekly_issuance(cfg, fiscal, today) or []
    apply_calendars(cfg, blocks, today, releases)
    # t578u: the fiscal layer votes with a flow (completed-week net issuance to the private sector, − = drain), not with auction cover
    fiscal["derived"]["mmdrc_bid_to_cover"].update(role="context_demand", regime_vote=False,
        context_note_en="Auction cover is demand/price, not a reserve flow: context card, does not vote (t578u)",
        context_note_es="La cobertura de la subasta es demanda o precio, no un flujo de reservas: tarjeta de contexto, no vota (t578u)")
    for name, changes in (
        ("central_bank", S.diff_series(S.clean(data.get("snbgwdchfsgw:GI", [])))),
        ("fiscal", weekly),
        ("banking", S.diff_series(mortgage, 5, -1)),
        ("rates", [(row["date"], -row["mean5_bps"]) for row in funding_rows if row["mean5_bps"] is not None]),
    ):
        _layer(cfg, name, blocks[name], cfg["t569u"]["layers"][name], changes, today)
        if cfg["t569u"]["layers"][name].get("method_tag"):
            blocks[name]["signals"]["method_tag"] = cfg["t569u"]["layers"][name]["method_tag"]
    cb = blocks["central_bank"]
    cb["derived"]["balance_sheet_phase"] = balance_phase(
        cfg["t569u"]["phases"], data, releases, cb["series"]["mm_operations_supplied_month"],
        cb["derived"]["snb_operations"], markets.get("notices", []), today)
    phase = cb["derived"]["balance_sheet_phase"]["phase"]
    if phase:
        cb["signals"]["flags"].append("PHASE_" + phase)
    fiscal["derived"]["mmdrc_bid_to_cover"]["published"] = mmdrc.get("published")
    return result


def headroom_periods(interest_date, count=36, lag=3):
    """Consecutive minimum-reserve periods ordered from RP1 through RP36."""
    end = Q._shift_month(interest_date.replace(day=20), -lag)
    return [(start, Q._shift_month(start, 1) - timedelta(days=1))
            for start in (Q._shift_month(end, -i) for i in range(count - 1, -1, -1))]


def headroom(gi, factors, requirements, count, lag):
    from statistics import mean
    from .funding_cad import step_value

    by_month = {d[:7]: v for d, v in requirements}
    out = []
    for d, amount in gi:
        periods = headroom_periods(date.fromisoformat(d), count, lag)
        values = [by_month.get(start.isoformat()[:7]) for start, _ in periods]
        factor = step_value(factors, d)
        if factor and all(v is not None and v > 0 for v in values):
            out.append((d, round(amount / (factor * mean(values)), 6)))
    return out


def mortgage_approximation(curve, mortgages, timing, window):
    from collections import defaultdict
    from statistics import mean
    from .funding_cad import step_value

    monthly_curve = defaultdict(list)
    for d, v in curve:
        monthly_curve[d[:7]].append(v)
    monthly_spread = {d[:7]: v - mean(monthly_curve[d[:7]]) for d, v in mortgages if d[:7] in monthly_curve}
    month_end = {d[:7]: d for d, _ in mortgages}
    margin = []
    for month in sorted(monthly_spread):
        d = date.fromisoformat(month + "-01")
        months = [Q._shift_month(d, -i).isoformat()[:7] for i in range(window)]
        if all(m in monthly_spread for m in months):
            value = mean(monthly_spread[m] for m in months)
            margin.extend(_published_monthly([(month_end[month], value)], **timing))
    result, used = [], []
    for d, value in curve:
        diff = step_value(margin, d)
        if diff is not None:
            result.append((d, round(value + diff, 6)))
            used.append((d, round(diff, 6)))
    return result, used


def _rates_entries(cfg, blocks, data, support_days, hist_dir):
    from pathlib import Path
    from . import funding_chf

    t = cfg["t569u"]
    cb, rates = blocks["central_bank"], blocks["rates"]
    entries, derived = rates["series"], rates["derived"]
    saron = S.clean(data.get("snbgwdzid:SARON", []))
    policy = S.clean(data.get("snbgwdzid:LZ", []))
    rates_calendar = entries["saron"].get("calendar") or CAL_DAILY
    spread = S.merge_series(saron, policy, lambda a, b: round(100 * (a - b), 6))
    derived["saron_minus_policy_bps"] = _entry(cfg, "saron_minus_policy_bps", spread,
        "SARON − SNB policy rate", "SARON − tipo oficial del SNB", "daily", "bps", "SNB SARON + SNBLZ", rates_calendar)
    for term, code in (("sar1w", "H2"), ("sar1m", "H4"), ("sar3m", "H5"),
                       ("saron_1m_compound", "H6"), ("saron_3m_compound", "H7")):
        original = S.clean(data.get("zirepo:" + code, []))
        label = entries[term].get("label", term)
        entries[term] = _entry(cfg, term, original, label, t["zirepo_labels_es"][term], "daily", "%",
                               "zirepo:" + code, CAL_ZIREPO)
        if term in ("sar1w", "sar1m", "sar3m"):
            key = term + "_minus_saron_bps"
            values = S.merge_series(original, saron, lambda a, b: 100 * (a - b))
            derived[key] = _entry(cfg, key, values, term.upper() + " − SARON", term.upper() + " − SARON",
                                  "daily", "bps", "zirepo:" + code + " + SARON", CAL_ZIREPO)
    funding_spec = t["funding"]
    decided = t["decided"]
    crisis = decided["crisis_trigger"]
    floor = decided["stress_floor_bps"]
    ceiling = dict(S.merge_series(S.clean(data.get("snbrates:Sondersatz", [])),
                                  S.clean(data.get("snbrates:SNBLZ", [])), lambda a, b: round(100 * (a - b), 6)))
    rows = funding_chf.replay(funding_spec, spread, support_days, floor["value"], Q._holidays(cfg, "ch_holidays"),
                             ceiling_spread=ceiling, crisis_days=crisis["value"]["consecutive_days"])
    if hist_dir:
        funding_chf.validation_csv(Path(hist_dir).parents[1] / "validation" / "chf_funding_stress.csv", rows)
    funding = _entry(cfg, "funding_stress", [(r["date"], r["mean5_bps"]) for r in rows],
        "Funding stress · SARON − policy rate (5-day mean)", "Tensión de financiación · SARON − tipo (media de 5 días)",
        "daily", "bps", "SNB SARON + SNBLZ", rates_calendar, markers=t["sub_eras"], review_due=t["review_due"])
    if rows:
        last = rows[-1]
        level = last["level"]
        means = {r["date"]: r["mean5_bps"] for r in rows}
        chart_dates = [d for d, _ in spread if rows[0]["date"] <= d <= last["date"]]
        funding["history"] = {"dates": chart_dates, "values": [means.get(d) for d in chart_dates]}
        if last["mean5_bps"] is None:
            funding.update(date=last["date"], value=None, status="fresh" if level == "CRISIS" else "unavailable")
        funding.update(level={"NORMAL": "SAFE", "FRICTION": "WATCH"}.get(level, level), level_en=level,
                       era_thin=last["era_thin"], era_sessions=last["era_sessions"],
                       friction_confirmed=level != "NORMAL", support_in_window=last["support_in_window"],
                       thresholds={"levels": {"FRICTION": last.get("p80"), "STRESS": last.get("p97")},
                                   "stress_floor_bps": floor,
                                   "stress_gates_en": "STRESS requires the absolute floor, the daily spread above p80, and an SNB support operation within five sessions.",
                                   "crisis_trigger": crisis},
                       crisis_3d=last["crisis_3d"], ceiling_spread_bps=last["ceiling_spread_bps"])
    funding["band"] = {
        "floor_pct": round(policy[-1][1] + funding_spec["current_band"]["published_floor_offset_bps"] / 100, 6) if policy and _current(entries["special_rate"]) else None,
        "ceiling_pct": entries["special_rate"].get("value") if _current(entries["special_rate"]) else None,
        "origin": funding_spec["current_band"]["published_origin"],
    }
    derived["funding_stress"] = funding
    factor = S.clean(data.get("snbgwdzid:FREI", []))
    gi = S.clean(data.get("snbgwdchfsgw:GI", []))
    ga = S.clean(data.get("bamire:TB|GA", []))
    spec = t["headroom"]
    cb["derived"]["threshold_utilisation"] = _entry(
        cfg, "threshold_utilisation", headroom(gi, factor, ga, **spec["value"]), "threshold headroom — aggregate approximation",
        "Holgura del umbral — aproximación agregada", "weekly", "ratio", "snbgwdchfsgw:GI + snbgwdzid:FREI + bamire:TB|GA",
        CAL_CUBE, approximation=True, display_only=True, origin=spec["origin"])
    return spread, rows


def _banking_entries(cfg, banking, data, releases):
    t = cfg["t569u"]
    curves = {}
    for tenor, curve, mortgage in (("5y", "nss:J05M0", "zikrepro:05Q|50"), ("10y", "nss:J10M0", "zikrepro:05Q|10")):
        values, margin = mortgage_approximation(S.clean(data.get(curve, [])), S.clean(data.get(mortgage, [])),
            {**t["release_timing"]["zikrepro"]["value"], "release": releases.get(mortgage)}, t["mortgage_margin_months"]["value"])
        key = "mortgage_fixed_" + tenor
        e = _approx(cfg, key, values, f"{tenor} fixed mortgage rate", f"Tipo de hipoteca fija a {tenor[:-1]} años",
                    "daily", "%", curve + " + " + mortgage, CAL_DAILY)
        e["margin_pct_points"] = margin[-1][1] if margin else None
        if margin:
            e["margin_history"] = {"dates": [d for d, _ in margin[-120:]], "values": [v for _, v in margin[-120:]]}
        banking["derived"][key] = e
        curves[tenor] = values
    banking["derived"]["domestic_bank_reserves"] = _entry(cfg, "domestic_bank_reserves", data.get("snbgwdchfsgw:GI", []),
        "Domestic bank reserves at the SNB (weekly average)", "Reservas de bancos nacionales en el SNB (media semanal)",
        "weekly", "CHF mn", "snbgwdchfsgw:GI", CAL_CUBE, display_only=True)
    return S.merge_series(curves["5y"], curves["10y"], lambda a, b: (a + b) / 2)


def retire(cfg, blocks):
    for block, groups in cfg["t569u"]["retired"].items():
        for container, keys in groups.items():
            for key in keys:
                (blocks[block].get(container) or {}).pop(key, None)
    for block in blocks.values():
        block["history"] = {}
        block.pop("history_daily", None)
        block.pop("v04", None)


def _current(entry):
    return entry.get("status") in ("fresh", "source_current")


def _direction(changes, start, cuts):
    step = S.clean([(d, v) for d, v in changes if d >= start])
    if len(step) < 2:
        return None, None
    date_, latest = step[-1]
    bounds = [S.percentile_value([v for _, v in step[:-1]], p) for p in cuts]
    direction = "INYECTA" if latest > bounds[1] and latest > 0 else "DRENA" if latest < bounds[0] and latest < 0 else "ESTABLE"
    return direction, {"date": date_, "value": latest, "p_low": bounds[0], "p_high": bounds[1]}


def _layer(cfg, name, block, spec, changes, today):
    from .blocks import _CONF_DOWN, confirm_state, layer_mix
    from .texts_en import CHF_REFERENCE_EN

    def get(key):
        return block["series"].get(key) or block["derived"].get(key) or {}

    t = cfg["t569u"]
    signs = {"INYECTA": 1, "DRENA": -1, "ESTABLE": 0}
    start = t["funding"]["era_start"]["value"]
    a, calc = _direction(changes, start, t["decided"][name + "_direction"]["value"])
    if not all(_current(get(key)) for key in spec["vote_inputs"]):
        a = None
    scored, present = [], []
    confirmations = {}
    latest_b = None
    for key, sign in spec["reference"].items():
        e = get(key)
        if not e:
            continue
        e["layer_block"] = "B"
        if key not in MONTHLY_OPERATIONS:
            e["role"] = "reference_quarterly" if e["frequency"] == "quarterly" else "reference_monthly"
        change = e.get("change_abs")
        d = e.get("date")
        current = _current(e) and d is not None and change is not None
        b = ("INYECTA" if change * sign > 0 else "DRENA" if change * sign < 0 else "ESTABLE") if current else None
        state = confirm_state(a or "NO SIGNAL", b, not current)
        e.update(b_confirmation=state, b_confirmation_en=CHF_REFERENCE_EN[state])
        # The value is carried for comparison, with one eligible A observation per release.
        if current:
            present.append(signs[b])
            latest_b = max(latest_b or d, d)
            published = e.get("published")
            a_date = (calc or {}).get("date")
            last_a = changes[-2][0] if len(changes) >= 2 else None
            if name != "rates" and sign and published and a_date and last_a and last_a < published <= today.isoformat():
                if a_date >= published or Q._next_bd(date.fromisoformat(a_date), Q._holidays(cfg, "ch_holidays")).isoformat() >= published:
                    scored.append(signs[b])
        confirmations[key] = {"state": state, "state_en": CHF_REFERENCE_EN[state], "date": d, "direction": b, "published": e.get("published")}
        if current and key not in MONTHLY_OPERATIONS:
            e["status"] = "reference"
    total = sum(scored)
    b = "INYECTA" if total > 0 else "DRENA" if total < 0 else "ESTABLE" if scored else None
    divergent = any(x["state"] == "CONTRADICE" for x in confirmations.values())
    present_direction = "INYECTA" if sum(present) > 0 else "DRENA" if sum(present) < 0 else "ESTABLE" if present else None
    state = "CONTRADICE" if divergent else confirm_state(a or "NO SIGNAL", present_direction, not present)
    weights = layer_mix(t)
    b_weight = weights["B"] if b is not None and a is not None else 0
    score = (1 - b_weight) * signs[a] + b_weight * signs.get(b, 0) if a is not None else 0
    flag = spec["flag"]
    confidence = "alta" if a is not None else "baja"
    if divergent:
        confidence = _CONF_DOWN[confidence]
    block["signals"] = {"score": round(score, 4), "label": a or "NO SIGNAL",
        "traffic_light": {"INYECTA": "GREEN", "DRENA": "RED", "ESTABLE": "YELLOW"}.get(a, "NONE"),
        "confidence": confidence, "flags": [flag] if divergent else [], "b_confirmation": state, "b_confirmation_en": CHF_REFERENCE_EN[state],
        "b_references": confirmations, "mix": {"A": 1 - b_weight, "B": b_weight, "a_direction": a, "b_direction": b},
        "components": {"direction": calc}}
    if a and calc:
        block["as_of"] = calc["date"]
        block["derived"]["direction_a"] = {
            "label": "Layer direction", "label_en": "Layer direction", "label_es": "Dirección de la capa",
            "date": calc["date"], "value": signs[a], "level": "SAFE" if a == "ESTABLE" else "WATCH",
            "status": "fresh", "display_only": True,
        }
    block["derived"]["b_confirmation"] = {
        "label": "Reference confirmation", "label_en": "Reference confirmation", "label_es": "Confirmación de referencia",
        "value": None, "status": "reference", "state": state, "date": latest_b, "regime_vote": bool(b_weight)}


MONTHLY_OPERATIONS = ("mm_operations_absorbed_month", "mm_operations_supplied_month")


def _monthly_operations_freshness(cb, today, holidays):
    for key in (*MONTHLY_OPERATIONS, "snb_bills_auction_month"):
        e = cb[key]
        e["frequency"] = "monthly"
        if e.get("date") and e.get("value") is not None:
            month = date.fromisoformat(e["date"]).replace(day=1)
            published = _last_business_day(Q._shift_month(month, 1), holidays)
            next_pub = _last_business_day(Q._shift_month(month, 2), holidays)
            state = "fresh" if today <= next_pub else "stale"
            e.update(published=published.isoformat(), next_publication=next_pub.isoformat(), status=state, calendar_status=state)
            if key in MONTHLY_OPERATIONS and e["value"] == 0 and state == "fresh":
                if key == "mm_operations_supplied_month":
                    note, note_es = "no liquidity-providing operations in the month", "sin operaciones de aportación de liquidez en el mes"
                else:
                    note, note_es = "no liquidity-absorbing operations in the month", "sin operaciones de absorción de liquidez en el mes"
                e.update(note=note, note_en=note, note_es=note_es)


def apply_calendars(cfg, blocks, today, releases):
    from . import event_freshness as EF

    t = cfg["t569u"]
    schedules = (blocks["fiscal"].get("_operation_schedules") or {})
    EF.apply(cfg, blocks, schedules, today)
    for name, block in blocks.items():
        references = t["layers"][name]["reference"]
        for container in ("series", "derived"):
            for key, e in block[container].items():
                sid = e.get("source_id") or ""
                d = e.get("date")
                if not d:
                    continue
                if d > today.isoformat():
                    e.update(status="unavailable", age_days=None, date=None, value=None,
                             scheduled=e.get("scheduled") or [{"date": d, "value": e.get("value")}])
                    continue
                day = date.fromisoformat(d)
                e["age_days"] = (today - day).days
                cal = (CAL_CUBE if sid.startswith(("snbgwdchfsgw:", "snbgwdmigirow:")) else
                       CAL_ZIREPO if sid.startswith("zirepo:") else CAL_DAILY if sid.startswith("nss:") else None)
                if cal:
                    _apply(e, cal, cfg)
                if key in references and not sid.startswith("zirepo:"):
                    if e.get("frequency") == "quarterly":
                        lag, release_day = 4, 1
                    elif sid.startswith("snbbipo:"):
                        lag, release_day = 1, 13
                    else:
                        lag, release_day = 2, 23
                    observed_month = day.replace(day=release_day)
                    published = Q._shift_month(observed_month, lag)
                    next_pub = Q._shift_month(published, 3 if e.get("frequency") == "quarterly" else 1)
                    expected = t["release_timing"].get(sid.split(":")[0], {}).get("value")
                    if expected:
                        published = _edition_date(day, **expected)
                        next_pub = _edition_date(Q._shift_month(day.replace(day=1), 1), **expected)
                        e["expected_publication"] = published
                        e["next_publication"] = next_pub
                    else:
                        e["expected_publication"] = published.isoformat()
                        next_pub = next_pub.isoformat()
                        e["next_publication"] = next_pub
                    observed = releases.get(sid.replace(",", "|")) or {}
                    if observed.get("observation") == d:
                        e["published"] = observed["published"]
                    if next_pub and today.isoformat() <= next_pub and e.get("value") is not None:
                        e.update(status="fresh", calendar_status="fresh")
                    elif e.get("value") is not None:
                        e.update(status="stale", calendar_status="stale")
                if e.get("calendar_unknown") and e.get("value") is not None:
                    e.update(status="fresh", calendar_status="fresh")
    for name, spec in cfg["event_freshness"]["series"].items():
        b, container, key = name.split(".")
        e = blocks[b][container].get(key)
        schedule = schedules.get(spec["schedule"]) or {}
        if e and schedule.get("verified") and not e.get("scheduled_event_overdue"):
            future = [d for d in schedule["dates"] if d > today.isoformat()]
            if future:
                e["next_event"] = min(future)
                e["calendar_url"] = spec["origin"]
    cb = blocks["central_bank"]["series"]
    holidays = Q._holidays(cfg, "ch_holidays")
    _monthly_operations_freshness(cb, today, holidays)
    ladder = blocks["central_bank"]["series"]["bills_maturity_ladder"]
    if ladder.get("scheduled"):
        ladder.update(status="reference", calendar_status="reference")


def _last_business_day(month, holidays):
    day = Q._month_end(month)
    while day.weekday() >= 5 or day.isoformat() in holidays:
        day -= timedelta(days=1)
    return day


def bond_auction_schedule(cfg, calendar, announced, today, now_zurich=None):
    """t578u · EFV bond auction dates. Firm dates stay; an optional date (PDF footnote 1) is shown as optional until the EFV
    announcement of the eve (bonds and settlement date, 08:00 Zurich) arrives: then it is confirmed with the bonds and the settlement
    date. With no announcement once the eve's announcement time has passed, it is retired. Same rule for every optional EFV date."""
    from zoneinfo import ZoneInfo
    from .providers_chf import _serial_to_iso

    spec = cfg["t569u"]["efv_optional_dates"]
    hh, mm = (int(x) for x in spec["announcement_time_zurich"]["value"].split(":"))
    now_zurich = now_zurich or datetime.now(ZoneInfo("Europe/Zurich"))
    holidays = Q._holidays(cfg, "ch_holidays")
    out = {}
    for r in calendar:
        d = r.get("_date")
        if not d or d < today.isoformat():
            continue
        row = out.setdefault(d, {"date": d, "optional": False})
        row["optional"] = row["optional"] or bool(r.get("optional"))
    for d, row in out.items():
        day = date.fromisoformat(d)
        eve = day - timedelta(days=1)
        while eve.weekday() > 4 or eve.isoformat() in holidays:
            eve -= timedelta(days=1)
        row["eve"] = eve.isoformat()
        ann = [a for a in announced if a.get("_date") == d]
        if ann:
            settle = sorted({_serial_to_iso(a["settlement"]) for a in ann if isinstance(a.get("settlement"), (int, float))})
            row.update(status="confirmed", isins=sorted({a.get("isin") for a in ann if a.get("isin")}),
                       settlement_date=settle[0] if settle else None)
        elif row["optional"]:
            passed = now_zurich.date() > eve or (now_zurich.date() == eve and (now_zurich.hour, now_zurich.minute) >= (hh, mm))
            row["status"] = "retired" if passed else "optional"
        else:
            row["status"] = "firm"
        row["title_en"] = spec["titles_en"]["value"][row["status"]]
        row["time_local"] = cfg["t569u"]["calendar_times"]["bond_auction"]["value"]
    return [out[d] for d in sorted(out)]


def _calendars_and_phases(cfg, blocks, efv, market, today):
    from . import event_freshness as EF
    from .providers_chf import _serial_to_iso

    cb, fiscal = blocks["central_bank"], blocks["fiscal"]
    t = cfg["t569u"]
    schedules = fiscal.setdefault("_operation_schedules", {})
    bill_calendar = market.get("bills_calendar", [])
    bills = market.get("bills", [])
    for key, rows in (("snb_bills_28", [r for r in bill_calendar + bills if r["term_days"] == 28]),
                      ("snb_bills_long", [r for r in bill_calendar + bills if r["term_days"] != 28])):
        schedules[key] = EF.schedule(rows, "date", verified=bool(bill_calendar))
    schedules["snb_bills_maturity"] = EF.schedule(bill_calendar + bills, "maturity_date", verified=bool(bill_calendar))
    for kind in ("mmdrc", "bonds"):
        calendar = [r for key, rows in market.items() if key.startswith(kind + "_") for r in rows]
        announced = [r for r in efv.get(kind, []) if r.get("_date")]
        if kind == "mmdrc":
            low, high = t["mmdrc_tenor_days"]["value"]
            auction = [r for r in calendar if low <= r["term_days"] <= high]
            # t578u: the calendar lists every GMBF auction whatever its tenor; the 80–100-day filter stays only in mmdrc_3m_auction_yield
            fiscal["scheduled_mmdrc_auctions"] = sorted(({"date": r["_date"], "settlement_date": r["settlement_date"], "term_days": r["term_days"],
                                                           "isin": r.get("isin")} for r in calendar if r["_date"] >= today.isoformat()),
                                                         key=lambda r: r["date"])
            if auction:
                schedules["mmdrc_3m"] = EF.schedule(auction, "_date")
            for key, field in (("mmdrc_settlement", "settlement_date"), ("mmdrc_maturity", "maturity_date")):
                planned = EF.schedule(calendar, field)
                prev = schedules.get(key, {}).get("dates", [])
                schedules[key] = {"verified": bool(planned["dates"] or prev), "dates": sorted(set(planned["dates"] + prev))}
        else:
            # t578u: an optional EFV date only enters the result schedule once the EFV confirms it (announcement of the eve)
            firm = [r for r in calendar if not r.get("optional")]
            schedules["bond_auction"] = EF.schedule(firm + announced, "_date", verified=bool(calendar or announced))
        if kind == "bonds":
            pending = [{"date": _serial_to_iso(r["settlement"]), "auction_date": r["_date"], "isin": r.get("isin")}
                       for r in announced if isinstance(r.get("settlement"), (int, float))
                       and _serial_to_iso(r["settlement"]) and _serial_to_iso(r["settlement"]) > today.isoformat()]
            fiscal["scheduled_bond_settlements"] = sorted(pending, key=lambda r: r["date"])
            fiscal["scheduled_bond_auctions"] = bond_auction_schedule(cfg, calendar, announced, today)
    dates = [r for r in bill_calendar if r["date"] >= today.isoformat()]
    cb["scheduled_bills_auctions"] = dates
    available = {r["_date"]: _serial_to_iso(r["settlement"]) for r in efv.get("bonds", [])
                 if isinstance(r.get("settlement"), (int, float))}
    for key in ("bond_auction_results", "bond_bid_to_cover", "bond_own_holdings_share"):
        entry = fiscal["series"].get(key) or fiscal["derived"].get(key)
        if entry and entry.get("date"):
            entry.update(published=entry["date"], settlement_date=available.get(entry["date"]))
    status = cb["series"]["fx_transactions_quarterly"]
    status.update(label_en="Official quarterly FX transactions", label_es="Operaciones oficiales en divisas · referencia trimestral")
    for b, entries in blocks.items():
        for key, e in {**entries["series"], **entries["derived"]}.items():
            if "label" in e:
                e.setdefault("label_en", e["label"])
                spec = cfg["blocks"][b]["series"].get(key, {})
                e.setdefault("label_es", t["labels_es"].get(key) or spec.get("label_es") or e["label"])


def balance_phase(spec, data, releases, supply, daily, notices, today):
    from .narrative import translate_phase

    drivers = spec["driver_series"]
    fx = S.clean(data.get(drivers["fx"], []))
    month_stock = S.merge_series(S.clean(data.get(drivers["bills"], [])), S.clean(data.get(drivers["ct"], [])), lambda a, b: a + b)
    drain_start = spec["absorption_start"]["value"]
    absorption = [(d, round(stock - previous, 4)) for (prior_day, previous), (d, stock) in zip(month_stock, month_stock[1:])
                  if prior_day >= drain_start and Q._shift_month(date.fromisoformat(prior_day).replace(day=1), 1).isoformat()[:7] == d[:7]]
    if not month_stock or not absorption or absorption[-1][0] != month_stock[-1][0]:
        absorption = []

    def component(points, key, release_key):
        latest = S.last(points)
        release = releases.get(release_key, {})
        cutoff = spec["percentiles"][key]
        limit = S.percentile_value([abs(v) for _, v in points[:-1]], cutoff["value"]) if len(points) > 1 else None
        day, value = latest or (None, None)
        sample = points[:-1]  # t574u: periodo y n de la mediana, de los datos fuente reales
        return {"date": day, "published": release.get("published") if day == release.get("observation") else None,
                "value_chf_mn": value, "threshold_chf_mn": limit, "origin": cutoff["origin"],
                "sample_from": sample[0][0] if sample else None, "sample_to": sample[-1][0] if sample else None, "sample_n": len(sample)}

    fx_latest = component(fx, "fx", drivers["fx"])
    drain = component(absorption, "absorption", drivers["bills"])
    cp_observed = supply.get("date")
    cp_expired = supply.get("status") != "fresh"
    cp_day = max((r["date"] for r in daily.get("observations", [])
                  if _current(daily) and r["cp"] and (not cp_observed or r["date"] > cp_observed)), default=None)
    notice = max((d for d in notices if d <= today.isoformat()), default=None)
    phase, observed = None, None
    fx_value, fx_limit = fx_latest["value_chf_mn"], fx_latest["threshold_chf_mn"]
    drain_value, drain_limit = drain["value_chf_mn"], drain["threshold_chf_mn"]
    if fx_limit is not None and abs(fx_value) > fx_limit:
        phase, observed = ("FX_EXPANSION" if fx_value > 0 else "FX_CONTRACTION"), fx_latest
    elif drain_limit is not None and drain_value > drain_limit:
        phase, observed = "ABSORBING", drain
    elif cp_day or (not cp_expired and (supply.get("value") or 0) > 0):
        phase, observed = "SUPPLYING", {"date": cp_day or cp_observed}
    elif fx_limit is not None and drain_limit is not None and abs(drain_value) <= drain_limit and not cp_expired:
        phase, observed = "STEADY", drain
    source = spec["sources"]
    components = {"fx": fx_latest, "absorption": drain, "supply": {"date": cp_observed, "value_chf_mn": supply.get("value"),
                  "published": supply.get("published"), "daily_cp_date": cp_day, "daily_published": daily.get("published"), "notice_date": notice}}
    origin = (f'SNB snbfxtr {fx_latest["date"] or "—"}, publicación {fx_latest["published"] or "—"} {source["fx"]} · '
              f'SNB snbbipo ES + VRGSF {drain["date"] or "—"}, publicación {drain["published"] or "—"} {source["absorption"]} · '
              f'gmges CP {cp_observed or "—"}, publicación {supply.get("published") or "—"} {source["supply"]} · '
              f'repos diarios, edición {daily.get("published") or "—"} {source["daily_repos"]} · '
              f'avisos del SNB, último aviso de aportación {notice or "—"} {source["notices"]}')
    return {"label": "Balance-sheet phase", "label_en": "Balance-sheet phase", "label_es": "Fase del balance",
            "status": "reference" if phase else "unavailable", "date": (observed or {}).get("date"), "value": None,
            "phase": phase, "phase_en": translate_phase(phase, "en")[0], "phase_es": translate_phase(phase)[0],
            "origin": origin, "components": components, "periods": spec["periods"], "display_only": True}


def quality_checks(cfg, blocks, today):
    cb = blocks["central_bank"]["series"]
    out = []
    holidays = Q._holidays(cfg, "ch_holidays")
    days = cfg["t569u"]["holiday_review_days"]["value"]
    def expiring(end):
        return (date.fromisoformat(end) - today).days < days

    if holidays and expiring(max(holidays)):
        out.append({"code": "CHF_HOLIDAYS_EXPIRING", "date": max(holidays),
                    "cause_en": "The verified Swiss holiday list ends within 60 days.",
                    "cause_es": "La lista verificada de festivos suizos termina en menos de 60 días."})
    elif not holidays:
        out.append({"code": "CHF_HOLIDAYS_MISSING", "date": today.isoformat(),
                    "cause_en": "Swiss holiday list pending. Business-day calculations use weekends.",
                    "cause_es": "Lista de festivos suizos pendiente. El cálculo hábil usa fines de semana."})
    for cube, spec in cfg["t569u"]["release_timing"].items():
        last_date = max(spec["value"]["dates"])
        if expiring(last_date):
            out.append({"code": "CHF_PUBLICATION_CALENDAR_EXPIRING", "date": last_date, "series": cube,
                        "cause_en": "The verified SNB publication calendar ends within 60 days.",
                        "cause_es": "El calendario verificado de publicaciones del SNB termina en menos de 60 días."})
    lookup = {k: dict(zip(cb[k].get("history", {}).get("dates", []), cb[k].get("history", {}).get("values", [])))
              for k in ("sight_deposits_total_weekly", "sight_deposits_domestic_weekly", "other_sight_deposits_weekly")}
    total, domestic, other = lookup.values()
    if total and domestic and other:
        latest = max(total.keys() & domestic.keys() & other.keys(), default=None)
        if latest:
            difference = round(total[latest] - domestic[latest] - other[latest], 6)
            if abs(difference) > cfg["t569u"]["sight_deposits_tolerance"]["value"]:
                out.append({"code": "CHF_SIGHT_DEPOSITS_IDENTITY", "date": latest, "difference_chf_mn": difference,
                            "cause_en": "Total sight deposits differ from domestic plus other sight deposits.",
                            "cause_es": "Los depósitos totales no cuadran con la suma de nacionales y otros."})
    since = cfg["t569u"]["review_due"]["from"]
    funding = blocks["rates"]["derived"].get("funding_stress", {})
    dates = funding.get("history", {}).get("dates", [])
    n = sum(d >= since for d in dates)
    if n >= cfg["t569u"]["review_due"]["min_sessions"]:
        out.append({"code": "CHF_FUNDING_ERA_REVIEW_DUE", "date": dates[-1], "sessions": n,
                    "cause_en": "The August funding sub-era has reached 120 sessions.",
                    "cause_es": "La sub-era de financiación de agosto ha alcanzado 120 sesiones."})
    return out


def refresh_business_days(generated_at, now, cfg, prefix):
    """Count scheduled weekday refreshes since generation, using the currency's holidays."""
    from datetime import time

    hhmm = cfg["calendar"]["daily_refresh_utc"]
    cutoff = time.fromisoformat(hhmm)
    holidays = Q._holidays(cfg, prefix)
    now = now.astimezone(timezone.utc)
    generated = datetime.fromisoformat(generated_at).astimezone(timezone.utc)
    day, count = Q._next_bd(generated.date(), holidays), 0
    while datetime.combine(day, cutoff, tzinfo=timezone.utc) <= now:
        count += 1
        day = Q._next_bd(day, holidays)
    return count


def annotate_agent(out, blocks, regime, calendar):
    from .narrative import GEN_EN, GEN_ES

    direction = regime.get("regimes", {}).get("general", {}).get("confirmed") or regime.get("regime")
    latest, references = {}, {}
    for name, block in blocks.items():
        entries = {**block.get("series", {}), **block.get("derived", {})}
        candidates = [(key, e) for key, e in entries.items() if e.get("status") == "fresh"
                      and e.get("frequency") in ("daily", "weekly", "event") and e.get("value") is not None and e.get("date")]
        if candidates:
            preferred = {"central_bank": ("snb_operations", "sight_deposits_domestic_weekly"),
                         "fiscal": ("net_issuance_private_weekly", "mmdrc_bid_to_cover"),
                         "rates": ("saron_minus_policy_bps", "funding_stress"),
                         "banking": ("mortgage_fixed_5y", "mortgage_fixed_10y")}[name]
            selection = [(k, e) for k, e in candidates if k in preferred] or candidates
            key, e = max(selection, key=lambda item: (item[1]["frequency"] == "daily", item[1]["date"], -preferred.index(item[0]) if item[0] in preferred else -len(preferred)))
            history = e.get("history") or {}
            values = history.get("values", [])
            latest[name] = {k: e.get(k) for k in ("date", "value", "unit", "label_en", "label_es", "frequency")}
            latest[name]["series"] = key
            if e["frequency"] == "daily":
                for sessions in (5, 20):
                    if len(values) > sessions and values[-sessions - 1] is not None:
                        latest[name][f"change_{sessions}_sessions"] = round(e["value"] - values[-sessions - 1], 6)
        references[name] = (block.get("signals") or {}).get("b_references", {})
    missing = list(dict.fromkeys(name for name in blocks if name not in latest))
    out["liquidity_bulletin"] = {"direction": direction, "direction_es": GEN_ES.get(direction), "latest": latest,
                                "missing_layers": missing, "missing_es": "sin dato" if missing else None}
    out["liquidity_bulletin_en"] = {"direction": direction, "direction_en": GEN_EN.get(direction), "latest": latest,
                                   "missing_layers": missing, "missing_en": "no data" if missing else None}
    out["reference_confirmations"] = references
    out["calendar_next"] = [{**event, "title_en": event.get("title_en") or event["title"]}
                            for event in (calendar or {}).get("upcoming", [])[:12] if event.get("date")]


def weekly_reconciliation(fiscal, friday, net, holidays):
    """t578u · item-by-item reconciliation of the voting week: − gross issuance settled + maturities and market coupons
    = net issuance to the private sector (− = drain); the unexplained residual must be 0."""
    end = date.fromisoformat(friday)
    days = [d for d in ((end - timedelta(days=k)).isoformat() for k in range(4, -1, -1)) if d not in holidays]

    def total(key):
        h = (fiscal["derived"].get(key) or {}).get("history") or {}
        values = dict(zip(h.get("dates", []), h.get("values", [])))
        return round(sum(values.get(d) or 0.0 for d in days), 4)

    gross, red = total("confed_issued_gross"), total("confed_redeemed_gross")
    explained = round(red - gross, 4)
    residual = round(net - explained, 4)
    rows = [{"item_en": "Gross issuance settled (MMDRC + bonds, market amounts)", "item_es": "Emisión bruta liquidada (GMBF + bonos, importes de mercado)", "chf_mn": round(-gross, 4)},
            {"item_en": "Maturities + market coupons", "item_es": "Vencimientos + cupones de mercado", "chf_mn": red},
            {"item_en": "Total explained", "item_es": "Total explicado", "chf_mn": explained},
            {"item_en": "Net issuance to the private sector (− = drain)", "item_es": "Emisión neta al sector privado (− = drena)", "chf_mn": net},
            {"item_en": "Unexplained residual", "item_es": "Residuo no explicado", "chf_mn": residual}]
    return {"week_ending": friday, "sessions": days, "rows": rows, "unexplained_chf_mn": residual}


def _weekly_issuance(cfg, fiscal, today):
    from collections import defaultdict

    daily = fiscal.pop("_issuance_daily", [])
    if not daily:
        return
    holidays = Q._holidays(cfg, "ch_holidays")
    groups = defaultdict(dict)
    for d, value in daily:
        day = date.fromisoformat(d)
        if day.weekday() > 4 or d in holidays:
            continue
        friday = day + timedelta(days=4 - day.weekday())
        groups[friday][d] = value
    history, complete = [], []
    for friday, observations in sorted(groups.items()):
        expected = [(friday - timedelta(days=offset)).isoformat() for offset in range(4, -1, -1)]
        days = [d for d in expected if d not in holidays]
        closed = set(days) == set(observations) and today >= friday
        value = round(sum(observations.values()), 4)
        history.append({"date": max(observations), "week_ending": friday.isoformat(),
                        "value": value, "partial_week": not closed, "sessions": len(observations)})
        if closed:
            complete.append((friday.isoformat(), value))
    fiscal["derived"]["net_issuance_private_weekly"] = _entry(
        cfg, "net_issuance_private_weekly", complete, "Net issuance to the private sector (completed weeks; − = drain)",
        "Emisión neta al sector privado (semanas completas; − = drena)", "weekly", "CHF mn", "EFV auction and outstanding workbooks",
        CAL_CUBE, weekly_observations=history[-14:], **({k: history[-1][k] for k in ("partial_week", "sessions")} if history else {}))
    if complete:
        fiscal["derived"]["net_issuance_private_weekly"]["reconciliation"] = weekly_reconciliation(fiscal, complete[-1][0], complete[-1][1], holidays)
    for n, label in ((4, "four"), (13, "thirteen")):
        if len(complete) >= n:
            key = f"net_issuance_private_{n}w"
            roll = S.rolling_sum(complete, n)
            fiscal["derived"][key] = _entry(cfg, key, roll, f"Net issuance to the private sector ({label} weeks)",
              f"Emisión neta al sector privado ({n} semanas)", "weekly", "CHF mn", "EFV auction and outstanding workbooks", CAL_CUBE)
    return complete


def _check_band(cfg, blocks, data):
    t = cfg["t569u"]
    source = t["funding"]["current_band"]["value"]
    policy = dict(S.clean(data.get("snbgwdzid:LZ", [])))
    for block in ("central_bank", "rates"):
        for key, offset in (("rate_above_threshold", source["floor_offset_bps"]),
                            ("rate_up_to_threshold", 0), ("special_rate", source["ceiling_offset_bps"])):
            e = blocks[block]["series"].get(key)
            if not e or e.get("date") not in policy or e.get("value") is None:
                continue
            if e["date"] < (t["sub_eras"][1]["date"] if key == "special_rate" else t["funding"]["era_start"]["value"]):
                continue
            difference = round(100 * (e["value"] - policy[e["date"]]), 4)
            if difference != offset:
                e.update(status="incoherent", calendar_status="incoherent",
                         withheld_cause="El diferencial del tipo publicado no cuadra con la banda del SNB.")
