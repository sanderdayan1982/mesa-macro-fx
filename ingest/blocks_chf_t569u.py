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
    e["status"] = r["status"] if e.get("status") != "degraded" else "degraded"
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
    }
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


def _published_monthly(rows, lag, release_day):
    return [(Q._shift_month(date.fromisoformat(d).replace(day=release_day), lag).isoformat(), v) for d, v in rows]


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


def _central_bank_approximations(cfg, cb, data, today):
    series, derived = cb["series"], cb["derived"]
    gu = S.clean(data.get("snbgwdmigirow:GU", []))
    ga = S.clean(data.get("bamire:TB|GA", []))
    gi = S.clean(data.get("snbgwdchfsgw:GI", []))
    timing = cfg["t569u"]["release_timing"]
    series["reserve_compliance_monthly"] = series.pop("min_reserve_compliance_pct")
    series["reserve_compliance_monthly"].update(
        label_en="Minimum reserve compliance · monthly reference", label_es="Cumplimiento de reservas mínimas · referencia mensual")
    compliance = reserve_compliance(gu, ga, timing["bamire"]["value"])
    series["min_reserve_compliance_pct"] = _approx(
        cfg, "min_reserve_compliance_pct", compliance, "Minimum reserve compliance", "Cumplimiento de reservas mínimas",
        "weekly", "%", "snbgwdmigirow:GU + bamire:TB|GA", CAL_CUBE)
    derived["excess_to_required_ratio"] = _approx(
        cfg, "excess_to_required_ratio", [(d, v / 100) for d, v in compliance],
        "Eligible sight deposits / minimum reserves", "Depósitos a la vista computables / reservas mínimas",
        "weekly", "x", "snbgwdmigirow:GU + bamire:TB|GA", CAL_CUBE)
    derived["excess_to_required_ratio"]["display_only"] = True
    base = [(d, v) for d, v in monetary_base(gi, S.clean(data.get("snbbipo:N", [])), timing["snbbipo"]["value"])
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


def finalize(cfg, blocks, data, merged, efv, markets, today):
    result = point0(cfg, blocks, merged)
    _central_bank_approximations(cfg, blocks["central_bank"], data, today)
    _market_entries(cfg, blocks["central_bank"], data, markets, today)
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
    mmdrc["scheduled"] = [{"date": d, "settlement_date": settle} for d, settle in sorted(auctions.items())
                           if settle and settle > today.isoformat()]
    blocks["rates"]["series"][key] = mmdrc
    fiscal["series"]["mmdrc_3m_auction_yield"] = mmdrc
    fiscal["derived"]["mmdrc_bid_to_cover"] = _entry(
        cfg, "mmdrc_bid_to_cover", values["mmdrc_btc"], "Treasury bill demand", "Demanda de letras del Tesoro",
        "weekly", "x", cfg["sources"]["efv_mmdrc_auctions"]["url"])
    return result
