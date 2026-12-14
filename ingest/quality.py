"""Data quality pipeline — port of Canada Command Center v2.0 quality.mjs + holidays.mjs.
Dedup, MAD modified z-score outliers (rolling 20), holiday-aware null streaks, confidence 0-100.
Desk Standard correction: a null is never 'amber' — a series without data is `unavailable`."""
from __future__ import annotations
import math
from datetime import datetime, timedelta, timezone, date
from typing import Dict, List, Optional
from .series import Series

STATUS_ORDER = ["fresh", "stale", "proxy", "degraded", "unavailable"]


def _is_weekend(d: str) -> bool:
    return datetime.strptime(d, "%Y-%m-%d").weekday() >= 5


def expected_missing(d: str, holidays: List[str]) -> bool:
    return _is_weekend(d) or d in holidays


def modified_z(series: Series, z_thresh: float = 3.5, window: int = 20, min_points: int = 5) -> List[dict]:
    vals = [v for _, v in series]
    out = []
    for i, (d, v) in enumerate(series):
        if v is None:
            out.append({"date": d, "value": None, "outlier": False, "mz": 0.0})
            continue
        win = [x for x in vals[max(0, i - window):i + 1] if x is not None]
        if len(win) < min_points:
            out.append({"date": d, "value": v, "outlier": False, "mz": 0.0})
            continue
        s = sorted(win)
        med = s[len(s) // 2]
        mads = sorted(abs(x - med) for x in s)
        mad = mads[len(mads) // 2]
        mz = 0.0 if mad == 0 else 0.6745 * (v - med) / mad
        out.append({"date": d, "value": v, "outlier": abs(mz) > z_thresh, "mz": round(mz, 2)})
    return out


def weekly_friday_freshness(last: date, today: date) -> str:
    """Presentation calendar for a Friday weekly print (t330u).

    Fresh during the ISO week of the last print and the following ISO week.
    Stale once that following week has ended without a new print.
    """
    week_start = last - timedelta(days=last.weekday())  # Monday
    following_week_end = week_start + timedelta(days=13)  # Sunday of the next week
    return "fresh" if today <= following_week_end else "stale"


# Official publication calendars (t331u). A print is "source_current"
# ("AL DÍA CON LA FUENTE") until the next expected official release is overdue.
OFFICIAL_CALENDARS = {
    "pspc_sqt_dcb": {
        "url": "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/sqt-dcb/sqt-dcb.csv",
        "portal": "https://open.canada.ca/data/en/dataset/477bf61b-e764-4f24-8a8a-687a5755002e",
        "kind": "monthly_day",
        "day": 4,
        "label": "PSPC Receiver General Daily Cash Balance (sqt-dcb), monthly ~day 4",
    },
    "statcan_10100116": {
        "url": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1010011601",
        "portal": "https://www150.statcan.gc.ca/n1/dai-quo/cal2-eng.htm",
        "kind": "weeks_after_month_end",
        "weeks": 8,
        "label": "StatCan 10-10-0116-01 / BoC C2, ~7–8 weeks after month-end",
    },
    # t510u: monthly reference block (banking B) — C1 assets/personal loans (10-10-0109) and the StatCan credit tables
    "statcan_10100109": {
        "url": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1010010901",
        "portal": "https://www150.statcan.gc.ca/n1/dai-quo/cal2-eng.htm",
        "kind": "weeks_after_month_end",
        "weeks": 8,
        "label": "StatCan 10-10-0109-01 / BoC C1, ~7–8 weeks after month-end",
    },
    "statcan_credit": {
        "url": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610063901",
        "portal": "https://www150.statcan.gc.ca/n1/dai-quo/cal2-eng.htm",
        "kind": "weeks_after_month_end",
        "weeks": 8,
        "label": "StatCan 36-10-0639-01 / 36-10-0640-01 (credit), ~7–8 weeks after month-end",
    },
}


# Real publication calendars of the CAD sources (t510u · orden de Sander 5-dic-2026). Unlike the generic 1.5×/3× rule,
# a print is FRESH while the next observation is not yet due by the source's own calendar and STALE once it is overdue.
# Each kind also returns the calendar publication date of the last observation ("published").
#   bd_after      business-daily series: observation T is published n Canadian business days after T
#   weekly_lag    Wednesday series: observation W is published `lag` calendar days after W
#   step          event series (operating band): the value is in force until the next change; never STALE by age
# Holidays: config calendar.ca_market_holidays_<year>. Verified against the Bank of Canada pages on 2026-12-05.
REAL_CALENDARS = {
    "boc_daily_t1": {"kind": "bd_after", "n": 1,
                     "url": "https://www.bankofcanada.ca/rates/interest-rates/money-market-yields/",
                     "label": "BoC Valet diario · dato T publicado el día hábil T+1 (CORRA 09:00 ET; letras y bonos al cierre)"},
    "boc_daily_t0": {"kind": "bd_after", "n": 0,
                     "url": "https://www.bankofcanada.ca/rates/interest-rates/corra/",
                     "label": "BoC Valet diario · dato T publicado el mismo día hábil T (índice compuesto CORRA, 09:00 ET)"},
    "boc_daily_t2": {"kind": "bd_after", "n": 2,
                     "url": "https://www.bankofcanada.ca/valet/observations/CL.CDN.MOST.1DL/json",
                     "label": "BoC Valet diario · dato T visible en Valet el día hábil T+2 (observado 2026-12-05: el viernes 4-dic el último era el 2-dic)"},
    "boc_settlement_t0": {"kind": "bd_after", "n": 0,
                          "url": "https://www.bankofcanada.ca/rates/indicators/market-operations-indicators/",
                          "label": "BoC saldos de liquidación · preliminar el mismo día hábil, definitivo la mañana hábil siguiente"},
    "boc_weekly_b2": {"kind": "weekly_lag", "lag": 9,
                      "url": "https://www.bankofcanada.ca/?p=194262",
                      "label": "BoC semanal (miércoles W) · publicado el viernes W+9 hacia las 14:30 ET"},
    "boc_weekly_goccaddep_ap": {"kind": "weekly_lag", "lag": 2,
                                "url": "https://www.bankofcanada.ca/?p=194262",
                                "label": "BoC GOCCADDEPAP (miércoles W) · publicado el viernes W+2"},
    "boc_weekly_posted_rates": {"kind": "weekly_lag", "lag": 1,
                                "url": "https://www.bankofcanada.ca/?p=205791",
                                "label": "BoC tipos publicados por la banca (miércoles W) · publicado el jueves W+1 hacia las 14:30 ET"},
    # t526u (AUD, orden de Sander 6-dic-2026): calendarios reales del RBA / Finance. Verificados el 2026-12-06 con la fila «Publication date»
    # de cada CSV del RBA y con el historial de commits del repo (fecha en que cada observación apareció por primera vez). Festivos: config
    # calendar.au_holidays_<año> (Sídney: RITS).
    "rba_daily_t1": {"kind": "bd_after", "n": 1, "holidays": "au_holidays",
                     "url": "https://www.rba.gov.au/statistics/tables/csv/f1-data.csv",
                     "label": "RBA diario (A3 saldos ES, F1) · dato T publicado el día hábil T+1 (visto en el repo cada día hábil hacia las 02:30 UTC)"},
    "rba_weekly_wed_bd2": {"kind": "weekly_bd", "n": 2, "holidays": "au_holidays",
                           "url": "https://www.rba.gov.au/statistics/tables/csv/a1-data.csv",
                           "label": "RBA semanal (A1 balance; fichero F2) · miércoles W publicado dos días hábiles después (viernes) a las 16:30 de Sídney"},
    "rba_omo_weekly_t0": {"kind": "weekly_bd", "n": 0, "holidays": "au_holidays",
                          "url": "https://www.rba.gov.au/statistics/tables/csv/a3-omo-repo-transaction-details.csv",
                          "label": "RBA OMO semanal · operación del miércoles W publicada el mismo día"},
    "rba_monthly_m1": {"kind": "monthly_next",
                       "url": "https://www.rba.gov.au/statistics/tables/",
                       "label": "RBA mensual (A3.1, A4, D1, D3) · el mes M se publica dentro del mes M+1 (A3.1 el 1.er día hábil, A4 hacia el 19, D1/D3 el último día hábil)"},
    "finance_mfs_monthly": {"kind": "monthly_next",
                            "url": "https://www.finance.gov.au/publications/commonwealth-monthly-financial-statements",
                            "label": "Department of Finance, Monthly Financial Statements · el mes M se publica dentro del mes M+1"},
    "rba_step": {"kind": "step",
                 "url": "https://www.rba.gov.au/statistics/tables/csv/a2-data.csv",
                 "label": "RBA A2 · tipos administrados: cambian solo en fechas de decisión; vigentes hasta el próximo cambio"},
    # t557u (NZD, orden de Sander 05-dic-2026, punto 0.4): reloj de publicación del RBNZ / NZDM / Treasury. Festivos: config
    # calendar.nz_public_holidays_<año>.
    "rbnz_daily_t1": {"kind": "bd_after", "n": 1, "holidays": "nz_public_holidays",
                      "url": "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates/wholesale-interest-rates",
                      "label": "RBNZ diario (D12, D3, B2) · dato T publicado el día hábil T+1 desde las 15:00 de NZ (≈03:00 WAT en verano de NZ)"},
    "rbnz_daily_sparse": {"kind": "bd_after", "n": 10, "holidays": "nz_public_holidays",
                          "url": "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates/wholesale-interest-rates",
                          "label": "RBNZ B2 overnight interbancario · serie dispersa (no se publica todos los días): vale dentro de la ventana de 10 días hábiles (t559u)"},
    "rbnz_omo_weekly": {"kind": "weekly_bd", "n": 0, "holidays": "nz_public_holidays",
                        "url": "https://www.rbnz.govt.nz/statistics/series/reserve-bank/open-market-operations",
                        "label": "RBNZ OMO semanal (jueves 11:30–11:45 NZ) · resultado en D3 el mismo día"},
    "nzd_fiscal_week": {"kind": "weekly_bd", "n": 1, "holidays": "nz_public_holidays",
                        "url": "https://www.rbnz.govt.nz/statistics/series/reserve-bank/standing-facilities",
                        "label": "NZD · flujo fiscal semanal completo (D12, D3, NZDM)"},
    "rbnz_weekly_d9": {"kind": "weekly_bd", "n": 1, "holidays": "nz_public_holidays",
                       "url": "https://www.rbnz.govt.nz/statistics/series/registered-banks/government-bond-turnover",
                       "label": "RBNZ D9 semanal (semana a viernes) · publicado el lunes"},
    "rbnz_monthly_m1": {"kind": "monthly_next",
                        "url": "https://www.rbnz.govt.nz/statistics",
                        "label": "RBNZ / NZDM mensual (R1 y R3 hacia el día 13–14; D10, C5, C50 el último día hábil; D30 hacia el 18; L1, L2, S40, B21, D35) · el mes M se publica dentro del mes M+1"},
    "treasury_ifs_m2": {"kind": "monthly_lag2",
                        "url": "https://www.treasury.govt.nz/publications/financial-statements-government",
                        "label": "The Treasury · estados financieros mensuales de la Corona (interim) · el mes M se publica unas 5–6 semanas después (dentro de M+2)"},
    "statsnz_omt_m1": {"kind": "monthly_next",
                       "url": "https://www.stats.govt.nz/information-releases/overseas-merchandise-trade-october-2026/",
                       "label": "Stats NZ mensual «Overseas merchandise trade» · el mes M se publica en el mes M+1 a las 10:45 de NZ; la fecha de la PRÓXIMA publicación es la del calendario oficial de Stats NZ (bloque «Next release» de la publicación, https://www.stats.govt.nz/release-calendar/), no una regla de fin de mes (t562u)"},
    "nzdm_event": {"kind": "step",
                   "url": "https://debtmanagement.treasury.govt.nz/investor-resources/data",
                   "label": "NZDM · eventos (subastas, sindicaciones, vencimientos, recompras): el último evento vale con su fecha real; no caduca por antigüedad"},
    "dmo_coupon_event": {"kind": "step",
                         "url": "https://www.dmo.gov.uk/data/gilt-market/gilts-in-issue/",
                         "label": "DMO D1A · cupones de gilts en las fechas de pago de cada línea (dividend dates); el último pago vale con su fecha real hasta el siguiente; no caduca por antigüedad (t705u)"},
    "aofm_event": {"kind": "step",
                   "url": "https://www.aofm.gov.au/data-hub",
                   "label": "AOFM · eventos (licitaciones, vencimientos, recompras): el último evento vale con su fecha real; no caduca por antigüedad"},
    # t569u / t570u (CHF, orden de Sander 05/07-dic-2026, punto 0.1–0.2): reloj real de publicación del SNB. Verificado el 2026-12-07 con la
    # fila «PublishingDate» de cada cubo (snbgwdzid 2026-11-30 10:00 → 2026-12-07 10:00 con datos al viernes 27-nov → 4-dic; zirepo
    # 2026-11-23 09:00 con datos al 13-nov) y con interestRates.xlsx (fila de cabecera del 4-dic con los tipos del 4-dic y el SARON del 3-dic).
    # Festivos: config calendar.ch_holidays_<año> = días laborables sin compensación SIC (SIX, servicio PCR_P), fuente en calendar.ch_holidays_source.
    "snb_weekly_mon": {"kind": "weekly_pkg_mon", "holidays": "ch_holidays",
                       "label_en": "SNB portal weekly edition on Monday at 10:00 CET, with observations through Friday",
                       "url": "https://data.snb.ch/api/cube/snbgwdzid/data/csv/en",
                       "label": "SNB portal · cubo con filas diarias publicado en paquete semanal el lunes a las 10:00 CET con los datos hasta el viernes anterior (snbgwdzid; PublishingDate 2026-11-30 10:00 y 2026-12-07 10:00)"},
    "snb_rates_daily_t1": {"kind": "bd_after", "n": 1, "holidays": "ch_holidays",
                           "label_en": "SNB interest-rates workbook with today’s policy settings and prior business day SARON",
                           "url": "https://www.snb.ch/public/rates/interestRates.xlsx",
                           "label": "SNB interestRates.xlsx · tipos oficiales del día T publicados el mismo día; SARON (SARH) de T publicado el día hábil T+1 (mismo umbral para todo el fichero)"},
    "snb_zirepo_edition": {"kind": "monthly_edition", "lag": 10,
                           "label_en": "SNB zirepo monthly edition with daily observations through mid-month",
                           "url": "https://data.snb.ch/api/cube/zirepo/data/csv/en",
                           "label": "SNB zirepo · edición mensual con filas diarias: datos hasta mediados del mes publicados unos 10 días después (PublishingDate 2026-11-23 09:00 con datos al 13-nov; ediciones vistas en el repo con datos al 14-ago, 15-sep, 15-oct y 13-nov). Lote mensual con filas diarias"},
    "boc_step_band": {"kind": "step",
                      "url": "https://www.bankofcanada.ca/valet/series/OPERATING.BAND.LO/json",
                      "label": "BoC banda operativa · cambia solo en fechas de decisión; vigente hasta el próximo cambio"},
    # t689u (EUR): tipos oficiales del BCE (FM DFR / MRR_FR / MLFR). La serie solo tiene fila en las fechas de cambio; el nivel rige
    # hasta la siguiente decisión del Consejo de Gobierno (config calendar.ecb_gc_monetary_policy_<año>). Igual que rba_step / boc_step_band.
    "ecb_step": {"kind": "step", "holidays": "target_holidays",
                 "url": "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html",
                 "label": "BCE tipos oficiales (DFR, MRO, MLF) · cambian solo en fechas de decisión del Consejo de Gobierno; vigentes hasta el próximo cambio"},
}


def _holidays(cfg: dict, prefix: str = "ca_market_holidays") -> List[str]:
    cal = (cfg or {}).get("calendar") or {}
    out: List[str] = []
    for k, v in cal.items():
        if k.startswith(prefix) and isinstance(v, list):
            out += v
    return out


def _next_bd(d: date, hol: List[str]) -> date:
    d = d + timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in hol:
        d = d + timedelta(days=1)
    return d


def _add_bd(d: date, n: int, hol: List[str]) -> date:
    for _ in range(n):
        d = _next_bd(d, hol)
    return d


def real_calendar_freshness(last: date, today: date, calendar: str, cfg: Optional[dict] = None,
                            next_publication: Optional[date] = None, published_real: Optional[date] = None) -> dict:
    """t562u: `next_publication` / `published` (opcionales) son las fechas REALES del calendario oficial de la fuente (p. ej. Stats NZ);
    si se pasan, sustituyen a la regla de fin de mes del tipo monthly_next. Sin ellas se mantiene la regla (y se anota)."""
    spec = REAL_CALENDARS[calendar]
    hol = _holidays(cfg or {}, spec.get("holidays", "ca_market_holidays"))
    if spec["kind"] == "weekly_bd":
        # t526u: observation W (Wednesday) published n business days after W; the next one (W + 7) n business days after W + 7
        published = _add_bd(last, int(spec["n"]), hol)
        nxt = _add_bd(last + timedelta(days=7), int(spec["n"]), hol)
    elif spec["kind"] == "monthly_next":
        # t526u: month M is published within month M+1 → the next observation (M+1) is due by the end of month M+2
        published = _month_end(_shift_month(date(last.year, last.month, 1), 1))
        nxt = _month_end(_shift_month(date(last.year, last.month, 1), 2))
    elif spec["kind"] == "monthly_lag2":
        # t557u: month M is published within month M+2 → the next observation (M+1) is due by the end of month M+3
        published = _month_end(_shift_month(date(last.year, last.month, 1), 2))
        nxt = _month_end(_shift_month(date(last.year, last.month, 1), 3))
    elif spec["kind"] == "bd_after":
        published = _add_bd(last, int(spec["n"]), hol)
        nxt = _add_bd(_next_bd(last, hol), int(spec["n"]), hol)
    elif spec["kind"] == "weekly_lag":
        published = last + timedelta(days=int(spec["lag"]))
        nxt = last + timedelta(days=7 + int(spec["lag"]))
    elif spec["kind"] == "weekly_pkg_mon":
        # t569u: filas diarias publicadas en paquete semanal el lunes (día hábil) siguiente al último dato; el siguiente paquete, 7 días después
        mon = last + timedelta(days=(7 - last.weekday()) % 7 or 7)
        published = mon if (mon.weekday() < 5 and mon.isoformat() not in hol) else _next_bd(mon, hol)
        nxt0 = mon + timedelta(days=7)
        nxt = nxt0 if (nxt0.weekday() < 5 and nxt0.isoformat() not in hol) else _next_bd(nxt0, hol)
    elif spec["kind"] == "monthly_edition":
        # t569u: edición mensual; dato hasta el día D del mes M publicado `lag` días después; la siguiente edición, un mes más tarde
        published = last + timedelta(days=int(spec["lag"]))
        nxt = _shift_month(last, 1) + timedelta(days=int(spec["lag"]))
    elif spec["kind"] == "step":
        published, nxt = last, None
    else:
        raise ValueError("unknown real calendar kind: %s" % spec.get("kind"))
    src = "rule"
    if spec["kind"] == "monthly_next" and next_publication is not None:
        nxt, src = next_publication, "release_calendar"
        if published_real is not None:
            published = published_real
    st = "fresh" if (nxt is None or today <= nxt) else "stale"
    out = {"status": st, "published": published.isoformat(), "calendar": calendar,
           "calendar_url": spec["url"], "calendar_label": spec["label"]}
    if nxt is not None:
        out["next_publication"] = nxt.isoformat()
        out["next_publication_source"] = src
    return out


def _month_end(d: date) -> date:
    if d.month == 12:
        return date(d.year, 12, 31)
    return date(d.year, d.month + 1, 1) - timedelta(days=1)


def _shift_month(d: date, months: int) -> date:
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    day = min(d.day, _month_end(date(y, m, 1)).day)
    return date(y, m, day)


def next_official_publication(calendar: str, last: date) -> date:
    """Expected next official release after an observation dated `last`."""
    spec = OFFICIAL_CALENDARS[calendar]
    if spec["kind"] == "monthly_day":
        # Last obs in month M is typically posted on day 4 of month M;
        # the next batch is day 4 of M+1.
        nxt = _shift_month(date(last.year, last.month, 1), 1)
        return date(nxt.year, nxt.month, int(spec["day"]))
    if spec["kind"] == "weeks_after_month_end":
        # last is usually the 1st of the reference month (Valet/C2).
        # Next observation = following month; deadline = that month-end + N weeks.
        ref_end = _month_end(last) if last.day == 1 else last
        nxt_ref_end = _month_end(ref_end + timedelta(days=1))
        return nxt_ref_end + timedelta(weeks=int(spec["weeks"]))
    raise ValueError("unknown official calendar kind: %s" % spec.get("kind"))


def official_calendar_freshness(last: date, today: date, calendar: str) -> dict:
    spec = OFFICIAL_CALENDARS[calendar]
    nxt = next_official_publication(calendar, last)
    st = "source_current" if today <= nxt else "stale"
    return {
        "status": st,
        "next_publication": nxt.isoformat(),
        "calendar": calendar,
        "calendar_url": spec["url"],
        "calendar_label": spec["label"],
    }


def freshness(last_date: Optional[str], frequency: str, cfg: dict, now: Optional[datetime] = None, lag_days: int = 0,
              calendar: Optional[str] = None) -> Dict[str, object]:
    """fresh: age <= 1.5 x nominal period; stale: <= 3 x; else unavailable-by-age (reported as 'stale' with age flag).
    Monthly series get the configured publication-lag allowance.
    calendar='weekly_friday' uses the Friday weekly presentation rule instead of 1.5×/3×."""
    now = now or datetime.now(timezone.utc)
    if not last_date:
        return {"status": "unavailable", "age_days": None}
    last = datetime.strptime(last_date, "%Y-%m-%d").date()
    age = (now.date() - last).days
    if cfg.get("currency") == "GBP" and calendar == "boe_sonia_iadb":
        from .calendar_gbp import sonia_freshness
        return sonia_freshness(last, now, cfg)
    if calendar == "weekly_friday":
        return {"status": weekly_friday_freshness(last, now.date()), "age_days": age}
    if calendar in OFFICIAL_CALENDARS:
        out = official_calendar_freshness(last, now.date(), calendar)
        out["age_days"] = age
        return out
    if calendar in REAL_CALENDARS:
        out = real_calendar_freshness(last, now.date(), calendar, cfg)
        out["age_days"] = age
        return out
    rules = cfg.get("status_rules", {})
    period = rules.get("nominal_period_days", {}).get(frequency, 7)
    if frequency == "monthly":
        period = period + rules.get("monthly_lag_allowance_days", 75)
    period = period + lag_days
    fresh_mult = rules.get("fresh_multiplier", 1.5)
    stale_mult = rules.get("stale_multiplier", 3.0)
    if age <= period * fresh_mult:
        st = "fresh"
    elif age <= period * stale_mult:
        st = "stale"
    else:
        st = "stale"  # very old but present: still shown, flagged by age
    return {"status": st, "age_days": age}


def evaluate_series(name: str, series: Series, frequency: str, cfg: dict, z_thresh: float = 3.5,
                    holidays: Optional[List[str]] = None, now: Optional[datetime] = None, lag_days: int = 0,
                    calendar: Optional[str] = None) -> dict:
    holidays = holidays or []
    if not series:
        return {"name": name, "total_points": 0, "valid_points": 0, "outliers": 0, "last_valid_date": None,
                "freshness": "unavailable", "age_days": None,
                "confidence": {"score": 0, "tier": "CRITICAL", "penalties": [{"type": "empty", "penalty": 100}]}}
    checked = modified_z(series, z_thresh)
    valid = [p for p in checked if p["value"] is not None]
    last_valid = valid[-1]["date"] if valid else None
    fr = freshness(last_valid, frequency, cfg, now, lag_days, calendar=calendar)
    score, pen = 100, []
    if fr["status"] == "stale":
        p = 30 if fr["age_days"] and fr["age_days"] > 3 * cfg.get("status_rules", {}).get("nominal_period_days", {}).get(frequency, 7) else 15
        score -= p
        pen.append({"type": "stale", "penalty": p})
    # unexpected nulls in last 30 (only meaningful for daily series with explicit nulls)
    recent = checked[-30:]
    unexp = sum(1 for p in recent if p["value"] is None and not expected_missing(p["date"], holidays))
    if unexp:
        p = round(40 * unexp / len(recent))
        score -= p
        pen.append({"type": "nulls", "penalty": p})
    if valid and valid[-1]["outlier"]:
        p = 15 if abs(valid[-1]["mz"]) > 5 else 8
        score -= p
        pen.append({"type": "outlier", "penalty": p})
    score = max(0, min(100, score))
    tier = "HIGH" if score >= 90 else "MEDIUM" if score >= 70 else "LOW" if score >= 50 else "CRITICAL"
    out = {"name": name, "total_points": len(checked), "valid_points": len(valid),
            "outliers": sum(1 for p in checked if p["outlier"]), "last_valid_date": last_valid,
            "latest_outlier": bool(valid and valid[-1]["outlier"]), "latest_mz": valid[-1]["mz"] if valid else None,
            "freshness": fr["status"], "age_days": fr["age_days"],
            "confidence": {"score": score, "tier": tier, "penalties": pen}}
    for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
        if fr.get(k):
            out[k] = fr[k]
    if cfg.get("currency") == "GBP" and calendar == "boe_sonia_iadb":
        for key in ("benchmark_publication_at", "iadb_publication_due_at", "next_publication_at"):
            if key in fr:
                out[key] = fr[key]
    return out


def system_summary(per_series: Dict[str, dict]) -> dict:
    scores = [v["confidence"]["score"] for v in per_series.values()]
    if not scores:
        return {"average": 0, "abv90": 0, "blw70": 0, "lowest": None}
    lowest = min(per_series.items(), key=lambda kv: kv[1]["confidence"]["score"])
    return {"average": round(sum(scores) / len(scores)), "abv90": sum(1 for s in scores if s >= 90),
            "blw70": sum(1 for s in scores if s < 70), "lowest": {"series": lowest[0], "score": lowest[1]["confidence"]["score"]}}
