"""Mesa Macro FX — ingestion runner.
Usage:
  python -m ingest.run --ccy cad --lane weekly|daily|monthly|all [--backfill] [--fixtures fixtures/cad]
Writes data/<ccy>/*.json, history/<ccy>/*.csv, logs/<ccy>/*.json. Never fetches from the browser: this is the only
place that talks to sources. Frontend and agents read the JSON only."""
from __future__ import annotations
import argparse
import csv
import json
import os
import sys
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from . import blocks as B
from . import engine as E
from .providers import ValetProvider, StatCanProvider, ReceiverGeneralProvider, IadbProvider, OnsProvider, RbaProvider, ProviderError, fetch_rss
from . import blocks_gbp as BG
from . import blocks_aud as BA
from . import blocks_jpy as BJ
from . import providers_jpy as PJ
from . import blocks_chf as BC
from . import providers_chf as PC
from . import blocks_nzd as BN
from . import providers_nzd as PN
from . import blocks_usd as BU
from . import providers_usd as PU
from . import blocks_eur as BE
from . import providers_eur as PE
from . import event_freshness as EF
from .quality import evaluate_series, system_summary, _holidays
from .series import Series, clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(path: str) -> Optional[dict]:
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            return None
    return None


def save_json(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)


def _v04_window_days(a) -> int:
    """v0.4 flow window: MESA_V04_YEARS (default 3 years) on incremental lanes; a --backfill run (manual or the monthly cron) opens it to
    8 years so the archives cover every currency's calibration era (earliest 2020-03, CAD) for the replay. The sources behind the
    window are full-history files already downloaded, so the wider window costs parsing, not requests."""
    years = int(os.environ.get("MESA_V04_YEARS", "3"))
    if getattr(a, "backfill", False):
        years = max(years, 8)
    return years * 365


# t611u §1.1 · BoE operation workbooks guarded row by row: kind → (date field, value field, entries held on a regression)
BOE_ROWS_GUARD = {
    "str": ("operation_date", "allocated_m", ("str_net_daily", "str_outstanding_ops", "str_cover")),
    "iltr": ("operation_date", "allocated_m", ("iltr_net_daily", "iltr_outstanding_ops", "iltr_cover")),
    "ctrf": ("operation_date", "allocated_m", ("ctrf_net_daily",)),
    "apf_sales": ("settlement_date", "allocated_proceeds_m", ("apf_sales_daily", "apf_sales_5d", "apf_gilt_sales_by_bucket")),
}


def append_history_csv(path: str, name: str, series: Series) -> None:
    """Append-only CSV per series (full history; JSON keeps only the compact window)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    existing: Dict[str, float] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) == 2 and row[0] != "date":
                    try:
                        existing[row[0]] = float(row[1])
                    except ValueError:
                        pass
    from . import source_regression as SR  # t611u §1.1: a download that regresses is not written (history keeps the official data)
    if not SR.guard_series(path, name, existing, series):
        return
    merged = dict(existing)
    merged.update({d: v for d, v in series if v is not None})
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", name])
        for d in sorted(merged):
            w.writerow([d, merged[d]])


def SR_missing(hist_dir: str, got: Dict[str, Series]) -> None:
    """t614u: JPY ITS weekly CSV — series of the file that existed in history/ and did not arrive are held, never dropped."""
    from . import source_regression as SR
    SR.guard_missing(hist_dir, got, {"its_foreign_jgb_weekly": ["foreign_jgb_flow_weekly"]},
                     "MoF ITS semanal (week.csv)", "MoF ITS semanal (week.csv)", "MoF ITS weekly (week.csv)")


def fiscal_flows_score_point(regime: dict) -> Optional[tuple]:
    """(as_of, v0.3 fiscal flows-only score) for history/<ccy>/fiscal_flows_score.csv — the live extension of
    calibration/conviction/fiscal_panel.json (jefe de mesa v2, Treasury column). The score is components.score_flows_only
    of the fiscal block (engine.py keeps the v0.3 components beside a v0.4 print); on a v0.4-active block the date is the
    v0.3 shadow's as_of. None for a NO SIGNAL block (nothing is written)."""
    fi = (regime.get("regimes") or {}).get("fiscal") or {}
    v3 = fi.get("v03_shadow") if fi.get("engine") == "0.4" else fi
    if not v3 or v3.get("regime") == "NO SIGNAL" or v3.get("score") is None:
        return None
    sc = (fi.get("components") or {}).get("score_flows_only")
    d = v3.get("as_of")
    return (d[:10], float(sc)) if sc is not None and d else None


def series_ids(cfg: dict, block: str, source: Optional[str] = None) -> List[str]:
    """ids of a block; source="valet" leaves out series served by another provider (e.g. StatCan in CAD banking)"""
    return [s["id"] for s in cfg["blocks"][block]["series"].values()
            if s.get("id") and (source is None or s.get("source", "valet") == source)]


def _merge_hist(hist_dir: str, got: Dict[str, Series], ids: List[str]) -> Dict[str, Series]:
    """incremental runs: merge with history CSVs so rolling windows keep their length"""
    for i in ids:
        p = os.path.join(hist_dir, "%s.csv" % i)
        if os.path.exists(p):
            old = [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"]
            got[i] = clean(old + got.get(i, []))
    return got


def _reconcile_step_history(valet, cfg: dict, hist_dir: str, rates_raw: Dict[str, Series], oplog: str, start_full: str,
                            max_removed: int = 3, recent_days: int = 120) -> List[str]:
    """t17dic (orden de Rumi, 17-dic-2026): las series escalón de Valet (banda operativa OPERATING.BAND.LO/HI) solo tienen fila en
    cada cambio. El 15-dic Valet publicó un día erróneo (2026-12-14 con la banda anterior 2.45/2.75) y luego lo retiró al revisar;
    el history append-only se quedó con esa fila fantasma y el depósito publicado volvió a 2.45 cuando la banda oficial vigente
    desde el 10-dic es 2.70/3.00. Regla: en cada refresco se baja la serie escalón completa (son pocas filas) y el history queda
    igual que la fuente oficial. Solo se quitan filas que la fuente ya no publica si son recientes (<= recent_days) y pocas
    (<= max_removed): una descarga truncada nunca borra historia. Devuelve las fechas quitadas."""
    step_ids = [s["id"] for s in cfg["blocks"]["rates"]["series"].values() if s.get("step") and s.get("id")]
    if not step_ids:
        return []
    try:
        full = valet.fetch(step_ids, start_date=start_full)
    except ProviderError as e:
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "valet step series", "error": str(e)})
        return []
    removed_all: List[str] = []
    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=recent_days)).isoformat()
    for i in step_ids:
        src = clean(full.get(i, []))
        if not src:
            continue
        p = os.path.join(hist_dir, "%s.csv" % i)
        old: Dict[str, float] = {}
        if os.path.exists(p):
            old = {r[0]: float(r[1]) for r in csv.reader(open(p, encoding="utf-8")) if len(r) == 2 and r[0] != "date"}
        src_d = dict(src)
        removed = sorted(d for d in old if d not in src_d)
        if removed and (len(removed) > max_removed or min(removed) < cutoff):
            E.log_event(oplog, "STEP_HISTORY_KEPT", "system", {"series": i, "absent_in_source": removed[:10],
                                                                "reason": "too many or too old: possible truncated download, history kept"})
            continue
        if removed or any(old.get(d) != v for d, v in src):
            with open(p, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["date", i])
                for d, v in src:
                    w.writerow([d, v])
            if removed:
                E.log_event(oplog, "STEP_HISTORY_RECONCILED", "system", {"series": i, "removed_dates": removed,
                                                                        "source": "Valet %s (serie completa)" % i})
                removed_all += ["%s:%s" % (i, d) for d in removed]
        rates_raw[i] = src
    return removed_all


def fetch_cad(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    valet = ValetProvider(cfg["sources"]["valet"]["base_url"], fixtures_dir=a.fixtures)
    rg_cfg = cfg["sources"]["receiver_general"]
    rgp = ReceiverGeneralProvider(rg_cfg["csv_current"], rg_cfg["csv_archive"], fixtures_dir=a.fixtures)

    lanes = ["weekly", "daily", "monthly"] if a.lane == "all" else [a.lane]
    start = cfg["sources"]["valet"]["params"]["backfill"].split("=")[1] if a.backfill else None
    recent = None if a.backfill else int(cfg["sources"]["valet"]["params"]["incremental"].split("=")[1])

    def fetch_valet(ids: List[str]) -> Dict[str, Series]:
        try:
            got = valet.fetch(ids, start_date=start, recent=recent)
        except ProviderError as e:
            errors.append("valet: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "valet", "error": str(e)})
            got = {i: [] for i in ids}  # a Valet outage must not empty the blocks: the history below still feeds them (lane audit 2026-09-11)
        # incremental (or failed fetch): merge with history CSVs so percentiles keep their window
        if (not a.backfill or not any(got.values())) and not a.fixtures:
            for i in ids:
                p = os.path.join(hist_dir, "%s.csv" % i)
                if os.path.exists(p):
                    old = [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"]
                    got[i] = clean(old + got[i])
        return got

    rates_raw: Dict[str, Series] = {}
    # ── 1 · central bank + 4 · rates (weekly lane also refreshes rates so spreads are current) ──
    if "weekly" in lanes or "daily" in lanes:
        ids = series_ids(cfg, "rates")
        rates_raw = fetch_valet(ids)
        if not a.fixtures:
            _reconcile_step_history(valet, cfg, hist_dir, rates_raw, oplog, cfg["sources"]["valet"]["params"]["backfill"].split("=")[1])
        blocks["rates"] = B.build_rates(cfg, rates_raw, prev.get("rates"))
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, rates_raw.get(i, []))
    # t589u: the daily lane also refreshes the BoC weekly layer. Valet publishes the Wednesday B2 figures on an irregular
    # day (2026-12-02 was still absent on 2026-12-05/06, present on 2026-12-07); with the weekly lane only (Fri 19:00Z) a late
    # publication left the layer one full cycle behind. Daily runs (Mon–Fri 21:30Z) pick it up within one business day.
    if "weekly" in lanes or "daily" in lanes:
        ids = series_ids(cfg, "central_bank")
        n_err = len(errors)
        cb_raw = fetch_valet(ids)
        blocks["central_bank"] = B.build_central_bank(cfg, cb_raw, prev.get("central_bank"))
        if len(errors) == n_err and not a.fixtures:
            blocks["central_bank"]["valet_checked_at"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        elif (prev.get("central_bank") or {}).get("valet_checked_at"):
            blocks["central_bank"]["valet_checked_at"] = prev["central_bank"]["valet_checked_at"]
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, cb_raw.get(i, []))
    # ── 2 · fiscal (daily lane: Receiver General; weekly Valet cross-check) ──
    if "daily" in lanes or "weekly" in lanes:
        try:
            rg = rgp.fetch(include_archive=a.backfill)
        except ProviderError as e:
            errors.append("receiver_general: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "receiver_general", "error": str(e)})
            rg = {}
        if not a.backfill and not a.fixtures:
            for k in ReceiverGeneralProvider.KEYS:
                p = os.path.join(hist_dir, "%s.csv" % k)
                if os.path.exists(p):
                    old = [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"]
                    rg[k] = clean(old + rg.get(k, []))
        # t510u: V36811 (monthly) retired; weekly GOCCADDEP_WEEKLY / G4_WEEKLY series come from config (regime_vote=false)
        fis_ids = ["V36628"] + [sc["id"] for sc in cfg["blocks"]["fiscal"]["series"].values() if sc.get("regime_vote") is False and sc.get("id")]
        fis_valet = fetch_valet(fis_ids)
        blocks["fiscal"] = B.build_fiscal(cfg, fis_valet, rg, prev.get("fiscal"))
        for k in ReceiverGeneralProvider.KEYS:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, rg.get(k, []))
        for i in fis_ids[1:]:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, fis_valet.get(i, []))
    # ── 3 · banking transmission (t510u: block A weekly posted rates → every lane; block B monthly reference) ──
    if "monthly" in lanes or "weekly" in lanes or "daily" in lanes:
        ids = series_ids(cfg, "banking")
        bk_raw = fetch_valet(series_ids(cfg, "banking", "valet"))
        sc_ids = series_ids(cfg, "banking", "statcan")
        sc_rel: Dict[str, Dict[str, str]] = {}
        if sc_ids:
            try:
                _scp = StatCanProvider(fixtures_dir=a.fixtures)
                sc = _scp.fetch(sc_ids, latest_n=300 if a.backfill else 60)
                sc_rel = getattr(_scp, "release_times", {}) or {}
            except ProviderError as e:
                errors.append("statcan: %s" % e)
                E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "statcan", "error": str(e)})
                sc = {i: [] for i in sc_ids}
            if not a.fixtures:
                for i in sc_ids:                                   # merge with history (and survive an outage)
                    p = os.path.join(hist_dir, "%s.csv" % i)
                    if os.path.exists(p):
                        old = [(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"]
                        sc[i] = clean(old + sc.get(i, []))
            bk_raw.update(sc)
        # t510u: real StatCan publication time (releaseTime) of the 5 block-B references (Valet C1/C2 ids are the same StatCan vectors)
        if not a.fixtures:
            b_ids = [sc0["id"] for sc0 in cfg["blocks"]["banking"]["series"].values() if sc0.get("block") == "B"]
            try:
                _rp = StatCanProvider()
                _rp.fetch(b_ids, latest_n=3)
                for i, m in _rp.release_times.items():
                    sc_rel.setdefault(i, {}).update(m)
            except ProviderError as e:
                errors.append("statcan_release_times: %s" % e)
        # t519u/t520u: target series for the prime coherence check (from the rates fetch, else the history archive)
        _tid = ((cfg["blocks"]["banking"].get("coherence_with_target") or {}).get("series", {}).get("prime", {}) or {}).get("target_id")
        if _tid and not bk_raw.get(_tid):
            bk_raw[_tid] = (rates_raw.get(_tid) if rates_raw else None) or _merge_hist(hist_dir, {}, [_tid]).get(_tid, [])
        blocks["banking"] = B.build_banking(cfg, bk_raw, blocks.get("rates"), prev.get("banking"), release_times=sc_rel)
        bk_raw.pop(_tid, None) if _tid and _tid not in ids else None
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, bk_raw.get(i, []))

    # ── v0.4 · operation-level sources (daily + weekly lanes): Valet groups, daily indicators table ──
    if "daily" in lanes or "weekly" in lanes:
        _cad_v04(cfg, a, blocks, hist_dir, oplog, errors, rates_raw)
    return blocks


def _cad_v04(cfg: dict, a, blocks: Dict[str, dict], hist_dir: str, oplog: str, errors: List[str], rates_raw: Dict[str, Series]) -> None:
    """CAD v0.4 (CAMBIOS C1–C6): daily settlement balances archive, term repo / OR / ORR / RG AM auctions, net issuance to the
    private sector, CORRA IQR. Blocks are enriched in place; live scores untouched (shadow components_v04)."""
    from .providers import ValetGroupProvider, MarketOpsIndicatorsProvider
    from . import ops_cad as O
    from . import blocks_cad_v04 as V4
    v04 = cfg["sources"].get("valet_groups", {})
    gp = ValetGroupProvider(cfg["sources"]["valet"]["base_url"], fixtures_dir=a.fixtures)
    start = None if a.backfill else v04.get("incremental_start")
    rows: Dict[str, List[dict]] = {}
    for key, group in O.GROUPS.items():
        try:
            rows[key] = gp.fetch(group, start_date=start)
        except ProviderError as e:
            rows[key] = []
            errors.append("valet_group[%s]: %s" % (group, e))
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "valet_group", "group": group, "error": str(e)})
    available_groups = {key for key, values in rows.items() if values}
    # incremental runs merge with the archived rows so flows keep their history
    if not a.fixtures:
        for key, group in O.GROUPS.items():
            p = os.path.join(hist_dir, "groups", "%s.csv" % group)
            rows[key] = _merge_group_rows(p, rows[key])
    # daily indicators table → archive
    ind_path = os.path.join(hist_dir, "market_ops_indicators.csv")
    try:
        fresh = MarketOpsIndicatorsProvider(cfg["sources"].get("market_ops_indicators", {}).get("url", MarketOpsIndicatorsProvider().url), fixtures_dir=a.fixtures).fetch()
        ind = O.merge_archive(ind_path, fresh) if not a.fixtures else fresh
    except ProviderError as e:
        errors.append("market_ops_indicators: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "market_ops_indicators", "error": str(e)})
        ind = O.read_archive(ind_path)
    from datetime import date, timedelta
    today = date.today().isoformat()
    # t510u: preliminary → final vintages of the daily total (Lynx + RTR) → revisions.json
    if not a.fixtures and ind.get("settlement_total"):
        vpath = os.path.join(hist_dir, "TOTAL_SETTLEMENT_BALANCES.csv")
        vrevs = O.settlement_vintages(vpath, ind["settlement_total"], today)
        if blocks.get("central_bank"):
            blocks["central_bank"]["settlement_vintage"] = O.read_vintages(vpath)
            blocks["central_bank"]["vintage_revisions"] = vrevs
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)
    ops: Dict[str, Series] = {}
    ops.update(O.term_repo_series(rows.get("term_repo", []), days))
    ops.update(O.or_orr_series(rows.get("or", []), rows.get("orr", [])))
    rg = O.rgam_series(rows.get("rgam", []), days)
    iss = O.issuance_series(rows.get("tbill", []), rows.get("bond", []), rows.get("bond_repurchase", []), start=v04.get("issuance_start", "2005-01-01"), days=days)
    if blocks.get("fiscal"):
        blocks["fiscal"]["_operation_schedules"] = EF.canadian_operations(rows, available_groups)
    cb = blocks.get("central_bank")
    reserves_w: Series = []
    if cb:
        reserves_w = clean([(d, v) for d, v in zip(cb["history"]["dates"], cb["history"]["rows"].get("reserves", [])) if v is not None])
        V4.enrich_central_bank(cb, cfg, ind, ops)
    if blocks.get("fiscal"):
        V4.enrich_fiscal(blocks["fiscal"], cfg, iss, rg, reserves_w)
        # ── round 2: BoC holdings by ISIN → net redemptions / coupons ──
        try:
            netcal, nethist, hnote = _cad_holdings(cfg, a, gp, hist_dir, days, errors, oplog)
            V4.enrich_fiscal_net(blocks["fiscal"], cfg, iss, netcal, nethist, reserves_w)
            for k in ("net_issuance_private_v2_daily", "bond_redemptions_net_daily", "bond_coupons_net_daily"):
                if nethist.get(k):
                    append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, [(d, v) for d, v in nethist[k] if v is not None])
            E.log_event(oplog, "CAD_HOLDINGS", "system", hnote)
            _cad_fiscal_residual(cfg, blocks["fiscal"], nethist, hist_dir, a)
        except Exception as e:  # noqa
            errors.append("boc_holdings: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "boc_holdings", "error": str(e)})
    if blocks.get("rates"):
        V4.enrich_rates(blocks["rates"], cfg, rates_raw)
        # t519u/t520u: funding level = CORRA − objetivo, media 5 d, era 30-ene-2025, with the Bank's daily interventions
        try:
            from . import funding_cad as FC
            fin: Dict[str, Series] = {}
            for sid, ik in (("SPRA_OUT", "ind_or"), ("ACTUAL", "settlement_actual"), ("REAL_TIME_RAIL_AMOUNT", "settlement_rtr")):
                got = (_merge_hist(hist_dir, {}, [sid]).get(sid, []) if not a.fixtures else []) + list(ind.get(ik, []))
                fin[sid] = clean(got)
                if not a.fixtures:
                    append_history_csv(os.path.join(hist_dir, "%s.csv" % sid), sid, ind.get(ik, []))
            rt_ = dict(fin["REAL_TIME_RAIL_AMOUNT"])
            res_d = [(d, v + rt_.get(d, 0.0)) for d, v in fin["ACTUAL"]]
            rr = {k: S_rates for k, S_rates in ((k2, clean(rates_raw.get(sc2["id"], []))) for k2, sc2 in cfg["blocks"]["rates"]["series"].items() if sc2.get("id"))}
            FC.apply_rates(cfg, blocks["rates"], rr, fin["SPRA_OUT"], rows.get("term_repo", []), res_d)
        except Exception as e:  # noqa
            errors.append("funding_cad: %s" % e)
            E.log_event(oplog, "FUNDING_CAD_ERROR", "system", {"error": str(e)})
    for k in ("term_repo_net_daily", "term_repo_outstanding", "overnight_ops_net_daily"):
        append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ops.get(k, []))
    for k in ("rg_am_net_daily", "rg_am_outstanding"):
        append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, rg.get(k, []))
    for k in ("net_issuance_private_daily", "issued_private", "matured_private"):
        append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, iss.get(k, []))
    E.log_event(oplog, "CAD_V04", "system", {"groups": {k: len(v) for k, v in rows.items()}, "indicator_days": len(ind.get("settlement_actual", [])),
                                             "net_issuance_last": iss.get("net_issuance_private_daily", [])[-1] if iss.get("net_issuance_private_daily") else None})


def _read_hist(hist_dir: str, k: str) -> Series:
    p = os.path.join(hist_dir, "%s.csv" % k)
    if not os.path.exists(p):
        return []
    return clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", None)])


def _cad_fiscal_residual(cfg: dict, fi: dict, nethist: Dict[str, Series], hist_dir: str, a) -> None:
    """t595u: daily fiscal flow ex financing (residual of the RG account) + weekly control against V36628. Context, votes: false."""
    from . import cad_fiscal_split as FS
    from .blocks import entry
    spec = cfg["blocks"]["fiscal"]["fiscal_flow_ex_financing"]
    close = _read_hist(hist_dir, "rg_closing_balance")
    td = _read_hist(hist_dir, "rg_term_deposits")
    pr = nethist.get("net_issuance_principal_daily", [])
    cp = [(d, v) for d, v in nethist.get("bond_coupons_net_daily", []) if v is not None]
    cpd = dict(cp)
    cp_grid = [(d, cpd.get(d, 0.0)) for d, _ in pr]
    rows = FS.residual_daily(close, td, pr, cp_grid)
    res = [(r["date"], r["residual"]) for r in rows]
    unit = cfg["units"]["balance_sheet"]
    # freshness = the RG CSV it is built from (same lag and calendar as rg_closing_balance in blocks.py)
    e = entry("fiscal_flow_ex_financing_daily", res, spec["label_en"], "daily", unit, cfg, "derived", status="fresh" if res else "unavailable",
              lag_days=12, freshness_calendar="pspc_sqt_dcb")
    e.update({"label_en": spec["label_en"], "label_es": spec["label_es"], "votes": False, "vota": False, "role": "context", "role_es": "contexto (no vota)",
              "weight": 0.0, "method": spec["method"], "method_es": spec["method_es"], "origin": spec["origin"],
              "reconciliation_daily": rows[-10:], "reconciliation_weekly": FS.weekly_control(_read_hist(hist_dir, "V36628"), close, rows, float(spec["v36628_rounding_bound"]))[-6:],
              "origin_en": spec["origin_en"], "rounding_bound_origin": spec["v36628_rounding_bound_origin"],
              "rounding_bound_origin_en": spec["v36628_rounding_bound_origin_en"]})
    fi["derived"]["fiscal_flow_ex_financing_daily"] = e


def _cad_holdings(cfg: dict, a, gp, hist_dir: str, days: List[str], errors: List[str], oplog: str):
    """BoC holdings page (by ISIN, daily as-of) + monthly historical blobs (2018-12→) + Valet GOC_OUTSTANDING (nominal by ISIN)
    → net calendars (today) and dense daily net history (replay). Fixture mode reads fixtures/cad/boc_holdings_*.html and GOC_OUTSTANDING_latest.csv."""
    from . import ops_cad_holdings as H
    from .providers import _get as _pget
    import time as _time
    from datetime import date, timedelta
    src = cfg["sources"].get("boc_holdings", {})
    page_url = src.get("url", "https://www.bankofcanada.ca/markets/government-securities-auctions/bank-of-canada-holdings/")
    h_arch = os.path.join(hist_dir, "boc_holdings.csv")
    o_arch = os.path.join(hist_dir, "goc_outstanding.csv")
    note: Dict[str, object] = {}
    if a.fixtures:
        rows = H.parse_boc_holdings_html(open(os.path.join(a.fixtures, "boc_holdings_2026-09-10.html"), encoding="utf-8").read())
        bp = os.path.join(a.fixtures, "boc_holdings_blob_boc_holdings_2026_08.html")
        if os.path.exists(bp):
            rows += H.parse_boc_holdings_html(open(bp, encoding="utf-8").read())
        outstanding = H.goc_outstanding_from_csv(os.path.join(a.fixtures, "GOC_OUTSTANDING_latest.csv"))
        hist_rows, out_hist = rows, outstanding
    else:
        try:
            rows = H.parse_boc_holdings_html(_pget(page_url, as_json=False, timeout=60))
            hist_rows = H.merge_holdings_archive(h_arch, rows)
            have = {r["asof"][:7] for r in hist_rows}
            want = [n for n in H.blob_names() if n[13:20].replace("_", "-") not in have]
            if a.backfill or len(have) < 3:
                got = 0
                for n in want[-120:]:
                    try:
                        hist_rows = H.merge_holdings_archive(h_arch, H.parse_boc_holdings_html(_pget(H.blob_url(n), as_json=False, timeout=60)))
                        got += 1
                    except Exception as e:  # noqa
                        errors.append("boc_holdings_blob[%s]: %s" % (n, str(e)[:80]))
                        if got == 0 and len(errors) > 3:
                            break
                    _time.sleep(0.6)
                note["blobs_fetched"] = got
            else:
                note["blobs_pending"] = len(want)
            since = (date.today() - timedelta(days=21)).isoformat()
            obs = gp.fetch("GOC_OUTSTANDING", start_date=since)
            outstanding = H.parse_goc_outstanding(obs)
            out_hist = _merge_outstanding_archive(o_arch, outstanding)
        except Exception as e:  # noqa — la descarga falló: se usa el archivo ya guardado, con su fecha real
            errors.append("boc_holdings: %s" % e)
            hist_rows = H.read_holdings_archive(h_arch)
            if not hist_rows:
                raise
            latest = max(r["asof"] for r in hist_rows)
            rows = [r for r in hist_rows if r["asof"] == latest]
            out_hist = _merge_outstanding_archive(o_arch, [])
            if not out_hist:
                raise
            latest_o = max(r["asof"] for r in out_hist)
            outstanding = [r for r in out_hist if r["asof"] == latest_o]
            note["fallback"] = "archive"
    netcal = H.net_calendar(outstanding, rows)
    nethist = H.net_daily_history(hist_rows, out_hist, days)
    ha = netcal.get("holdings_asof", [])
    note.update({"holdings_asof": ha[-1][0] if ha else None, "holdings_rows": len(rows), "history_asofs": len({r["asof"] for r in hist_rows}),
                 "outstanding_asof": outstanding[0]["asof"] if outstanding else None, "outstanding_isins": len(outstanding), "unmatched": netcal.get("_unmatched", [])})
    return netcal, nethist, note


def _merge_outstanding_archive(path: str, snap: List[dict]) -> List[dict]:
    """month-end style archive of GOC_OUTSTANDING snapshots: keeps the latest as-of per calendar month plus the latest snapshot"""
    cols = ["asof", "isin", "security_type", "instrument_type", "coupon", "issue_date", "maturity", "outstanding", "inflation_adjusted"]
    old: List[dict] = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["outstanding"] = float(r["outstanding"]) if r.get("outstanding") else None
                r["inflation_adjusted"] = float(r["inflation_adjusted"]) if r.get("inflation_adjusted") else None
                r["coupon"] = float(r["coupon"]) if r.get("coupon") else None
                old.append(r)
    by_month: Dict[str, str] = {}
    for r in old + snap:
        m = r["asof"][:7]
        if r["asof"] >= by_month.get(m, ""):
            by_month[m] = r["asof"]
    keep_asofs = set(by_month.values())
    rows = [r for r in old + snap if r["asof"] in keep_asofs]
    seen = set()
    out: List[dict] = []
    for r in sorted(rows, key=lambda r: (r["asof"], r["isin"])):
        k = (r["asof"], r["isin"])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in out:
            w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in cols})
    return out


def _merge_group_rows(path: str, fresh: List[dict]) -> List[dict]:
    """append-only archive of group observations keyed by the group's id column (first column ending in '_id' or 'id')"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old: List[dict] = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = [dict(r) for r in csv.DictReader(f)]
    allrows = old + fresh
    if not allrows:
        return []
    keycol = next((c for c in allrows[0].keys() if c.endswith("_id") or c == "id"), None)
    merged: Dict[str, dict] = {}
    for r in allrows:
        k = r.get(keycol) if keycol else json.dumps(r, sort_keys=True)
        merged[k] = r
    cols: List[str] = []
    for r in merged.values():
        for c in r:
            if c not in cols:
                cols.append(c)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in merged.values():
            w.writerow(r)
    return list(merged.values())


def fetch_gbp(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """GBP lanes: weekly and daily (Weekly Report + rates), monthly (ONS fiscal + Money & Credit).
    IADB rule: one batched request per lane, verified batch first, >= 2.5 s apart, never parallel."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    src = cfg["sources"]
    raw_dir = os.path.join(ROOT, "logs", "gbp", "raw") if not a.fixtures else None
    iadb = IadbProvider(src["boe_iadb"]["base_url"], fixtures_dir=a.fixtures, raw_dir=raw_dir, attempts=1)
    ons = OnsProvider(src["ons_api"]["base_url"], fixtures_dir=a.fixtures)
    refresh_daily = a.lane in ("daily", "weekly", "all")
    lanes = ["weekly", "daily", "monthly"] if a.lane == "all" else [a.lane]
    today = E.now_iso()[:10]
    from datetime import date, timedelta
    def _from(days: int) -> str:
        return (date.today() - timedelta(days=days)).isoformat()

    iadb_answer: Dict[str, Dict[str, Series]] = {}

    def _iadb(ids: List[str], backfill_days: int, incremental_days: int, tag: str) -> Dict[str, Series]:
        try:
            got = iadb.fetch(ids, _from(backfill_days if a.backfill else incremental_days), today)
        except ProviderError as e:
            errors.append("boe_iadb[%s]: %s" % (tag, e))
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "boe_iadb", "batch": tag, "error": str(e)})
            got = {i: [] for i in ids}
        iadb_answer[tag] = {k: list(v) for k, v in got.items()}  # t604u: the IADB answer itself, before history, is the control
        if not a.fixtures:
            got = _merge_hist(hist_dir, got, ids)  # always merge: a failed batch keeps the last good history (stale, never synthetic)
        return got

    if refresh_daily:
        ids = series_ids(cfg, "rates") + [cfg["desk_exports"]["gbpusd"]["id"], cfg["desk_exports"]["eurgbp_inv"]["id"]]
        r_raw = _iadb(ids, 3 * 365 + 30, 30, "daily")
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, r_raw.get(i, []))
    if refresh_daily:
        ids = series_ids(cfg, "central_bank")
        cb_raw = _iadb(ids, 6 * 365 + 30, 60, "weekly")
        web_control = None
        if cfg.get("t604u") and not a.fixtures:
            # t604u: the BoE Weekly Report web page is the primary source of its seven series; IADB is the control
            from .weekly_web_gbp import merge_and_control
            web_control = merge_and_control(cfg, iadb_answer.get("weekly", {}), cb_raw, hist_dir, date.fromisoformat(today))
            if web_control["breaches"]:  # t680u: cabecera ilegible o web ≠ IADB → aviso inmediato y error visible
                from .weekly_web_gbp import alert_lines
                from . import notify as NT
                for b in web_control["breaches"]:
                    errors.append("weekly_report_web: %s %s" % (b["code"], b["cause_en"]))
                    print("::error::%s %s" % (b["code"], b["cause_en"]))
                try:
                    NT.send(alert_lines(web_control), tag="gbp_weekly_web")
                except Exception as e:
                    print("::error::GBP weekly web alert not sent: %s" % e)
        blocks["central_bank"] = BG.build_central_bank(cfg, cb_raw, prev.get("central_bank"))
        if web_control is not None:
            from .weekly_web_gbp import annotate
            annotate(blocks["central_bank"], cfg, web_control)
            E.log_event(oplog, "GBP_WEEKLY_WEB", "system", {"reference": web_control["reference"], "note": web_control["fetch_note"],
                                                            "web_dates": web_control["web_dates"], "breaches": len(web_control["breaches"])})
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, cb_raw.get(i, []))
    if "monthly" in lanes or (a.backfill and "weekly" in lanes):
        ids = series_ids(cfg, "fiscal")
        try:
            f_raw = ons.fetch(ids)
        except ProviderError as e:
            errors.append("ons: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "ons_api", "error": str(e)})
            f_raw = {i: [] for i in ids}
        if not a.fixtures:
            f_raw = _merge_hist(hist_dir, f_raw, ids)
        blocks["fiscal"] = BG.build_fiscal(cfg, f_raw, prev.get("fiscal"))
        if cfg.get("t599u") and not refresh_daily:
            from .blocks_gbp_v04 import net_issuance_card
            previous = (prev.get("fiscal") or {}).get("derived", {})
            for key in ("exchequer_residual_weekly", "exchequer_residual_4w", "net_treasury_financing_weekly", "exchequer_residual_provisional"):
                if key in previous:
                    blocks["fiscal"]["derived"][key] = dict(previous[key])
            if "gilt_coupons_private_5d" in previous:
                blocks["fiscal"]["derived"]["gilt_coupons_private_5d"] = dict(previous["gilt_coupons_private_5d"])
            blocks["fiscal"]["derived"]["net_issuance"] = net_issuance_card(cfg, _read_hist(hist_dir, "net_issuance_private_daily"))
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, f_raw.get(i, []))
        ids = series_ids(cfg, "banking")
        bk_raw = _iadb(ids, 10 * 365, 120, "monthly")
        for i in ids:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, bk_raw.get(i, []))
    # ── v0.4 · operation-level sources (daily + weekly lanes): BoE XLSX by operation, DMO D1A/D2.2D, APF, Exchequer residual ──
    if refresh_daily:
        from .funding_gbp import support_days
        ctrf_flows = _gbp_v04(cfg, a, blocks, hist_dir, oplog, errors)
        support = support_days(cb_raw.get("RPWZ4TK", []), ctrf_flows, cfg["t597u"]["events"]["discretionary_operations"])
        blocks["rates"] = BG.build_rates(cfg, r_raw, prev.get("rates"), support)
    if "monthly" in lanes or (a.backfill and "weekly" in lanes):
        blocks["banking"] = BG.build_banking(cfg, bk_raw, blocks.get("rates"), prev.get("banking"))
    from .blocks_gbp_t597u import finalize, price_transmission
    if refresh_daily and blocks.get("banking") and blocks.get("rates"):
        from zoneinfo import ZoneInfo
        curves = _gbp_ois(cfg, a, hist_dir, errors)
        price_transmission(cfg, blocks["banking"], blocks["rates"], curves, datetime.now(ZoneInfo(cfg["timezone_source"])))
    finalize(cfg, blocks, None if a.fixtures else hist_dir)
    from .gbp_t611u import apply as t611u_apply  # t611u §1.2, §2.1–2.4: descriptive labels and states (no vote)
    t611u_apply(cfg, blocks)
    # t17dic (orden de Rumi, 17-dic-2026): subastas de gilts DMO D2.1A por la exportación xls oficial (respaldo: PDF D2.1A).
    from .dmo_auctions_gbp import apply as dmo_auctions_apply
    try:
        dmo_auctions_apply(cfg, blocks, hist_dir, offline=bool(a.fixtures))
    except Exception as e:  # noqa — nunca tumba el refresco; la serie queda como estaba (retenida)
        errors.append("dmo_gilt_auction: %s" % e)
    return blocks


def _gbp_ois(cfg: dict, a, hist_dir: str, errors: List[str]) -> Dict[str, Series]:
    from .providers_gbp import fetch_ois

    spec = cfg["t597u"]["price_transmission"]
    keys = ["ois_2y", "ois_5y"]
    prices = {key: [] for key in keys}
    if not a.fixtures:
        urls = [spec["archive_url"], spec["latest_url"]] if a.backfill else [spec["latest_url"]]
        for url in urls:
            try:
                batch = fetch_ois(url, spec["origin"])
            except Exception as exc:
                errors.append(f"boe_ois: {exc}")
                continue
            for key in keys:
                prices[key].extend(batch[key])
        prices = _merge_hist(hist_dir, prices, keys)
        for key in keys:
            append_history_csv(os.path.join(hist_dir, f"{key}.csv"), key, prices[key])
    return prices


def _gbp_v04(cfg: dict, a, blocks: Dict[str, dict], hist_dir: str, oplog: str, errors: List[str]) -> Series:
    """GBP v0.4 (CAMBIOS G1–G5). Blocks enriched in place; live scores untouched."""
    from .providers import BoeOpsProvider, DmoProvider
    from . import ops_gbp as O
    from . import blocks_gbp_v04 as V4
    raw_dir = os.path.join(ROOT, "logs", "gbp", "raw") if not a.fixtures else None
    boe, dmo = BoeOpsProvider(fixtures_dir=a.fixtures, raw_dir=raw_dir), DmoProvider(fixtures_dir=a.fixtures, raw_dir=raw_dir)
    rows: Dict[str, List[dict]] = {}
    import time as _t
    for kind in ("str", "iltr", "ctrf", "apf_sales", "apf_profile"):
        try:
            rows[kind] = boe.fetch(kind)
        except (ProviderError, Exception) as e:  # never block the lane
            rows[kind] = []
            errors.append("boe_ops[%s]: %s" % (kind, e))
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "boe_ops", "kind": kind, "error": str(e)})
        if not a.fixtures:
            _t.sleep(2.5)
    # t611u §1.1: a BoE workbook that «loses» operations (ends earlier, or fewer rows in the common range) is not published:
    # the archived official rows in history/gbp/_boe_ops_rows/ are used and the series it feeds are held_source_regression.
    from . import source_regression as SR
    for kind, (field, value, held_keys) in BOE_ROWS_GUARD.items():
        rows[kind] = SR.guard_rows(os.path.join(hist_dir, "_boe_ops_rows", "%s.json" % kind), kind, rows.get(kind, []), field, value,
                                   O.BOE_FILES[kind].rsplit("/", 1)[-1], held_keys, "BoE", "BoE")
    # t611u §1.1.5 (t618u): official BoE ILTR results by operation as backup — the workbook rules while complete; a regressed
    # workbook is filled with the archived official results; a shared day is compared with tolerance 0 (warning on mismatch)
    from . import iltr_results_gbp as IR
    iltr_backup = IR.backup(cfg, hist_dir, rows.get("iltr", []), live=not a.fixtures)
    rows["iltr"] = iltr_backup["rows"]
    for msg in iltr_backup["problems"] + iltr_backup["mismatches"]:
        errors.append("boe_iltr_results: %s" % msg)
    if iltr_backup["filled"] or iltr_backup["mismatches"]:
        E.log_event(oplog, "ILTR_BACKUP", "system", {k: iltr_backup[k] for k in ("filled", "mismatches", "last_operation", "latest_due", "up_to_date")})
    if iltr_backup["up_to_date"] and SR.resolve("iltr"):
        E.log_event(oplog, "SOURCE_REGRESSION_RESOLVED", "system", {"name": "iltr", "via": "boe_operation_results", "last_operation": iltr_backup["last_operation"]})
    for kind in ("d1a", "d22d", "d21e"):
        try:
            rows[kind] = dmo.fetch(kind)
        except (ProviderError, Exception) as e:
            rows[kind] = []
            errors.append("dmo[%s]: %s" % (kind, e))
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "dmo_xml", "kind": kind, "error": str(e)})
        if not a.fixtures:
            _t.sleep(2.5)
    if a.fixtures:
        rows["d1c"] = dmo.fetch("d1c")
    else:
        # D1C is an historical seed. The live export is blocked by the DMO challenge.
        d1c_seed = os.path.join(raw_dir, "dmo_d1c.xls")
        rows["d1c"] = O.parse_d1c_xls(open(d1c_seed, "rb").read()) if os.path.exists(d1c_seed) else []
    from datetime import date, timedelta
    today = date.today().isoformat()
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)
    ops = O.repo_series(rows.get("str", []), rows.get("iltr", []), rows.get("ctrf", []), days)
    apf = O.apf_series(rows.get("apf_sales", []), rows.get("apf_profile", []), as_of=today)
    apf["apf_sales_buckets"] = O.apf_sales_buckets(rows.get("apf_sales", []),
                                                cfg["t597u"]["events"]["apf_sales"]["auction_buckets"], today)
    apf_name = O.apf_holdings_by_name(rows.get("apf_profile", []))
    # D1A archive (append-only; gilt issuance = Δ amount in issue between snapshots)
    d1a_path = os.path.join(hist_dir, "dmo_gilts_in_issue.csv")
    arch = O.append_d1a_archive(d1a_path, rows.get("d1a", [])) if (rows.get("d1a") and not a.fixtures) else O.read_d1a_archive(d1a_path)
    if a.fixtures and rows.get("d1a"):
        arch = {r["date"]: {} for r in rows["d1a"][:1]}
        for r in rows["d1a"]:
            v = O._num(r.get("amount_in_issue_m"))
            if v is not None:
                arch[r["date"]][r["isin"]] = v
    red_by_isin = {r["isin"]: r["redemption_date"] for r in rows.get("d1a", []) if r.get("isin")}
    # Retain D1A terms when a gilt disappears from the in-issue register.
    terms_path = os.path.join(hist_dir, "_dmo_gilt_terms.json")
    if not a.fixtures and rows["d1a"]:
        terms = load_json(terms_path) or {}
        fields = ("name", "type", "dividend_dates", "redemption_date", "first_issue_date")
        latest_terms = {r["isin"]: {field: r[field] for field in fields} for r in rows["d1a"] if r.get("isin")}
        rows["gilt_terms"] = terms | latest_terms
        if rows["gilt_terms"] != terms:
            save_json(terms_path, rows["gilt_terms"])
        red_by_isin.update({isin: term["redemption_date"] for isin, term in rows["gilt_terms"].items()})
    apf_by_isin = {r["isin"]: apf_name.get(O._norm_name(r.get("name", "")), 0.0) for r in rows.get("d1a", [])}
    gi = O.issuance_from_archive(arch, red_by_isin, apf_by_isin, {r["isin"]: r.get("first_issue_date", "") for r in rows.get("d1a", []) if r.get("isin")})
    # APF cash events are confirmed separately from D1A's removal of a gilt from the register.
    gi["gilt_redeemed_apf"] = _read_hist(hist_dir, "gilt_redeemed_apf")
    cal = O.gilt_calendar(rows.get("d1a", []), apf_name, as_of=today)
    tb = O.tbill_series(rows.get("d22d", []))
    last_settlement_snapshot = max(arch, default="")
    treasury_days = [d for d in days if d <= last_settlement_snapshot]
    tb["tbill_issued"], tb["tbill_matured"] = O._dense(tb["tbill_issued"], treasury_days), O._dense(tb["tbill_matured"], treasury_days)  # true sessions for 5-day sums
    # coupons paid in the last 60 days: estimated from the current snapshot (amounts barely change between coupon date and today)
    cp_paid = O.coupons_paid_recent(rows.get("d1a", []), apf_name, 60)
    iss = dict(gi)
    iss.update(tb)
    iss["coupons_private_paid"] = cp_paid
    iss["net_issuance_private_daily"] = O.net_issuance_private(gi["gilt_issued_daily"], gi["gilt_redeemed_private"], tb["tbill_issued"], tb["tbill_matured"], treasury_days)
    # Seed before the first D1A archive snapshot (ADJUDICACION_GBP_EMISION.md, "Diseño del seed GBP"): D2.1E issuance by settlement,
    # D1C gross redemptions, rule coupons on the back-solved private outstanding, D2.2D bills (full history). Strictly before the
    # first snapshot; from that date the archive path above rules untouched. Deterministic → re-runs are idempotent on the CSVs.
    first_snap = min(arch) if arch else today
    seed_days = O.business_days(O.SEED_START, (date.fromisoformat(first_snap) - timedelta(days=1)).isoformat())
    name_of = {r["isin"]: r.get("name", "") for r in rows.get("d1a", []) if r.get("isin")}
    snap_by_name = {name_of[i]: (v, red_by_isin.get(i, "")) for i, v in (arch.get(first_snap) or {}).items() if i in name_of}
    seed, seed_stats = O.seed_flows(rows.get("d21e", []), rows.get("d1c", []), (first_snap, snap_by_name), seed_days)
    if seed_days and rows.get("d21e") and rows.get("d1c"):
        tb_raw = O.tbill_series(rows.get("d22d", []))  # undensed full history (tb above is densed to the flow window)
        seed_net = O.net_issuance_private(seed["gilt_issued_daily"], seed["gilt_redeemed_private"], tb_raw["tbill_issued"], tb_raw["tbill_matured"], seed_days)
        for k, s in (("gilt_issued_daily", seed["gilt_issued_daily"]), ("gilt_redeemed_private", seed["gilt_redeemed_private"]), ("coupons_private_paid", seed["coupons_private_paid"]),
                     ("tbill_issued", O._dense(tb_raw["tbill_issued"], seed_days)), ("tbill_matured", O._dense(tb_raw["tbill_matured"], seed_days)), ("net_issuance_private_daily", seed_net)):
            iss[k] = O.splice(s, iss.get(k, []), first_snap)
    E.log_event(oplog, "GBP_SEED", "system", dict(seed_stats, first_snapshot=first_snap, seed_days=len(seed_days),
                                                  seed_last=seed_days[-1] if seed_days else None, tbill_first=(rows.get("d22d") or [{}])[0].get("tender_date")))
    # Exchequer residual from the weekly history CSVs
    def _h(code: str) -> Series:
        p = os.path.join(hist_dir, "%s.csv" % code)
        return clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"]) if os.path.exists(p) else []
    for k in ("str_net_daily", "str_outstanding_ops", "iltr_net_daily", "iltr_outstanding_ops", "repo_net_daily"):
        if not ops.get(k) or all(v == 0 for _, v in ops.get(k, [])):
            hk = _h(k)
            if hk:
                ops[k] = hk
    if not apf.get("apf_sales_daily"):
        hk = _h("apf_sales_daily")
        if hk:
            apf["apf_sales_daily"] = hk
    for k in ("gilt_issued_daily", "gilt_redeemed_private", "coupons_private_paid", "tbill_issued", "tbill_matured", "net_issuance_private_daily"):
        if not iss.get(k) or all(v == 0 for _, v in iss.get(k, [])):
            hk = _h(k)
            if hk:
                iss[k] = hk
    resid = O.exchequer_residual_weekly({"reserves": _h("RPWB56A"), "str": _h("RPWB67A"), "ltr": _h("RPWB69A"), "apf": _h("RPWZ4TM"),
                                         "tfsme": _h("RPWZOQ4"), "wm": _h("RPWB72A"), "notes": _h("RPWB55A")},
                                        fixed_weeks=bool(cfg.get("t599u")))
    cb = blocks.get("central_bank")
    reserves_w: Series = _h("RPWB56A")
    if cb:
        V4.enrich_central_bank(cb, cfg, ops, apf, resid)
        for key in ("iltr_net_daily", "iltr_cover"):  # t611u §1.1.5: the source of each day (boe_xlsx / boe_operation_results)
            item = (cb.get("derived") or {}).get(key)
            if isinstance(item, dict):
                item["day_source"] = IR.day_sources(rows.get("iltr", []), list((item.get("history") or {}).get("dates", [])) + [item.get("date")])
    if blocks.get("fiscal"):
        V4.enrich_fiscal(blocks["fiscal"], cfg, iss, cal, resid, reserves_w)
        from .fiscal_gbp import attach
        archived = (load_json(os.path.join(hist_dir, "_operation_schedules.json")) or {}).get("apf_maturities", [])
        apf_maturities = set(archived) | set(apf["apf_maturity_dates"]) if apf["apf_profile_verified"] else None
        attach(cfg, blocks["fiscal"], rows, arch, iss, reserves_w, _h("IUDBEDR"), today,
               apf_maturities, gi["gilt_redeemed_apf"])
    from .calendar_gbp import event_schedules
    active_schedules = EF.british_operations(rows)
    active_schedules.update(event_schedules(cfg, apf, today))
    for kind in ("str", "iltr"):
        official = cfg["t597u"]["calendar"][kind]
        active_schedules[kind] = {"dates": sorted(set(active_schedules[kind]["dates"]) | set(official)), "verified": True}
    if cb:
        cb["_operation_schedules"] = active_schedules
    for k in ("str_net_daily", "str_outstanding_ops", "iltr_net_daily", "iltr_outstanding_ops", "repo_net_daily"):
        append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ops.get(k, []))
    append_history_csv(os.path.join(hist_dir, "apf_sales_daily.csv"), "apf_sales_daily", apf.get("apf_sales_daily", []))
    for k in ("gilt_issued_daily", "gilt_redeemed_private", "coupons_private_paid", "tbill_issued", "tbill_matured", "net_issuance_private_daily"):
        append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, iss.get(k, []))
    append_history_csv(os.path.join(hist_dir, "exchequer_residual_weekly.csv"), "exchequer_residual_weekly", resid.get("exchequer_residual_weekly", []))
    E.log_event(oplog, "GBP_V04", "system", {"rows": {k: len(v) for k, v in rows.items()}, "d1a_snapshots": len(arch),
                                             "residual_last": resid["exchequer_residual_weekly"][-1] if resid.get("exchequer_residual_weekly") else None})
    return ops["ctrf_net_daily"]


def fetch_aud(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """AUD lanes: daily (A3 ES + F1), weekly (A1 + F2 + A2), monthly (D1 + D3). One GET per table, >= 2 s apart."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    src = cfg["sources"]["rba_tables"]
    raw_dir = os.path.join(ROOT, "logs", "aud", "raw") if not a.fixtures else None
    rba = RbaProvider(src["base_url"], fixtures_dir=a.fixtures, raw_dir=raw_dir)
    lanes = ["weekly", "daily", "monthly"] if a.lane == "all" else [a.lane]
    from datetime import date, timedelta
    def _since(days: int) -> Optional[str]:
        return (date.today() - timedelta(days=days)).isoformat()
    T = src["tables"]
    FIX = {"a3_es": "rba_a3_es.csv"}

    def _ids(block: str, table_key: str) -> List[str]:
        return [s["id"] for s in cfg["blocks"][block]["series"].values() if s.get("id") and s.get("table") == table_key]

    def _tab(table_key: str, ids: List[str], back_days: int, inc_days: int) -> Dict[str, Series]:
        if not ids:
            return {}
        try:
            got = rba.fetch(T[table_key]["file"].replace(".csv", ""), ids, since=_since(back_days if a.backfill else inc_days), fixture_name=FIX.get(table_key))
        except Exception as e:  # noqa (t526u: new tables may be missing in fixtures)
            errors.append("rba[%s]: %s" % (table_key, e))
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "rba_tables", "table": table_key, "error": str(e)})
            got = {i: [] for i in ids}
            rba_missing.update(ids)  # t541u: the table did not arrive in this run → its columns are missing, never 0
        else:
            rba_missing.update(i for i in ids if i not in got)
        if not a.fixtures:
            got = _merge_hist(hist_dir, got, ids)
        return got

    data: Dict[str, Series] = {}
    rba_missing: set = set()
    # t526u: every lane fetches its own tables and completes the rest from history, then rebuilds the four layers (full refresh)
    if "daily" in lanes or "weekly" in lanes:
        data.update(_tab("a3_es", _ids("central_bank", "a3_es"), 3 * 365, 45))
        data.update(_tab("f1", _ids("rates", "f1"), 3 * 365 + 30, 45))
        data.update(_tab("a2", _ids("rates", "a2") + _ids("central_bank", "a2"), 6 * 365, 6 * 365))
    if "weekly" in lanes:
        data.update(_tab("a1", _ids("central_bank", "a1") + _ids("fiscal", "a1"), 6 * 365, 90))
        data.update(_tab("f2", _ids("rates", "f2"), 3 * 365 + 30, 45))
        data.update(_tab("f11", [cfg["desk_exports"]["audusd"]["id"]], 3 * 365, 90))
        data.update(_tab("outright", _ids("central_bank", "outright"), 20 * 365, 20 * 365))
    if "weekly" in lanes or "monthly" in lanes:
        data.update(_tab("a31_summary", _ids("central_bank", "a31_summary"), 8 * 365, 400))
        data.update(_tab("a4", _ids("central_bank", "a4"), 8 * 365, 400))
        if not a.fixtures:
            try:
                from . import providers_aud_mfs as MFS
                from .providers_nzd import _http as _ladder
                got = MFS.fetch(lambda u: _ladder(u, timeout=60, retries=2))
                data.update(_merge_hist(hist_dir, got, list(got)))
            except Exception as e:  # noqa
                errors.append("finance_mfs: %s (using history)" % e)
                E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "finance_mfs", "error": str(e)})
    if "monthly" in lanes or "weekly" in lanes:
        data.update(_tab("d1", _ids("banking", "d1"), 8 * 365, 400))
        data.update(_tab("d3", _ids("banking", "d3"), 8 * 365, 400))
    for i, ser in data.items():
        append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, ser)
    if not a.fixtures:
        allids = [s["id"] for b in cfg["blocks"].values() for s in b["series"].values() if s.get("id")]
        data = _merge_hist(hist_dir, data, [i for i in dict.fromkeys(allids) if i not in data or not data[i]])
    blocks["rates"] = BA.build_rates(cfg, data, prev.get("rates"))
    data["_rba_missing"] = rba_missing
    blocks["central_bank"] = BA.build_central_bank(cfg, data, prev.get("central_bank"))
    data.pop("_rba_missing", None)
    blocks["fiscal"] = BA.build_fiscal(cfg, data, prev.get("fiscal"))
    if str(cfg.get("config_version", "")).startswith("0.4"):
        try:
            _aud_v04(cfg, a, blocks, data, hist_dir, oplog, errors, a.fixtures, raw_dir)
        except Exception as e:  # noqa
            errors.append("aud_v04: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "aud_v04", "error": str(e)})
    # t526u: funding stress with the CAD method + layers A/B, real calendars, phases, banking A by price
    from . import funding_aud as FA
    from . import blocks_aud_t526u as T6
    rsc = cfg["blocks"]["rates"]["series"]
    rr = {k: clean(data.get(rsc[k]["id"], [])) for k in ("overnight_rate", "policy_rate", "es_rate", "overnight_repo_rate")}
    ops = data.pop("_omo_ops", [])
    frows: list = []
    try:
        frows = FA.rows(cfg, rr, ops, clean(data.get("AESAT", [])))
        FA.apply_rates(cfg, blocks["rates"], rr, ops, clean(data.get("AESAT", [])))
    except Exception as e:  # noqa
        errors.append("funding_aud: %s" % e)
    T6.finalize(cfg, blocks, data, hist_dir, frows)
    return blocks


def _aud_v04(cfg: dict, a, blocks: Dict[str, dict], data: dict, hist_dir: str, oplog: str, errors: List[str], fx, raw_dir) -> None:
    """AUD v0.4 (CAMBIOS A1–A6): OMO by operation + unwinds schedule, AOFM issuance by settlement (link discovery on the Data Hub), TB gross calendar."""
    from . import ops_aud as O
    from . import blocks_aud_v04 as V4
    from . import series as S
    from .providers_chf import xlsx_sheets
    from .providers_jpy import _snapshot
    from datetime import date, timedelta
    import time as _time
    today = date.today().isoformat()
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)

    def _get(url: str, binary: bool = False, timeout: int = 120):
        """RBA: plain requests. AOFM (Akamai): the Chrome-impersonating ladder from providers_nzd (curl_cffi → curl → requests), 2 tries, then the
        verified fixture file as fallback — the AOFM files are full histories, so a stale copy is labelled, never invented."""
        if "aofm.gov.au" in url:
            from .providers_nzd import _http as _ladder
            try:
                return _ladder(url, timeout=min(timeout, 60), retries=2, binary=binary)
            except Exception as e:  # noqa
                raise ProviderError("aofm: %s" % e)
        import requests  # type: ignore
        from .providers import UA
        r = requests.get(url, headers=dict(UA, Accept="*/*"), timeout=timeout)
        if r.status_code != 200:
            raise ProviderError("HTTP %s for %s" % (r.status_code, url))
        return r.content if binary else r.content.decode("utf-8-sig", errors="replace")

    # 1 · RBA OMO per operation + unwinds
    ops, unw = [], []
    data["_omo_ops"] = ops
    fx_aud = fx or os.path.join(ROOT, "fixtures", "aud")
    try:
        if fx:
            det = open(os.path.join(fx, "rba_%s.csv" % O.RBA_OMO_DETAILS.replace("-", "_")), encoding="utf-8").read()
            unt = open(os.path.join(fx, "rba_%s.csv" % O.RBA_OMO_UNWINDS.replace("-", "_")), encoding="utf-8").read()
        else:
            try:
                base = cfg["sources"]["rba_tables"]["base_url"].rstrip("/") + "/"
                det = _get(base + O.RBA_OMO_DETAILS + ".csv")
                _snapshot(raw_dir, "rba_%s.csv" % O.RBA_OMO_DETAILS, det)
                _time.sleep(2.0)
                unt = _get(base + O.RBA_OMO_UNWINDS + ".csv")
                _snapshot(raw_dir, "rba_%s.csv" % O.RBA_OMO_UNWINDS, unt)
            except Exception:
                det_p = os.path.join(raw_dir or "", "rba_%s.csv" % O.RBA_OMO_DETAILS)
                unt_p = os.path.join(raw_dir or "", "rba_%s.csv" % O.RBA_OMO_UNWINDS)
                det = open(det_p if os.path.exists(det_p) else os.path.join(fx_aud, "rba_%s.csv" % O.RBA_OMO_DETAILS.replace("-", "_")), encoding="utf-8").read()
                unt = open(unt_p if os.path.exists(unt_p) else os.path.join(fx_aud, "rba_%s.csv" % O.RBA_OMO_UNWINDS.replace("-", "_")), encoding="utf-8").read()
        ops, unw = O.parse_omo_details(det), O.parse_omo_unwinds(unt)
        data["_omo_ops"] = ops  # t526u: funding intervention (additional OMO rounds)
    except Exception as e:  # noqa
        errors.append("rba_omo_v04: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "rba_omo_v04", "error": str(e)})
    omo = O.omo_flows(ops, unw, days) if ops else {}
    omo_cut = omo["omo_cut"][0][0] if omo else today
    recon = O.reconcile_stock(omo.get("omo_stock_full", []), S.clean(data.get("AORROMO", []))) if omo else []
    # 2 · AOFM issuance by settlement (Data Hub link discovery; fixtures = aud_hist XLSX + buyback / face-value CSVs)
    recs: Dict[str, list] = {}
    bb: Dict[str, list] = {}
    lines: list = []
    links_note = "fixtures"
    hist_fx = os.path.join(ROOT, "fixtures", "aud_hist")
    try:
        if fx:
            for k, fn in (("tb", "aofm_treasury_bonds_issuance.xlsx"), ("tn", "aofm_treasury_notes_issuance.xlsx"), ("tib", "aofm_treasury_indexed_bonds_issuance.xlsx")):
                pth = os.path.join(hist_fx, fn)
                if os.path.exists(pth):
                    recs[k] = O.parse_transactions(xlsx_sheets(open(pth, "rb").read())["Transactions"])
            bb = {"tb": O.records_from_csv(os.path.join(hist_fx, "aofm_tb_buybacks.csv"), "buyback"), "tib": O.records_from_csv(os.path.join(hist_fx, "aofm_tib_buybacks.csv"), "buyback")}
            lines = O.face_value_from_csv(os.path.join(hist_fx, "aofm_tb_face_value_by_line.csv"))
        else:
            try:
                links = O.discover_links(_get(O.DATA_HUB, timeout=45))
                links_note = "resolved on the Data Hub: " + ", ".join("%s=%s" % (k, v.rsplit("/", 2)[-2]) for k, v in links.items())
            except Exception as e:  # noqa
                links = {k: v[1] for k, v in O.AOFM_FILES.items()}
                links_note = "Data Hub unreachable (%s): fallback URLs verified 2026-09-10" % e
            fallback_used = []
            aofm_down = [False]  # after one failed download the site is treated as down for this run (no 12-minute wall of timeouts)

            def _aofm(url, timeout=60):
                if aofm_down[0]:
                    raise ProviderError("aofm skipped: site unreachable earlier in this run")
                try:
                    return _get(url, binary=True, timeout=timeout)
                except Exception:
                    aofm_down[0] = True
                    raise
            for k, key, fn in (("tb", "tb_issuance", "aofm_treasury_bonds_issuance.xlsx"), ("tn", "tn_issuance", "aofm_treasury_notes_issuance.xlsx"), ("tib", "tib_issuance", "aofm_treasury_indexed_bonds_issuance.xlsx")):
                cache = os.path.join(hist_dir, "aofm_%s.xlsx" % key)
                try:
                    blob = _aofm(links[key])
                    _snapshot(raw_dir, "aofm_%s.xlsx" % key, blob)
                    os.makedirs(hist_dir, exist_ok=True)
                    open(cache, "wb").write(blob)  # last good copy for the next timeout
                except Exception as e:  # noqa
                    errors.append("aofm_%s_last_good_copy: %s (using the last good copy)" % (key, e))
                    src_path = cache if os.path.exists(cache) else os.path.join(hist_fx, fn)
                    blob = open(src_path, "rb").read()
                    fallback_used.append("%s←%s" % (key, "history" if src_path == cache else "fixture 2026-09-10"))
                recs[k] = O.parse_transactions(xlsx_sheets(blob)["Transactions"])
                _time.sleep(1.5)
            if fallback_used:
                links_note += " · FALLBACK (AOFM unreachable): " + ", ".join(fallback_used)
            for k, key in (("tb", "tb_buybacks"), ("tib", "tib_buybacks")):
                try:
                    blob = _aofm(links[key])
                    _snapshot(raw_dir, "aofm_%s.xlsx" % key, blob)
                    bb[k] = O.parse_transactions(xlsx_sheets(blob)["Transactions"])
                    for r in bb[k]:
                        r["method"] = r.get("tender number / buyback method", "")
                except Exception as e:  # noqa
                    errors.append("aofm_%s: %s (using the fixture)" % (key, e))
                    bb[k] = O.records_from_csv(os.path.join(hist_fx, "aofm_%s_buybacks.csv" % k), "buyback")
                _time.sleep(1.5)
            try:
                blob = _aofm(links["tb_portfolio"])
                _snapshot(raw_dir, "aofm_tb_portfolio.xlsx", blob)
                lines = O.parse_face_value_sheet(xlsx_sheets(blob)["FaceValue"])
                O_lines_path = os.path.join(hist_dir, "aofm_tb_face_value_by_line.csv")
                with open(O_lines_path, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=["date", "maturity", "coupon", "face"])
                    w.writeheader()
                    for l in lines:
                        w.writerow(l)
            except Exception as e:  # noqa
                errors.append("aofm_tb_portfolio_last_good_copy: %s (using the last good copy)" % e)
                cache = os.path.join(hist_dir, "aofm_tb_face_value_by_line.csv")
                lines = O.face_value_from_csv(cache if os.path.exists(cache) else os.path.join(hist_fx, "aofm_tb_face_value_by_line.csv"))
    except Exception as e:  # noqa
        errors.append("aofm_v04: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "aofm_v04", "error": str(e)})
    iss = O.issuance_flows(recs, bb, days) if recs else {}
    cal = O.tb_calendar(lines)
    es = S.clean(data.get("AESAT", []))
    es_level = es[-1][1] if es else None
    if blocks.get("central_bank") and omo:
        V4.enrich_central_bank(blocks["central_bank"], cfg, omo, recon, omo_cut)
    if blocks.get("fiscal") and iss:
        V4.enrich_fiscal(blocks["fiscal"], cfg, iss, cal, es_level, links_note)
        spec = (cfg.get("event_freshness") or {}).get("forthcoming")
        if spec:
            upcoming = EF.australian_calendar(spec, hist_dir, date.fromisoformat(today), None if fx else _get)
            schedules = {}
            combined = []
            for kind in ("tb", "tn", "tib"):
                announced = upcoming.get(kind, [])
                records = recs.get(kind, []) + announced
                combined.extend(records)
                schedules[kind + "_held"] = EF.schedule(records, "held", verified=bool(announced))
                schedules[kind + "_settled"] = EF.schedule(records, "settled", verified=bool(announced))
                schedules[kind + "_maturity"] = EF.schedule(recs.get(kind, []), "maturity")
            schedules["all_held"] = EF.schedule(combined, "held", verified=len(upcoming) == 3)
            schedules["all_settled"] = EF.schedule(combined, "settled", verified=len(upcoming) == 3)
            if unw or omo:
                # t686u: omo_matured_daily sale de las operaciones del RBA (fecha + plazo de cada repo, a3-omo-repo-transaction-details), así
                # que su calendario son esas fechas de vencimiento (pasadas y futuras), no el fichero de unwinds: el de unwinds es una
                # proyección que el RBA revisa (días que pasan a 0, importes de 1 m$ sin operación detrás) y el archivo de anuncios
                # guardaba días ya cancelados → la serie salía stale (10-dic-2026 «esperado» sin ningún vencimiento real).
                implied = [d for d, v in (omo.get("omo_matured_daily") or []) if v] + [d for d, v in (omo.get("omo_maturities_implied_ahead") or []) if v]
                if implied:
                    schedules["rba_maturity"] = dict(EF.schedule([{"date": d} for d in implied], "date"), authoritative=True)
                elif unw:
                    schedules["rba_maturity"] = EF.schedule([{"date": d} for d, amount in unw if amount], "date")
            blocks["fiscal"]["_operation_schedules"] = schedules
        # ── round 2: RBA A3.1 holdings by line → Treasury Bond redemptions / coupons NET ──
        try:
            from . import ops_aud_holdings as H
            if fx:
                a31 = open(os.path.join(hist_fx, "rba_a3.1_ags_bonds.csv"), encoding="utf-8").read()
            else:
                try:
                    a31 = _get(cfg["sources"]["rba_tables"]["base_url"].rstrip("/") + "/a3.1-ags---bonds.csv")
                    _snapshot(raw_dir, "rba_a3.1_ags_bonds.csv", a31)
                    with open(os.path.join(hist_dir, "rba_a3.1_ags_bonds.csv"), "w", encoding="utf-8") as f:
                        f.write(a31)
                except Exception:
                    cache_a31 = os.path.join(hist_dir, "rba_a3.1_ags_bonds.csv")
                    a31 = open(cache_a31 if os.path.exists(cache_a31) else os.path.join(hist_fx, "rba_a3.1_ags_bonds.csv"), encoding="utf-8").read()
            rba_rows = H.parse_a31_csv(a31)
            netcal = H.net_tb_calendar(lines, rba_rows)
            nethist = H.net_daily_history(lines, rba_rows, days)
            V4.enrich_fiscal_net(blocks["fiscal"], cfg, iss, netcal, nethist, es_level, blocks.get("central_bank"))
            for k in ("net_issuance_private_v2_daily", "tb_redemptions_net_daily", "tb_coupons_net_daily"):
                if nethist.get(k):
                    append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, [(d, v) for d, v in nethist[k] if v is not None])
            ha = netcal.get("tb_holdings_asof", [])
            E.log_event(oplog, "AUD_HOLDINGS", "system", {"a31_rows": len(rba_rows), "rba_asof": ha[-1][0] if ha else None, "unmatched": netcal.get("_unmatched", []),
                                                          "rba_share": (netcal.get("tb_rba_share") or [(None, None)])[-1][1]})
        except Exception as e:  # noqa
            errors.append("rba_a31: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "rba_a31", "error": str(e)})
    if blocks.get("rates") and iss:
        V4.enrich_rates(blocks["rates"], cfg, iss.get("tn_wa_yield", []))
    for k, ser in (("omo_net_daily", omo.get("omo_net_daily", []) if omo else []), ("omo_stock_daily", omo.get("omo_stock_daily", []) if omo else []),
                   ("net_issuance_private_daily", iss.get("net_issuance_private_daily", []) if iss else []), ("tn_stock_daily", iss.get("tn_stock_daily", []) if iss else [])):
        if ser:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
    E.log_event(oplog, "AUD_V04", "system", {"omo_ops": len(ops), "omo_cut": omo_cut, "unwind_days": len(unw), "tenders": {k: len(v) for k, v in recs.items()},
                                             "buybacks": {k: len(v) for k, v in bb.items()}, "tb_lines": len({l["maturity"] for l in lines if l.get("date") == max((x["date"] for x in lines), default="")}), "links": links_note[:200]})


def fetch_jpy(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """JPY lanes: daily (jd XLSX T-1 + TONA API + fcall snapshot + MoF yields + JSDA TRR), daily_provisional (jx/jp), ten_day (BoJ Accounts),
    weekly (auction results XLS + ITS snapshot), monthly (MD13/MD02/MD01/MD06/MD08 + MoF receipts). One request per source, >= 1 s apart."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    src = cfg["sources"]
    fx = a.fixtures
    raw_dir = os.path.join(ROOT, "logs", "jpy", "raw") if not fx else None
    lanes = ["daily", "daily_provisional", "ten_day", "weekly", "monthly"] if a.lane == "all" else [a.lane]
    from datetime import date, timedelta
    today = date.today()

    def _err(tag: str, e: Exception) -> None:
        errors.append("%s: %s" % (tag, e))
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": tag, "error": str(e)})

    def _ym(days_back: int) -> str:
        d = today - timedelta(days=days_back)
        return "%04d%02d" % (d.year, d.month)

    data: Dict[str, Series] = {}
    # ── corridor (event) ──
    try:
        data.update(PJ.BojPolicyRateProvider(src["boj_policy_rates_csv"]["url"], fixtures_dir=fx, raw_dir=raw_dir).fetch())
        funding = cfg["t581u"]["funding"]
        step = funding["era_start"]["value"], funding["cdf_intro"]["value"]
        for key in ("policy_rate", "ioer"):
            data[key] = clean(data.get(key, []) + [step])
    except Exception as e:  # noqa
        _err("boj_policy_rates_csv", e)
    # ── daily XLSX (final) ──
    if "daily" in lanes or "daily_provisional" in lanes:
        back = 400 if a.backfill else 12
        dates = [(today - timedelta(days=i)).isoformat() for i in range(back, 0, -1) if (today - timedelta(days=i)).weekday() < 5]
        prov = PJ.BojDailyCabProvider(src["boj_daily_cab"]["url_final"].split("jd/")[0], fixtures_dir=fx, raw_dir=raw_dir)
        got, errs, hashes = prov.fetch(dates, "jd")
        for x in errs:
            _err("boj_daily_cab", Exception(x))
        if not fx:
            got = _merge_hist(hist_dir, got, sorted(set(list(got) + [k for k, _ in PJ.BojDailyCabProvider.ITEMS])))
        data.update(got)
        if hashes:
            E.log_event(oplog, "STRUCTURE_HASH", "system", {"jd_latest": max(hashes), "hash": hashes[max(hashes)]})
    if "daily" in lanes:
        api = PJ.BojApiProvider(src["boj_api"]["base"], fixtures_dir=fx, raw_dir=raw_dir)
        try:
            first = _ym(70)
            archive = os.path.join(hist_dir, "STRDCLUCON.csv")
            if a.backfill:
                first = cfg["t581u"]["funding"]["validation_from"]["value"][:7].replace("-", "")
            elif not fx:
                first_row = None
                if os.path.exists(archive):
                    with open(archive, encoding="utf-8") as stream:
                        reader = csv.reader(stream)
                        next(reader, None)
                        first_row = next(reader, None)
                era = cfg["t581u"]["funding"]["era_start"]["value"]
                if not first_row or first_row[0] > era:
                    first = era[:7].replace("-", "")
            got = api.fetch("FM01", ["STRDCLUCON", "STRDCLUCONH", "STRDCLUCONL", "STRDCLUCV"], first, _ym(0))
            try:  # t586u: the final of the previous business day comes from the live «Final results» list
                api_last = max((d for d, v in got.get("STRDCLUCON", []) if v is not None), default=None)
                fin, fin_errs = PJ.BojTonaFinalProvider(src["boj_call_market"]["index"], fixtures_dir=fx, raw_dir=raw_dir).fetch(api_last)
                for x in fin_errs:
                    _err("boj_tona_final", Exception(x))
                for code, points in fin.items():
                    have = {d for d, v in got.get(code, []) if v is not None}
                    got[code] = sorted([p for p in got.get(code, []) if p[1] is not None] + [p for p in points if p[0] not in have])
            except Exception as e:  # noqa
                _err("boj_tona_final", e)
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            if not fx:
                import datetime as _dtm
                from zoneinfo import ZoneInfo as _ZI
                data["_tona_final_now"] = _dtm.datetime.now(_ZI("Asia/Tokyo")).isoformat(timespec="minutes")
        except Exception as e:  # noqa
            _err("boj_api[FM01]", e)
        try:
            got, errs = PJ.BojCallMarketProvider(fixtures_dir=fx, raw_dir=raw_dir).fetch_fcall()
            for x in errs:
                _err("boj_call_market", Exception(x))
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("boj_call_market", e)
        try:
            y = PJ.MofYieldsProvider(src["mof_jgb_yields"]["url_current_month"], src["mof_jgb_yields"]["url_history"], fixtures_dir=fx, raw_dir=raw_dir).fetch(history=a.backfill, since="2023-01-01")
            data.update(_merge_hist(hist_dir, y, list(y)) if not fx else y)
        except Exception as e:  # noqa
            _err("mof_jgb_yields", e)
        try:
            t = PJ.JsdaRepoProvider(src["jsda_tokyo_repo_rate"]["url_daily"], src["jsda_tokyo_repo_rate"]["url_history"], fixtures_dir=fx, raw_dir=raw_dir).fetch(history=a.backfill, since="2023-01-01")
            t = {"trr_%s" % k: v for k, v in t.items()}
            data.update(_merge_hist(hist_dir, t, list(t)) if not fx else t)
        except Exception as e:  # noqa
            _err("jsda_tokyo_repo_rate", e)
    # ── ten-day: BoJ Accounts ──
    if "ten_day" in lanes or "daily" in lanes:
        try:
            since = (today - timedelta(days=700 if a.backfill else 45)).isoformat()
            got, errs = PJ.BojAccountsProvider(src["boj_accounts"]["url"].split("{YYYY}")[0], fixtures_dir=fx, raw_dir=raw_dir).fetch(PJ.BojAccountsProvider.candidate_dates(since, today.isoformat()))
            for x in errs:
                _err("boj_accounts", Exception(x))
            got = {"ac_%s" % k: v for k, v in got.items() if k != "current_deposits"}
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("boj_accounts", e)
    # ── weekly: auctions + ITS snapshot ──
    if "weekly" in lanes or "daily" in lanes:
        xls_last = None
        try:
            au = PJ.MofAuctionProvider(src["mof_auction_results"]["url_jgb"], fixtures_dir=fx, raw_dir=raw_dir).fetch(since="2022-01-01")
            if au:
                xls_last = max((series[-1][0] for key, series in au.items() if key.startswith("btc_") and series), default=None)
            data.update(_merge_hist(hist_dir, au, list(au)) if not fx else au)
        except Exception as e:  # noqa
            _err("mof_auction_results", e)
        # HTML calendar + per-auction result pages: covers the ~2-month lag of the XLS and adds the TAIL (yield at lowest accepted − average)
        try:
            archive = os.path.join(hist_dir, "mof_auction_results_jgbs.xls")
            if not xls_last and os.path.exists(archive):
                from .ops_jpy import parse_mof_jgb_xls
                xls_last = max(r["auction"] for r in parse_mof_jgb_xls(archive))
            since = xls_last or (today - timedelta(days=90)).isoformat()
            months, d = [], date(int(since[:4]), int(since[5:7]), 1)
            while d <= today.replace(day=1):
                months.append("%02d%02d" % (d.year % 100, d.month))
                d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
            nxt = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
            months.append("%02d%02d" % (nxt.year % 100, nxt.month))  # next month's calendar (404 until published)
            html_p = PJ.MofAuctionHtmlProvider(src["mof_auction_calendar"]["url"].split("{YY}")[0], fixtures_dir=fx, raw_dir=raw_dir)
            got, cal, errs = html_p.fetch(months, since=since, today=today.isoformat())
            for x in errs:
                _err("mof_auction_html", Exception(x))
            if not fx:
                got = _merge_hist(hist_dir, got, list(got))
            data.update(got)
            data["_auction_calendar_errors"] = errs
            if cal:
                cached = load_json(os.path.join(hist_dir, "_auction_calendar.json")) or []
                cached = {(r["date"], r["issue"]): r for r in cached if isinstance(r, dict)}
                for row in cal:
                    key = row["date"], row["issue"]
                    saved = cached.get(key, {})
                    if not row.get("settlements") and saved.get("settlements") and row.get("result_href") == saved.get("result_href"):
                        row.update(settlements=saved["settlements"], settlement_date=saved["settlement_date"])
                    cached[key] = row
                from .ops_jpy import dedupe_calendar  # t670u
                cal = dedupe_calendar(sorted(cached.values(), key=lambda row: (row["date"], row["issue"])))
                data["_auction_calendar"] = cal  # type: ignore  (list of dicts; not a Series — excluded from history CSVs)
                if not fx:  # side archive so the lanes that do not fetch the calendar (provisional, ten-day, monthly) keep the entry
                    json.dump(cal, open(os.path.join(hist_dir, "_auction_calendar.json"), "w", encoding="utf-8"))
        except Exception as e:  # noqa
            _err("mof_auction_html", e)
        try:
            its = PJ.MofItsProvider(src["mof_its_weekly"]["url"], fixtures_dir=fx, raw_dir=raw_dir).fetch(include_portfolio=True)
            if its:
                data.update(_merge_hist(hist_dir, its, list(its)) if not fx else its)
            if not fx:  # t614u: the ITS CSV carries every week since 2020 in each download → an empty answer means the series is gone
                SR_missing(hist_dir, its)
        except Exception as e:  # noqa
            _err("mof_its_weekly", e)
            if not fx:
                SR_missing(hist_dir, {})
    if not data.get("_auction_calendar"):
        # 2026-09-11 13:43Z daily_provisional lane: no calendar → auction_calendar "unavailable" → fiscal block "stale" (16/17 wired)
        pc = os.path.join(hist_dir, "_auction_calendar.json")
        if os.path.exists(pc):
            try:
                data["_auction_calendar"] = json.load(open(pc, encoding="utf-8"))  # type: ignore
            except Exception:  # noqa
                pass
    # Si la descarga del calendario falló y el archivo guardado ya cubre ese mes, el corte no retrocede:
    # las liquidaciones guardadas siguen siendo el último dato oficial, con su fecha.
    if data.get("_auction_calendar") and data.get("_auction_calendar_errors"):
        covered = {str(r.get("date") or "")[2:4] + str(r.get("date") or "")[5:7]
                   for r in data["_auction_calendar"] if r.get("date")}
        kept = []
        for msg in data["_auction_calendar_errors"]:
            if isinstance(msg, str) and msg.startswith("calendar "):
                month = msg.split()[1].rstrip(":")
                if month in covered:
                    continue
            kept.append(msg)
        data["_auction_calendar_errors"] = kept
    # ── monthly: API + MoF receipts ──
    if "monthly" in lanes or (a.backfill and "daily" in lanes):
        api = PJ.BojApiProvider(src["boj_api"]["base"], fixtures_dir=fx, raw_dir=raw_dir)
        for db, codes in (("MD13", ["FAAP@01", "FAAPOBAL1", "FAAPOBAL1@", "FAAPOBRDCD5"]), ("MD02", ["MAM1NAM2M2MO", "MAM1NAM3M3MO", "MAM1NAM3M1MO", "MAM1NAM3DMMO"]),
                          ("MD01", ["MABS1AN113", "MABS1AN114", "MABS2AN117"]), ("MD06", ["MASDM@01", "MASDM253", "MASDM254", "MASDM255", "MASDM273", "MASDM26", "MASDM58", "MASDM5F", "MASDM51", "MASDM@03", "MASDM@07", "MABCLE16"]),
                          ("MD08", ["MACAB1013", "MACAB1023", "MACAB1043", "MACAB1053", "MACAB1183", "MACAB1201"]),
                          ("MD09", list(cfg["t581u"]["transaction_stock_codes"].values()))):
            if fx and db == "MD09":
                continue
            try:
                got = api.fetch(db, codes, _ym(3700 if a.backfill else 400), _ym(0))
                data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            except Exception as e:  # noqa
                _err("boj_api[%s]" % db, e)
        try:
            months = []
            d = today
            for i in range(30 if a.backfill else 4):
                months.append("%04d-%02d" % (d.year, d.month))
                d = (d.replace(day=1) - timedelta(days=1))
            got, errs = PJ.MofReceiptsProvider(src["mof_treasury_receipts_payments"]["url"].split("e{YYYYMM}")[0], fixtures_dir=fx, raw_dir=raw_dir).fetch(sorted(months))
            for x in errs:
                _err("mof_treasury_receipts_payments", Exception(x))
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("mof_treasury_receipts_payments", e)
    if not fx:
        from glob import glob
        publications = {}
        for snapshot in sorted(glob(os.path.join(raw_dir, "api_*.json"))):
            response = load_json(snapshot) or {}
            for series in response.get("RESULTSET", []):
                if not series.get("LAST_UPDATE") or not series.get("SERIES_CODE"):
                    continue
                parsed = PJ.BojApiProvider.parse({"RESULTSET": [series]})[series["SERIES_CODE"]]
                if parsed:
                    publications[series["SERIES_CODE"]] = {
                        "reference_date": parsed[-1][0],
                        "published": PJ.BojApiProvider._date("daily", series["LAST_UPDATE"]),
                    }
        account_releases = {}
        for snapshot in sorted(glob(os.path.join(raw_dir, "ac????????.htm"))):
            d = PJ.BojApiProvider._date("daily", os.path.basename(snapshot)[2:10])
            with open(snapshot, encoding="utf-8") as stream:
                published = PJ.BojAccountsProvider.publication_date(stream.read())
            if published:
                account_releases[d] = published
        receipt_releases = {}
        for snapshot in sorted(glob(os.path.join(raw_dir, "e??????.xls"))):
            d = PJ.BojApiProvider._date("monthly", os.path.basename(snapshot)[1:7])
            with open(snapshot, "rb") as stream:
                try:
                    published = PJ.MofReceiptsProvider.publication_date(PJ._xls_rows(stream.read()))
                except ProviderError:
                    continue
            if published:
                receipt_releases[d] = published
        cfg["_jpy_receipt_publications"] = receipt_releases
        cfg["_jpy_account_publications"] = account_releases
        cfg["_jpy_source_publications"] = publications
    # history CSVs
    for i, ser in data.items():
        if ser and not i.startswith("_"):
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, ser)
    # any lane on a live run: every archived series the lane did not fetch comes from history, so the four blocks stay complete
    # (2026-09-11 the Friday weekly lane rebuilt BC/Tesoro without the daily CAB/TONA/MoF series → NO SIGNAL + stale; the old
    # explicit list only covered the monthly/ten-day/weekly keys)
    if not fx:
        for fn in sorted(os.listdir(hist_dir)) if os.path.isdir(hist_dir) else []:
            k = fn[:-4]
            if not fn.endswith(".csv") or k in data or k in {"treasury_proj", "treasury_projection_daily"}:
                continue
            p = os.path.join(hist_dir, fn)
            try:
                ser = clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", "None")])
            except (ValueError, IndexError):
                continue
            if ser:
                data[k] = ser
    blocks["central_bank"] = BJ.build_central_bank(cfg, data, prev.get("central_bank"))
    from datetime import datetime as _dt
    from zoneinfo import ZoneInfo as _Zi
    blocks["fiscal"] = BJ.build_fiscal(cfg, data, prev.get("fiscal"), None if fx else _dt.now(_Zi("Asia/Tokyo")))  # t614u: MoF real calendar (live runs only)
    auction_rows = data.get("_auction_calendar") or []
    from .calendar_jpy import purchase_schedules
    blocks["fiscal"]["_operation_schedules"] = EF.japanese_auctions(auction_rows)
    blocks["fiscal"]["auction_announcements"] = [
        {key: row.get(key) for key in ("date", "issue", "settlement_date", "source_url", "tentative")}
        for row in auction_rows if row["date"] >= today.isoformat() and row.get("source_url")
    ]
    blocks["central_bank"]["_operation_schedules"] = purchase_schedules(cfg)
    if cfg.get("version", "0.3.0") >= "0.4.0":
        try:
            _jpy_v04(cfg, a, blocks, data, hist_dir, oplog, errors, fx, raw_dir)
        except Exception as e:  # noqa
            errors.append("jpy_v04: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "jpy_v04", "error": str(e)})
    blocks["rates"] = BJ.build_rates(cfg, data, prev.get("rates"))
    from . import blocks_jpy_t581u as T
    data["monetary_base_jd_monthly_mean"] = T.monthly_definitive_mean(data.get("mbase", []), today)
    if data["monetary_base_jd_monthly_mean"]:
        append_history_csv(os.path.join(hist_dir, "monetary_base_jd_monthly_mean.csv"),
                           "monetary_base_jd_monthly_mean", data["monetary_base_jd_monthly_mean"])
    blocks["banking"] = BJ.build_banking(cfg, data, blocks["rates"], prev.get("banking"))
    from .flows_jpy import portfolio_block
    from datetime import datetime
    from zoneinfo import ZoneInfo
    blocks["portfolio_flows"] = portfolio_block(cfg, data, datetime.now(ZoneInfo("Asia/Tokyo")))
    if not fx:
        try:
            monthly, quarterly = PJ.MofInterventionProvider.fetch()
            T.official_fx_reference(cfg, blocks["fiscal"], monthly, quarterly)
            append_history_csv(os.path.join(hist_dir, "mof_fx_intervention_quarterly.csv"),
                               "mof_fx_intervention_quarterly", quarterly["series"])
            append_history_csv(os.path.join(hist_dir, "mof_fx_intervention_monthly.csv"),
                               "mof_fx_intervention_monthly", [(monthly["date"], monthly["yen"])])
        except (OSError, ValueError, ProviderError) as e:
            _err("MoF official foreign exchange series", e)
    T.finalize(cfg, blocks, data)
    return blocks


def _jpy_v04(cfg: dict, a, blocks: Dict[str, dict], data: dict, hist_dir: str, oplog: str, errors: List[str], fx, raw_dir) -> None:
    """Enrich JPY with definitive BoJ observations, live previews, operations and MoF settlements."""
    from . import ops_jpy as J
    from . import blocks_jpy_v04 as V4
    from . import series as S
    from .providers import _get as _pget
    from .providers_jpy import _snapshot
    import time as _time
    from datetime import date, timedelta
    import requests  # type: ignore
    src = cfg["sources"]
    today = date.today()
    days = J.business_days((today - timedelta(days=_v04_window_days(a))).isoformat(), today.isoformat())
    hx = os.path.join(ROOT, "fixtures", "jpy_hist")
    base = src["boj_daily_cab"]["url_final"].split("jd/")[0]  # …/juq/d_release/
    ope_base = base.replace("/juq/", "/ope/") + "ope/"
    note: Dict[str, object] = {}

    def _bin(url: str, timeout: int = 60) -> Optional[bytes]:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (mesa-macro)"}, timeout=timeout)
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            if "mof.go.jp" in url and r.status_code >= 500:
                return PJ.mof_ladder(url, timeout=timeout, binary=True)  # runner blocked with 503 while browsers get 200 (2026-09-11)
            raise ProviderError("HTTP %s for %s" % (r.status_code, url))
        return r.content

    # ── definitive daily history and separately dated release previews ──
    d_arch = os.path.join(hist_dir, "boj_daily_v04.csv")
    recs: List[dict] = []
    previews: List[dict] = []
    if fx:
        for fn in ("jd20260909.xlsx", "jx20260910.xlsx", "jp20260911.xlsx"):
            rec = J.parse_daily_file(open(os.path.join(hx, fn), "rb").read(), fn)
            (recs if rec["kind"] == "jd" else previews).append(rec)
        daily_recs = J.final_observations(recs)
    else:
        old = J.read_daily_archive(d_arch)
        have_final = {r["date"] for r in J.final_observations(old)}
        closed = J.holidays(cfg)
        from datetime import datetime
        from zoneinfo import ZoneInfo
        today_jst = datetime.now(ZoneInfo("Asia/Tokyo")).date()
        back = 400 if a.backfill else 15
        want = [d for d in J.business_days((today_jst - timedelta(days=back)).isoformat(),
                                           (today_jst - timedelta(days=1)).isoformat())
                if d not in have_final and d not in closed]
        for d in want:
            fn = "jd%s.xlsx" % d.replace("-", "")
            raw = os.path.join(raw_dir, fn)
            try:
                if os.path.exists(raw):
                    with open(raw, "rb") as stream:
                        blob = stream.read()
                else:
                    blob = _bin("%sjd/%s/%s" % (base, d[:4], fn))
                    _time.sleep(1.0)
                if blob:
                    recs.append(J.parse_daily_file(blob, fn))
            except Exception as e:  # noqa
                errors.append("boj_jd_v04[%s]: %s" % (d, str(e)[:60]))
        # t587u: before 18:00 Tokyo the latest published pair is jx(previous session) + jp(today)
        reference, upcoming = J.preview_days(datetime.now(ZoneInfo("Asia/Tokyo")), cfg)
        for kind, day in (("jx", reference), ("jp", upcoming)):
            fn = "%s%s.xlsx" % (kind, day.strftime("%Y%m%d"))
            try:
                blob = _bin("%s%s/%s" % (base, kind, fn))
                if blob:
                    previews.append(J.parse_daily_file(blob, fn))
            except Exception as e:  # noqa
                errors.append("boj_%s_v04[%s]: %s" % (kind, day, str(e)[:60]))
            _time.sleep(1.0)
        daily_recs = J.merge_daily_archive(d_arch, recs, final_only=True)
        note["daily_new"] = len(recs)
    daily = J.daily_records_to_wide(daily_recs)
    daily["preview"] = {rec["kind"]: rec for rec in previews}
    seed: Dict[str, Series] = {}
    # the long jd capture (fixtures/jpy_hist/boj_daily_jd_hist_wide.csv, 2023-01 → 2025-10, final column only, verified 2026-09-10)
    # seeds the runner too: the current d_release/ tree starts in Oct-2025 and the JPY era starts 2024-07-31, so without it the
    # replay covered 43 % of the era. Only dates the three-column archive does not have; the seed is never written into the archive.
    pth = os.path.join(hx, "boj_daily_jd_hist_wide.csv")
    if os.path.exists(pth):
        with open(pth, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for k in ("treasury", "cab", "jgb_purch", "ops_ex_lsp", "banknotes", "net_change", "reserve_bal", "excess"):
                    v = r.get(k)
                    if v not in (None, ""):
                        seed.setdefault(k, []).append((r["date"], float(v)))
    for k in ("treasury", "cab", "jgb_purch", "ops_ex_lsp", "banknotes", "net_change", "reserve_bal", "excess"):
        have = {d for d, _ in daily["final"].get(k, [])}
        extra = [(d, v) for d, v in S.clean(list(data.get(k, [])) + seed.get(k, [])) if d not in have]
        if extra:
            daily["final"][k] = S.clean(daily["final"].get(k, []) + extra)
    note["daily_files"] = len({r["date"] for r in daily_recs})
    # ── operations by operation ──
    o_arch = os.path.join(hist_dir, "boj_ops_v04.csv")
    ops: List[dict] = []
    if fx:
        for fn in ("ope20260909.xlsx", "ope20260910.xlsx"):
            ops += J.parse_ope_file(open(os.path.join(hx, fn), "rb").read(), fn)
    else:
        old_ops = _read_csv_rows(o_arch)
        have = {r["date"] for r in old_ops}
        pending_results = {r["date"] for r in old_ops
                           if r["kind"] in {"jgb_purch", "pooled", "loans"} and not r.get("allotted")}
        back = 400 if a.backfill else 15
        wanted = set(J.business_days((today - timedelta(days=back)).isoformat(), today.isoformat()))
        want = sorted((wanted - have - J.holidays(cfg)) | pending_results)
        new_ops: List[dict] = []
        refreshed_ops = set()
        for d in want:
            try:
                blob = _bin("%s%s/ope%s.xlsx" % (ope_base, d[:4], d.replace("-", "")))
                if blob:
                    parsed = J.parse_ope_file(blob, "ope%s.xlsx" % d.replace("-", ""))
                    if parsed and (d not in have or any(r["allotted"] is not None for r in parsed)):
                        new_ops += parsed
                        refreshed_ops.add(d)
            except Exception as e:  # noqa
                errors.append("boj_ope[%s]: %s" % (d, str(e)[:60]))
            _time.sleep(1.0)
        ops = _merge_csv_rows(o_arch, [r for r in old_ops if r["date"] not in refreshed_ops], new_ops, ["date", "kind", "instrument_jp", "instrument_en", "offered", "start", "end", "rate", "yield", "bids", "allotted"],
                              key=lambda r: (r["date"], r["instrument_jp"], str(r.get("start")), str(r.get("allotted"))))
        for r in ops:
            for k in ("offered", "rate", "yield", "bids", "allotted"):
                r[k] = float(r[k]) if r.get(k) not in (None, "") else None
        note["ops_new"] = len(new_ops)
    from .funding_jpy import support_days
    data["_funding_support"] = support_days(cfg, daily["final"], ops)
    covered_ops = J.covered_operation_days(ops, J.holidays(cfg))
    opsf = J.ops_flows(ops, {"jgb_purch": S.clean(daily["final"].get("jgb_purch", []))}, covered_ops)
    data["_boj_transactions"] = {
        "jgb_purchases": opsf.get("jgb_purch_settled", []),
        "pooled_loans": S.add_series(opsf.get("pooled_supplied", []), opsf.get("pooled_repaid", [])),
        "banknotes": daily["final"].get("banknotes", []),
    }
    data["_boj_operations"] = ops
    recon = opsf.get("jgb_purch_face_minus_cash", [])
    last_ops = max((r["date"] for r in ops), default=None)
    ops_note = {"last_date": last_ops, "lag_days": (today - date.fromisoformat(last_ops)).days if last_ops else None, "ope_files": len({r["date"] for r in ops}), "daily_files": note["daily_files"]}
    # ── monthly projection ──
    juqp = None
    try:
        if fx:
            juqp = J.parse_juqp(open(os.path.join(hx, "juqp2609.xlsx"), "rb").read())
        else:
            for m in (today, (today.replace(day=1) - timedelta(days=1))):
                blob = _bin("https://www.boj.or.jp/en/statistics/boj/fm/juqp/juqp%s.xlsx" % m.strftime("%y%m"))
                if blob:
                    juqp = J.parse_juqp(blob)
                    _snapshot(raw_dir, "juqp%s.xlsx" % m.strftime("%y%m"), blob)
                    break
                _time.sleep(1.0)
        if not juqp and raw_dir:
            import glob as _glob
            cands = sorted(_glob.glob(os.path.join(raw_dir, "juqp*.xlsx")))
            if cands:
                with open(cands[-1], "rb") as stream:
                    juqp = J.parse_juqp(stream.read())
    except (OSError, ValueError, ProviderError) as e:
        errors.append("boj_juqp: %s" % str(e)[:80])
    # ── mei + MoF XLS → net issuance ──
    ni: Dict[str, Series] = {}
    mei_note: Dict[str, object] = {}
    try:
        if fx:
            mei = J.parse_mei(open(os.path.join(hx, "mei260831.xlsx"), "rb").read(), "mei260831.xlsx")
            jgb = J.parse_mof_jgb_xls(os.path.join(hx, "mof_auction_results_jgbs.xls"))
            tb = J.parse_mof_tbill_xls(os.path.join(hx, "mof_auction_results_tbills.xls"))
        else:
            try:
                idx = _pget(src["boj_jgb_holdings_xlsx"]["index"], as_json=False, timeout=60)
                import re as _re
                m = _re.search(r'href="([^"]*mei\d{6}\.xlsx)"', idx)
                if not m:
                    raise ProviderError("mei link not found on the index page")
                u = m.group(1) if m.group(1).startswith("http") else "https://www.boj.or.jp" + m.group(1)
                blob = _bin(u)
                _snapshot(raw_dir, u.rsplit("/", 1)[-1], blob)
                with open(os.path.join(hist_dir, "mei_latest.xlsx"), "wb") as f:
                    f.write(blob)
                mei = J.parse_mei(blob, u.rsplit("/", 1)[-1])
                _time.sleep(1.0)
                jgb_raw = os.path.join(raw_dir, "Auction_Results_for_JGBs.xls")
                if os.path.exists(jgb_raw) and ("daily" in a.lane or a.lane in ("all", "weekly")):
                    with open(jgb_raw, "rb") as stream:
                        jb = stream.read()
                else:
                    jb = _bin(src["mof_auction_results"]["url_jgb"], timeout=120)
                _time.sleep(1.0)
                tbb = _bin(src["mof_auction_results"]["url_tbills"], timeout=120)
                for nm, b in (("mof_auction_results_jgbs.xls", jb), ("mof_auction_results_tbills.xls", tbb)):
                    if b:
                        with open(os.path.join(hist_dir, nm), "wb") as f:
                            f.write(b)
            except Exception:
                import glob as _glob
                mc = os.path.join(hist_dir, "mei_latest.xlsx")
                if not os.path.exists(mc):
                    raw_meis = sorted(_glob.glob(os.path.join(raw_dir or "", "mei*.xlsx")))
                    mc = raw_meis[-1] if raw_meis else os.path.join(hx, "mei260831.xlsx")
                mei = J.parse_mei(open(mc, "rb").read(), os.path.basename(mc))
                jb_p = os.path.join(hist_dir, "mof_auction_results_jgbs.xls")
                tb_p = os.path.join(hist_dir, "mof_auction_results_tbills.xls")
                jb = open(jb_p, "rb").read() if os.path.exists(jb_p) else None
                tbb = open(tb_p, "rb").read() if os.path.exists(tb_p) else None
            jgb = J.parse_mof_jgb_xls(jb if jb else os.path.join(hx, "mof_auction_results_jgbs.xls"))
            tb = J.parse_mof_tbill_xls(tbb if tbb else os.path.join(hx, "mof_auction_results_tbills.xls"))
        jgb, tb, mof_cut, xls_cut, gaps = J.merge_mof_results(jgb, tb, data.get("_auction_calendar", []), today.isoformat())
        for msg in data.get("_auction_calendar_errors", []):
            if msg.startswith("calendar "):
                month = msg.split()[1].rstrip(":")
                if len(month) == 4 and month.isdigit():
                    first = date(2000 + int(month[:2]), int(month[2:]), 1)
                    if first.isoformat() > xls_cut:
                        mof_cut = min(mof_cut, (first - timedelta(days=1)).isoformat())
        imap = J.issue_map(jgb)
        by_mat = J.mei_to_maturity(mei, imap)
        unm = by_mat.pop("_unmapped", [])
        cl = J.coupon_lines(imap, mei)
        data["_boj_holdings_maturities"] = sorted((day, value) for day, value in by_mat.items() if day > today.isoformat())
        if not fx:
            import glob as _glob
            previous_mei = {}
            holdings_snapshots = {}
            for path in sorted(_glob.glob(os.path.join(raw_dir, "mei*.xlsx"))):
                with open(path, "rb") as stream:
                    snapshot = J.parse_mei(stream.read(), os.path.basename(path))
                if snapshot.get("asof"):
                    previous_mei[snapshot["asof"]] = J.mei_to_maturity(snapshot, imap)
                    holdings_snapshots[snapshot["asof"]] = {
                        "face": sum(row["amount"] for row in snapshot["rows"]),
                        "maturities": previous_mei[snapshot["asof"]],
                        "published": snapshot["published"],
                    }
            data["_boj_holdings_snapshots"] = holdings_snapshots
            maturities = {r["maturity"] for r in jgb if r.get("maturity")}
            for maturity in maturities:
                if maturity <= today.isoformat():
                    eligible = [day for day in previous_mei if day < maturity]
                    if eligible:
                        previous = previous_mei[max(eligible)]
                        if maturity in previous:
                            by_mat[maturity] = previous[maturity]
        closed = J.holidays(cfg)
        ni = J.net_issuance(jgb, tb, by_mat, cl, [d for d in days if d <= mof_cut and d not in closed],
                            today=mof_cut, cash_bills=True, closed=closed)
        ahead = J.net_issuance(jgb, tb, by_mat, cl, [], today=today.isoformat(), cash_bills=True, closed=closed)
        for k in ("jgb_redemptions_net_ahead", "jgb_redemptions_gross_ahead", "tbill_maturities_ahead", "jgb_coupons_net_ahead", "jgb_coupons_gross_ahead"):
            ni[k] = ahead[k]
        mei_note = {"asof": mei.get("asof"), "published": mei.get("published"), "total": round(sum(r["amount"] for r in mei.get("rows", [])), 1),
                    "unmapped": [list(x) for x in unm][:10], "jgb_records": len(jgb), "tbill_records": len(tb), "mof_cut": mof_cut,
                    "mof_lag_days": (today - date.fromisoformat(mof_cut)).days, "xls_cut": xls_cut, "coverage_gaps": gaps}
    except Exception as e:  # noqa
        errors.append("jpy_net_issuance: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "jpy_net_issuance", "error": str(e)})
    cab = S.clean(daily["final"].get("cab", []))
    cab_level = cab[-1][1] if cab else (S.clean(data.get("cab", []))[-1][1] if data.get("cab") else None)
    if blocks.get("fiscal"):
        schedules = blocks["fiscal"]["_operation_schedules"]
        for key in ("issued_jgb", "issued_tbill", "matured_jgb_gross", "matured_jgb_net", "matured_tbill"):
            future = {"matured_jgb_gross": "jgb_redemptions_gross_ahead", "matured_jgb_net": "jgb_redemptions_net_ahead",
                      "matured_tbill": "tbill_maturities_ahead"}.get(key)
            dates = [day for day, _ in ni.get(key, []) + ni.get(future, [])]
            if key.startswith("issued"):
                want_bills = key == "issued_tbill"
                dates.extend(row["settlement_date"] for row in data.get("_auction_calendar", [])
                             if row.get("settlement_date") and ("Treasury Discount Bills" in row["issue"]) == want_bills)
            schedules[key] = {"dates": sorted(set(dates)), "verified": bool(dates)}
        V4.enrich_fiscal(blocks["fiscal"], cfg, daily, ni, juqp, cab_level, mei_note)
    if blocks.get("central_bank"):
        V4.enrich_central_bank(blocks["central_bank"], cfg, daily, opsf, recon, cab_level, ops_note)
    for k, ser in (("treasury_realized_daily", S.clean(daily["final"].get("treasury", []))),
                   ("net_issuance_private_daily", ni.get("net_issuance_private_daily", []))):
        if ser:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
    if not fx:
        # This is derived from the full archived ope ledger, so replace old dense values outside its coverage.
        rows = [{"date": day, "ops_net_daily": value} for day, value in opsf["ops_net_daily"]]
        _merge_csv_rows(os.path.join(hist_dir, "ops_net_daily.csv"), [], rows,
                        ["date", "ops_net_daily"], key=lambda row: row["date"])
    E.log_event(oplog, "JPY_V04", "system", dict(note, ops=ops_note, mei=mei_note, juqp=juqp.get("month") if juqp else None,
                                                  net_issuance_last=ni.get("net_issuance_private_daily", [])[-1] if ni.get("net_issuance_private_daily") else None))


def _read_csv_rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _merge_csv_rows(path: str, old: List[dict], new: List[dict], cols: List[str], key) -> List[dict]:
    seen = {}
    for r in old + new:
        seen[key(r)] = r
    rows = sorted(seen.values(), key=lambda r: (str(r.get("date")), str(r.get(cols[1]))))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in cols})
    return rows

def fetch_chf(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """CHF lanes (SNB data portal, no auth, one request per cube ≥ 1 s apart):
      daily      snbgwdzid (policy/SARON/tier, T-1 10:00 CET) + warehouse NSS Confederation curve (11:00 CET) + zirepo (3-week lag)
      weekly     Monday: snbgwdchfsgw sight deposits + snbgwdmigirow (minimum-reserve sight deposits)
      weekly_thu EFV MMDRC results (Tuesday auction) + bond results (resultate-*.xlsx)
      monthly    snbbipo balance sheet, snbmoba, bamire, snbbillshreg register, gmges.xlsx operations, banks (bakredinausbm, babilpobm), snbmonagg, zikrepro, zimoma
      quarterly  snbfxtr FX transactions
    Every lane rebuilds all four blocks from history CSVs so no card sits unavailable after a partial run."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    src = cfg["sources"]
    fx = a.fixtures
    raw_dir = os.path.join(ROOT, "logs", "chf", "raw") if not fx else None
    lanes = ["daily", "weekly", "weekly_thu", "monthly", "quarterly"] if a.lane == "all" else [a.lane]
    from datetime import date, timedelta
    today = date.today()

    def _err(tag: str, e: Exception) -> None:
        errors.append("%s: %s" % (tag, e))
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": tag, "error": str(e)})

    def _since(days_backfill: int, days_incr: int) -> str:
        return (today - timedelta(days=days_backfill if a.backfill else days_incr)).isoformat()

    data: Dict[str, Series] = {}
    cube = PC.SnbCubeProvider(fixtures_dir=fx, raw_dir=raw_dir)
    efv_records: Dict[str, list] = {}
    ops_rows: list = []
    release_path = os.path.join(hist_dir, "_snb_publication_dates.json")
    releases = (load_json(release_path) or {}) if not fx else {}

    def _cube(tag: str, cube_id: str, dim_sel, since: str, warehouse: bool = False, fixture=None) -> None:
        try:
            got = cube.fetch(cube_id, dim_sel, since, today.isoformat(), warehouse=warehouse, fixture=fixture)
            if not got:
                raise ProviderError("no series returned")
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            if not fx and cube_id in cfg.get("t569u", {}).get("cube_publication_dates", []):
                try:
                    published = cube.publication_date(cube_id, _since(0, 400))
                    if published:
                        for sid, points in got.items():
                            if points:
                                releases[sid] = {"observation": points[-1][0], "published": published}
                except (ProviderError, OSError):
                    pass  # the observation is valid; the precise publication date remains unverified
        except Exception as e:  # noqa
            _err(tag, e)

    # ── daily ──
    if "daily" in lanes:
        # policy/tier parameters are step series: always pull from the last regime change so the fixture and the live run agree
        _cube("snbgwdzid[policy]", "snbgwdzid", "D0(LZ,ENG,ZIGBL,ZIG,ZIABP,FREI)", "2021-01-01" if a.backfill else _since(0, 45), fixture="snbgwdzid_policy")
        _cube("snbgwdzid[saron]", "snbgwdzid", "D0(SARON)", _since(900, 45), fixture="snbgwdzid_saron")
        _cube("nss_curve", src["snb_confed_curve_daily"]["warehouse_cube"], src["snb_confed_curve_daily"]["dimSel"], _since(900, 45), warehouse=True, fixture="nss")
        _cube("zirepo", "zirepo", "D0(H0,H1,H2,H4,H5,H6,H7,H8)", _since(900, 60))
        if cfg.get("t569u"):  # t570u 0.1: fichero vivo del SNB como fuente del día (el cubo snbgwdzid queda como histórico)
            try:
                got = PC.SnbInterestRatesXlsxProvider(src["snb_interest_rates_daily"]["url"], fixtures_dir=fx, raw_dir=raw_dir).fetch()
                data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            except Exception as e:  # noqa
                _err("snb_interest_rates_xlsx", e)
    # ── weekly (Monday) ──
    if "weekly" in lanes or "daily" in lanes:
        _cube("snbgwdchfsgw", "snbgwdchfsgw", "D0(GI,UEB,TG)", _since(2000, 60))
        _cube("snbgwdmigirow", "snbgwdmigirow", "D0(GU)", _since(2000, 60))
    # ── weekly_thu: EFV auctions ──
    if "weekly_thu" in lanes or "weekly" in lanes or "daily" in lanes:
        try:
            efv = PC.EfvAuctionsProvider(src["efv_mmdrc_auctions"]["url"], src["efv_bond_auctions"]["url"], fixtures_dir=fx, raw_dir=raw_dir)
            got, errs = efv.fetch()
            for x in errs:
                _err("efv_auctions", Exception(x))
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            efv_records = efv.records
        except Exception as e:  # noqa
            _err("efv_auctions", e)
    # ── monthly ──
    if "monthly" in lanes or (a.backfill and "daily" in lanes):
        m_since = "2019-01-01" if a.backfill else _since(0, 120)
        _cube("snbbipo", "snbbipo", "D0(GFG,D,FRGSF,GSGSF,GD,T0,N,VB,GBI,US,VRGSF,ES,UT,T1)", m_since)
        _cube("bamire", "bamire", src["snb_min_reserves"]["dimSel"], m_since)
        _cube("bakredinausbm", "bakredinausbm", src["snb_banks_credit"]["dimSel"], m_since)
        _cube("babilpobm", "babilpobm", src["snb_banks_balance_sheet"]["dimSel"], m_since)
        _cube("snbmonagg", "snbmonagg", src["snb_monetary_aggregates"]["dimSel"], m_since)
        _cube("zikrepro", "zikrepro", src["snb_published_rates"]["dimSel"], m_since)
        try:
            got, ops = PC.SnbOpsProvider(src["snb_money_market_operations"]["url"], fixtures_dir=fx, raw_dir=raw_dir).fetch()
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
            ops_rows = ops
        except Exception as e:  # noqa
            _err("snb_money_market_operations", e)
    if fx or not cfg.get("t569u"):
        # SNB Bills register: small list, needed by the daily ladder → every lane
        try:
            rows, pub = PC.SnbBillsRegisterProvider(src["snb_bills_register"]["url"], fixtures_dir=fx, raw_dir=raw_dir).fetch()
            if rows:
                data["_bills_rows"] = rows  # type: ignore  (list of dicts; excluded from history CSVs)
                if pub:
                    E.log_event(oplog, "BILLS_REGISTER", "system", {"publishing_date": pub, "lines": len(rows), "total_m": PC.SnbBillsRegisterProvider.total(rows)})
        except Exception as e:  # noqa
            _err("snb_bills_register", e)
    # ── quarterly ──
    if "quarterly" in lanes or (a.backfill and "daily" in lanes):
        _cube("snbfxtr", "snbfxtr", None, "2015-01-01" if a.backfill else _since(0, 400))
    # history CSVs
    for i, ser in data.items():
        if ser and not i.startswith("_"):
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, ser)
    # any lane on a live run: reload every mapped key from history so all four blocks stay complete
    if not fx:
        need = sorted(set(v for m in (BC.MAP_CB, BC.MAP_FI, BC.MAP_BK, BC.MAP_RT) for v in m.values() if v) |
                      {"zirepo:H0", "snbbipo:UT", "snbbipo:T1", "snbbipo:GFG", "bamire:TB|T", "bamire:TB|GN", "snbmonagg:B|S0", "bills_yield_28d", "ops_swaps_month",
                       "mmdrc_yield", "mmdrc_issued", "bond_yield", "bond_issued", "bond_own_share", "nss:J01M0", "nss:J02M0", "nss:J05M0", "nss:J20M0", "nss:J30M0"})
        for k in need:
            if k not in data:
                p = os.path.join(hist_dir, "%s.csv" % k)
                if os.path.exists(p):
                    data[k] = clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"])
    t569_merged = {}
    if cfg.get("t569u") and not fx:  # t570u 0.1: el histórico de interestRates.xlsx también se recarga en las vías que no lo descargan
        for k in ("snbrates:SNBLZ", "snbrates:Sondersatz", "snbrates:SNBGIRO1", "snbrates:SNBGIRO2", "snbrates:Zinsabschlag", "snbrates:SNBFBF", "snbrates:SARH", "snbrates:R10"):
            p = os.path.join(hist_dir, "%s.csv" % k)
            if k not in data and os.path.exists(p):
                data[k] = clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"])
        from . import blocks_chf_t569u as T9
        t569_merged = T9.merge_daily_file(data)  # en memoria: los CSV del cubo ya están escritos arriba y siguen siendo solo del cubo
    # tier parameters are step series (the portal repeats them daily; fixtures/history keep only the changes) → carry forward onto the SARON grid
    sar = data.get("snbgwdzid:SARON")
    if sar:
        for k in ("snbgwdzid:LZ", "snbgwdzid:ENG", "snbgwdzid:ZIGBL", "snbgwdzid:ZIG", "snbgwdzid:ZIABP", "snbgwdzid:FREI"):
            if data.get(k):
                ev = data[k]
                data[k] = clean(ev + [x for x in BJ._ffill(ev, sar) if x[0] > ev[-1][0]])
    blocks["rates"] = BC.build_rates(cfg, data, prev.get("rates"))
    blocks["central_bank"] = BC.build_central_bank(cfg, data, prev.get("central_bank"),
                                                phase_in_finalize=bool(cfg.get("t569u") and not fx))
    blocks["fiscal"] = BC.build_fiscal(cfg, data, prev.get("fiscal"))
    blocks["banking"] = BC.build_banking(cfg, data, blocks.get("rates"), prev.get("banking"))
    if str(cfg.get("config_version", "")).startswith("0.4"):
        try:
            _chf_v04(cfg, a, blocks, data, ops_rows, efv_records, hist_dir, oplog, errors, fx, src, raw_dir)
        except Exception as e:  # noqa
            _err("chf_v04", e)
    if cfg.get("t569u") and not fx:
        from . import blocks_chf_t569u as T9
        markets = T9.fetch_markets(cfg, raw_dir, _err)
        if releases:
            save_json(release_path, releases)
        if not efv_records.get("mmdrc"):
            saved = os.path.join(raw_dir, "efv_mmdrc.xlsx")
            if os.path.isfile(saved):
                with open(saved, "rb") as stream:
                    efv_records["mmdrc"] = T9.efv_records(stream.read())
        E.log_event(oplog, "CHF_T569U", "system",
                    T9.finalize(cfg, blocks, data, t569_merged, efv_records, markets, today, hist_dir, releases))
    return blocks


def _chf_v04(cfg: dict, a, blocks: Dict[str, dict], data: dict, ops_rows: list, efv_records: dict, hist_dir: str, oplog: str, errors: List[str], fx, src: dict, raw_dir) -> None:
    """CHF v0.4 (CAMBIOS S1–S3): absorption by operation date, Confederation issuance by settlement, coupons/redemptions, weekly proxy v0.4."""
    from . import ops_chf as O
    from . import blocks_chf_v04 as V4
    from . import series as S
    from datetime import date, timedelta
    import json as _json
    today = date.today().isoformat()
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)
    # 1 · SNB operations: the monthly lane fetches gmges; every other lane reads the archive (and fetches once if the archive is empty)
    arch = os.path.join(hist_dir, "snb_ops_rows.csv")
    if not fx and not ops_rows and not os.path.exists(arch):
        try:
            _, ops_rows = PC.SnbOpsProvider(src["snb_money_market_operations"]["url"], fixtures_dir=None, raw_dir=raw_dir).fetch()
        except Exception as e:  # noqa
            errors.append("snb_money_market_operations(v04): %s" % e)
    ops = O.merge_ops_archive(arch, ops_rows) if not fx else ops_rows
    rf = O.repo_flows(ops, days)
    bf = O.bills_flows(ops, days)
    ops_cut = rf["ops_cut"][0][0] if rf.get("ops_cut") else today
    absorption = O.absorption_stock(bf["bills_stock_daily"], rf["repo_ct_stock_daily"])
    es = S.clean(data.get("snbbipo:ES", []))
    vr = S.clean(data.get("snbbipo:VRGSF", []))
    recon_es = O.reconcile_month_end(bf["bills_stock_full"], es)
    recon_vr = O.reconcile_month_end(rf["repo_ct_stock_full"], vr)
    cal_b = O.bills_calendar(data.get("_bills_rows") or [], es[-1][1] if es else None)
    # 2 · Confederation: EFV records (settlement/maturity), bonds outstanding (redemptions, coupons)
    if not efv_records.get("mmdrc"):
        for tag in ("mmdrc", "bonds"):
            raw_x = os.path.join(raw_dir or "", "efv_%s.xlsx" % tag)
            pj = os.path.join(ROOT, "fixtures", "chf_hist", "efv_%s_cells.json" % tag)
            if os.path.exists(raw_x):
                efv_records[tag] = O.efv_records_from_cells(PC.xlsx_sheets(open(raw_x, "rb").read()))
            elif fx and os.path.exists(pj):
                efv_records[tag] = O.efv_records_from_cells(_json.load(open(pj, encoding="utf-8")))
    mm = O.mmdrc_flows(efv_records.get("mmdrc") or [], days)
    bfl = O.bond_flows(efv_records.get("bonds") or [], days)
    out_path = os.path.join(hist_dir, "efv_bonds_outstanding.csv")
    outstanding, asof = ([], None)
    if fx:
        outstanding, asof = O.read_outstanding_csv(os.path.join(fx, "efv_bonds_outstanding.csv"))
    else:
        try:
            blob = PC._http(src.get("efv_bonds_outstanding", {}).get("url", O.OUTSTANDING_URL), binary=True, timeout=120)
            PC._snapshot(raw_dir, "efv_outstanding.xlsx", blob)
            outstanding, asof = O.parse_outstanding_xlsx(blob)
            if outstanding:
                O.write_outstanding_csv(out_path, outstanding, asof)
        except Exception as e:  # noqa
            errors.append("efv_bonds_outstanding: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "efv_bonds_outstanding", "error": str(e)})
        if not outstanding:
            outstanding, asof = O.read_outstanding_csv(out_path)
    cal = O.bond_calendar(outstanding)
    ni = O.net_issuance_private(mm, bfl, cal, days)
    own_avail = round(sum(O._num(r.get("own_available")) or 0.0 for r in outstanding), 1) if outstanding else None
    # 3 · weekly proxy v0.4 on the GI grid
    gi = S.clean(data.get("snbgwdchfsgw:GI", []))
    ops_net = S.merge_series(bf["bills_net_daily"], rf["repo_net_daily"], lambda x, y: round(x + y, 3)) if bf["bills_net_daily"] and rf["repo_net_daily"] else (bf["bills_net_daily"] or rf["repo_net_daily"])
    px = {} if cfg.get("t569u") and not fx else O.intervention_proxy(gi, ops_net, ni, ops_cut)
    gi_level = gi[-1][1] if gi else None
    if not cfg.get("t569u") or fx:
        V4.enrich_central_bank(blocks["central_bank"], cfg, rf, bf, cal_b, absorption, recon_es, recon_vr, px, ops_cut)
    V4.enrich_fiscal(blocks["fiscal"], cfg, mm, bfl, cal, ni, asof, own_avail, gi_level)
    if cfg.get("t569u") and not fx and outstanding and asof:
        outstanding_total = round(sum(row.get("placed_market") or 0 for row in outstanding), 4)
        total_key = "efv_bonds_placed_market"
        total = _merge_hist(hist_dir, {total_key: [(asof, outstanding_total)]}, [total_key])[total_key]
        append_history_csv(os.path.join(hist_dir, total_key + ".csv"), total_key, total)
        blocks["fiscal"]["series"]["bonds_outstanding"] = B.entry(
            "bonds_outstanding", total, "Confederation bonds outstanding (placed with the market)", "monthly",
            cfg["units"]["balance_sheet"], cfg, source_id="EFV:ausstehende-anleihen.xlsx")
    operations = EF.swiss_operations(efv_records, ops)
    if cfg.get("t569u") and not fx:
        for kind, schedule_key in (("bonds", "bond_settlement"), ("mmdrc", "mmdrc_settlement"), ("mmdrc", "mmdrc_maturity")):
            field = "maturity" if schedule_key.endswith("maturity") else "settlement"
            dates = [{"date": O._iso(row.get(field))} for row in efv_records.get(kind, [])]
            operations[schedule_key] = EF.schedule(dates, "date")
        operations["bond_coupons"] = EF.schedule(
            [{"date": d} for d, _ in cal.get("coupons_market_paid", []) + cal.get("coupons_market_ahead", [])], "date")
        blocks["fiscal"]["_issuance_daily"] = ni if efv_records.get("mmdrc") and efv_records.get("bonds") else []
    blocks["fiscal"]["_operation_schedules"] = operations
    for k, ser in (("ops_net_daily", ops_net), ("absorption_stock_daily", absorption), ("net_issuance_private_daily", ni), ("fx_intervention_proxy_v04", px.get("proxy_weekly", []))):
        if ser:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
    E.log_event(oplog, "CHF_V04", "system", {"ops_rows": len(ops), "ops_cut": ops_cut, "mmdrc_records": len(efv_records.get("mmdrc") or []), "bond_records": len(efv_records.get("bonds") or []),
                                             "bonds_outstanding": len(outstanding), "outstanding_asof": asof, "es_recon_months": len(recon_es), "proxy_weeks": len(px.get("proxy_weekly", []))})


def _hist_series(hist_dir: str, key: str) -> List[Tuple[str, float]]:
    """t694u: serie guardada en history/<ccy>/<key>.csv (date,value), sin filas vacías."""
    import csv as _csv
    path = os.path.join(hist_dir, "%s.csv" % key)
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for r in list(_csv.reader(fh))[1:]:
                if len(r) >= 2 and r[0] and r[1].strip() not in ("", "-"):
                    try:
                        out.append((r[0], float(r[1])))
                    except ValueError:
                        pass
    return sorted(out)


def _hist_last_date(hist_dir: str, key: str) -> Optional[str]:
    s = _hist_series(hist_dir, key)
    return s[-1][0] if s else None


def _publish_oplog_copy(oplog: str, data_dir: str) -> None:
    """Publica en data/ una copia traducida del registro del operador. El original en logs/ no se reescribe."""
    import copy
    from . import texts_en as _TE
    obj = load_json(oplog) or {"entries": []}
    published = copy.deepcopy(obj)
    _TE.translate_nzd_notice_obj(published)
    save_json(os.path.join(data_dir, "oplog.json"), published)


def _nzd_b2_from_pipeline(T, data: Dict[str, Series], hist_dir: str, since: str, errors: List[str], oplog: str, fetch_text=None, direct=None, nz_today=None) -> dict:
    """t628u / t686u: B2 del NZD desde el fichero del VPS en g8-macro-pipeline (fuente principal), con la descarga directa de la RBNZ
    como respaldo comparado. Ver ingest/nzd_b2_pipeline.py. Devuelve el informe (también va al oplog)."""
    from . import nzd_b2_pipeline as NB2
    from . import source_regression as SR
    fetch_text = fetch_text or NB2.http_text
    nz_today = nz_today or NB2.auckland_today()
    rep: dict = {}
    got = None
    try:
        got, rep = NB2.read_pipeline(fetch_text, since, nz_today)
    except Exception as e:  # noqa — un control que falla nunca se ignora
        from . import texts_en as _TE
        _why = str(e)[:300]
        _why_en, _ok = _TE.translate_nzd_notice(_why)
        # El campo en español se queda en español; el inglés va al lado para lo publicado.
        rep = {"source": "pipeline", "check_failed": _why, "check_failed_en": _why_en if _ok else _why}
        errors.append("nzd_b2_pipeline: %s" % _why)
        print("::error::NZD B2 (fichero del VPS) no pasa el control t628u: %s" % _why)
    backup = None
    try:
        backup = direct() if direct else T.fetch("B2", "b/b2/hb2-daily-close.xlsx", since)
    except Exception as e:  # noqa — la RBNZ bloquea los centros de datos: el respaldo suele fallar desde el runner
        from . import texts_en as _TE
        _be = str(e)[:200]
        _be_en, _be_ok = _TE.translate_nzd_notice(_be)
        rep["backup_error"] = _be
        rep["backup_error_en"] = _be_en if _be_ok else _be
    if got is not None and backup:
        diffs = NB2.compare(got, backup)
        rep["backup_compared"] = True
        if diffs:
            rep["backup_diffs"] = diffs[:20]
            errors.append("nzd_b2_backup_diff: %d diferencias VPS vs RBNZ directa (manda el VPS): %s" % (len(diffs), "; ".join(diffs[:3])))
            print("::warning::NZD B2: %d diferencias entre el fichero del VPS y la RBNZ directa (manda el VPS)" % len(diffs))
    if got is None and backup:
        got, rep["source"] = backup, "rbnz_direct_backup"
    if got is not None:
        # t694u: OCR / ODR / ORRF después del último dato oficial (OCR del pipeline; ODR = OCR, ORRF = OCR + 50 pb, documentado por la RBNZ)
        try:
            hl = {k: _hist_last_date(hist_dir, k) for k in (NB2.OCR, NB2.ODR, NB2.ORRF)}
            rep["corridor"] = NB2.complete_corridor(got, hl, _hist_series(hist_dir, NB2.OCR), fetch_text, nz_today)
        except Exception as e:  # noqa — sin corredor nuevo se mantiene el último dato oficial (marcado por su fecha)
            from . import texts_en as _TE
            _ce = str(e)[:200]
            _ce_en, _ce_ok = _TE.translate_nzd_notice(_ce)
            rep["corridor_error"] = _ce
            rep["corridor_error_en"] = _ce_en if _ce_ok else _ce
            errors.append("nzd_ocr_corridor: %s" % _ce)
        data.update(_merge_hist(hist_dir, got, list(got)))
    # t614u: lo que el B2 debía traer y no llegó (control fallido o swaps que el VPS no publica) se mantiene con el último dato oficial
    expected = {k: v for k, v in NB2.ENTRIES.items() if not (got or {}).get(k)}
    if expected:
        why_es = rep.get("check_failed") or "el %s no publica la serie" % NB2.PUBLISHER_ES
        from . import texts_en as _TE
        _why_en = rep.get("check_failed_en")
        if not _why_en:
            _why_en, _why_ok = _TE.translate_nzd_notice(rep.get("check_failed") or "")
            if not _why_ok:
                _why_en = None
        _pub_reason = _why_en or (rep.get("check_failed") or "series not published")
        SR.guard_missing(hist_dir, got or {}, expected, NB2.PUBLISHER_ES, "%s (%s)" % (NB2.PUBLISHER_ES, why_es[:160]),
                         "%s (%s)" % (NB2.PUBLISHER_EN, _pub_reason[:160]))
    E.log_event(oplog, "NZD_B2_SOURCE", "system", {k: v for k, v in rep.items() if k != "backup_diffs" and not str(k).endswith("_en")})
    return rep


def fetch_nzd(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """NZD lanes (RBNZ stable XLSX URLs + NZDM HTML/XLSX; one request per file >= 1 s apart):
      daily / daily_retry  B2 (rates, T-1 15:00 NZT) + D12 (settlement cash, ORRF, FX swaps, BLF) + D3 (weekly OMO stock, LSAP sales)
      weekly_tue           NZDM T-bill listing + latest result page (14:35 NZT Tuesday)
      weekly_thu           NZDM bond listing + latest result page + D3 (Thursday OMO)
      weekly_mon           D9 weekly turnover
      monthly              R1, R3, D10, D30, C5, C50, L2 + NZDM XLSX histories + bonds on issue (coupon / maturity calendar)
    Every lane rebuilds all four blocks from history CSVs."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    fx = a.fixtures
    raw_dir = os.path.join(ROOT, "logs", "nzd", "raw") if not fx else None
    lanes = ["daily", "weekly_tue", "weekly_thu", "weekly_mon", "monthly"] if a.lane == "all" else [{"daily_retry": "daily"}.get(a.lane, a.lane)]
    from datetime import date, timedelta
    today = date.today()

    def _err(tag: str, e: Exception) -> None:
        errors.append("%s: %s" % (tag, e))
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": tag, "error": str(e)})

    def _since(days_backfill: int, days_incr: int) -> str:
        return (today - timedelta(days=days_backfill if a.backfill else days_incr)).isoformat()

    data: Dict[str, Series] = {}
    T = PN.RbnzTableProvider(fixtures_dir=fx, raw_dir=raw_dir)

    def _tbl(tag: str, table: str, path: str, since: str) -> None:
        try:
            got = T.fetch(table, path, since)
            if not got:
                raise ProviderError("no series returned")
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err(tag, e)

    d3_rows = None
    if "daily" in lanes or "weekly_thu" in lanes:
        if fx:
            _tbl("rbnz_b2", "B2", "b/b2/hb2-daily-close.xlsx", _since(1000, 45))
        else:
            _nzd_b2_from_pipeline(T, data, hist_dir, _since(1000, 45), errors, oplog)
        try:
            got, blf = PN.RbnzD12Provider(fixtures_dir=fx, raw_dir=raw_dir).fetch_d12(_since(1000, 45))
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("rbnz_d12", e)
        try:
            d3_rows = PN.RbnzD3Provider(fixtures_dir=fx, raw_dir=raw_dir).fetch_d3("2024-01-01")
        except Exception as e:  # noqa
            _err("rbnz_d3", e)
    if "weekly_mon" in lanes or "daily" in lanes:
        _tbl("rbnz_d9", "D9", "d/d9/hd9-weekly.xlsx", _since(1000, 60))
    N = PN.NzdmProvider(fixtures_dir=fx, raw_dir=raw_dir)
    tender_rows: List[dict] = []
    upcoming: List[dict] = []
    nzdm_listings = {}
    for kind, lane in (("tbill", "weekly_tue"), ("bond", "weekly_thu")):
        if lane in lanes or "daily" in lanes:
            try:
                up, comp = N.listing(kind)
                nzdm_listings[kind] = up + comp
                upcoming += [dict(t, kind=kind) for t in up]
                # latest completed tender → HTML result (same day); the XLSX history is the backfill (monthly lane)
                for c in comp[:1 if not a.backfill else 4]:
                    try:
                        res = N.result(kind, c["number"], c.get("url"))
                        for x in res:
                            tender_rows.append({"tender_date": c["tender"], "settlement_date": c["settlement"], "tender_no": c["number"], "kind": kind, "maturity": x.get("maturity"), "coupon": x.get("coupon"),
                                                "offered": x.get("offered"), "accepted": x.get("allocated"), "bid": x.get("bid"), "bids_n": x.get("bids_n"), "success_n": x.get("success_n"),
                                                "coverage": x.get("coverage"), "low_acc": x.get("low_acc"), "high_acc": x.get("high_acc"), "wavg": x.get("wavg"), "source": "html"})
                    except Exception as e_res:  # noqa — if a single new HTML page is blocked (403), keep listing + XLSX history
                        _err("nzdm_%s_result[%s]" % (kind, c.get("number")), e_res)
            except Exception as e:  # noqa
                _err("nzdm_%s" % kind, e)
    need_d10 = not os.path.exists(os.path.join(hist_dir, "D10:govt_cash_influence.csv"))  # t557u: D10:bonds_issued retirada a _retiradas/
    if "monthly" in lanes or (a.backfill and "daily" in lanes) or need_d10:
        m_since = "2019-01-01" if (a.backfill or need_d10) else _since(0, 120)
        if "monthly" in lanes or (a.backfill and "daily" in lanes):
            _tbl("rbnz_r1", "R1", "d-f-r/r1/hr1.xlsx", m_since)
            _tbl("rbnz_r3", "R3", "d-f-r/r3/hr3.xlsx", m_since)
            _tbl("rbnz_d30", "D30", "d/d30/hd30.xlsx", m_since)
            _tbl("rbnz_c5", "C5", "c/c5/hc5.xlsx", m_since)
            _tbl("rbnz_c50", "C50", "c/c50/hc50.xlsx", m_since)
            _tbl("rbnz_l2", "L2", "l-s/l2/hl2.xlsx", m_since)
            if cfg.get("t557u"):  # t557u punto 0.2: referencias B que no tenían dato (rutas verificadas en la página de cada tabla, 2026-12-06)
                _tbl("rbnz_d35", "D35", "d/d35/hd35.xlsx", m_since)
                _tbl("rbnz_l1", "L1", "l-s/l1/hl1.xlsx", m_since)
                _tbl("rbnz_s40", "S40", "l-s/s40/hs40.xlsx", m_since)
                _tbl("rbnz_b21", "B21", "b/b21/hb21.xlsx", m_since)
                _t557u_treasury(hist_dir, raw_dir, _err)
                try:  # t561u punto 1: hueco 2, exportaciones a China (Stats NZ, mensual; Crawl-delay 10 respetado)
                    from . import china_trade_nzd as _CT
                    from datetime import date as _date
                    _CT.update(hist_dir, _date.today(), back=3)
                except Exception as _e:
                    _err("statsnz_omt", _e)
        try:
            got = PN.RbnzD10Provider(fixtures_dir=fx, raw_dir=raw_dir).fetch_d10(m_since)
            data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("rbnz_d10", e)
        if "monthly" in lanes or (a.backfill and "daily" in lanes):
            try:
                links = None if fx else N.data_links()
                for kind in ("tbill", "bond"):
                    for x in N.history(kind, "2019-01-01" if a.backfill else _since(0, 120), links):
                        tender_rows.append(dict(x, kind=kind, source="xlsx"))
                if cfg.get("t557u") and not fx:  # t557u 3.2: sindicaciones y emisión fuera de mercado (NZDM data page; snapshot en logs/nzd/raw)
                    for pat, tag in ((r"syndicat", "nzdm_syndication.xlsx"), (r"non[ -]?market", "nzdm_non_market_issuance.xlsx")):
                        try:
                            href = N.find_data_link(pat)
                            if href:
                                N._get(href, tag, binary=True)
                        except Exception as e_s:  # noqa
                            _err("nzdm_%s" % tag.split(".")[0], e_s)
                data["_bonds_on_issue_all"] = N.bonds_on_issue_all(links)  # type: ignore  # every month-end (v0.4 two-sided bond flows)
                data["_bonds_on_issue"] = PN.latest_month_end(data["_bonds_on_issue_all"])  # type: ignore
            except Exception as e:  # noqa
                _err("nzdm_history", e)
    if getattr(N, "fallbacks", None):
        _err("nzdm_last_good_copy", ProviderError("NZDM blocked (HTTP 403): served from the committed raw snapshots — " + "; ".join(N.fallbacks)))
    # persist tender rows / upcoming / bonds on issue as JSON side files (not Series)
    side = os.path.join(hist_dir, "_side.json")
    prev_side = load_json(side) or {}
    if tender_rows:
        merged = {(r["kind"], r["tender_date"], r.get("maturity")): r for r in prev_side.get("tender_rows", [])}
        for r in tender_rows:
            merged[(r["kind"], r["tender_date"], r.get("maturity"))] = r  # HTML rows (same day) overwrite XLSX rows for the same tender
        tender_rows = sorted(merged.values(), key=lambda r: (r["tender_date"], r["kind"], r.get("maturity") or ""))
    else:
        tender_rows = prev_side.get("tender_rows", [])
    upcoming = upcoming or prev_side.get("upcoming", [])
    bonds_on_issue = data.get("_bonds_on_issue") or prev_side.get("bonds_on_issue", [])
    bonds_on_issue_all = data.get("_bonds_on_issue_all") or prev_side.get("bonds_on_issue_all", [])
    if d3_rows is None:
        d3_rows = prev_side.get("d3_rows")
    if not fx:
        save_json(side, {"tender_rows": tender_rows, "upcoming": upcoming, "bonds_on_issue": bonds_on_issue, "bonds_on_issue_all": bonds_on_issue_all, "d3_rows": d3_rows})
    data["_tender_rows"] = tender_rows  # type: ignore
    data["_upcoming_tenders"] = upcoming  # type: ignore
    data["_bonds_on_issue"] = bonds_on_issue  # type: ignore
    data["_bonds_on_issue_all"] = bonds_on_issue_all  # type: ignore
    # tender series (volume-weighted per tender date)
    for kind in ("tbill", "bond"):
        ts = PN.NzdmProvider.tender_series([r for r in tender_rows if r["kind"] == kind])
        for k, ser in ts.items():
            data["NZDM:%s_%s" % (kind, k)] = ser
    # history CSVs (Series only)
    retired_csv = set(((cfg.get("t557u") or {}).get("retired") or {}).get("history_files") or [])  # t557u: retiradas → history/nzd/_retiradas/
    for i, ser in list(data.items()):
        if ser and not i.startswith("_") and isinstance(ser, list) and ser and isinstance(ser[0], tuple) and "%s.csv" % i not in retired_csv:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, ser)
    if not fx:
        need = sorted(set(v for m in (BN.MAP_CB, BN.MAP_FI, BN.MAP_BK, BN.MAP_RT) for v in m.values() if v) | {"D10:cash_end", "D10:rbnz_transactions", "D10:fx", "D9:BTO.WAF"} |
                      {k for k in os.listdir(hist_dir) if k.startswith("D9:BTO.WAF.N")} )
        for k in need:
            k = k[:-4] if k.endswith(".csv") else k
            if k not in data:
                p = os.path.join(hist_dir, "%s.csv" % k)
                if os.path.exists(p):
                    data[k] = clean([(r[0], float(r[1])) for r in csv.reader(open(p)) if r and r[0] != "date"])
    # OMO stock on the settlement-cash grid (needs D3 rows + D12 dates)
    if d3_rows and data.get("D12:settlement_cash"):
        omo = PN.RbnzD3Provider.omo_series(d3_rows, [d for d, _ in data["D12:settlement_cash"]])
        data.update(omo)
        for i, ser in omo.items():
            if ser:
                append_history_csv(os.path.join(hist_dir, "%s.csv" % i), i, ser)
    blocks["central_bank"] = BN.build_central_bank(cfg, data, prev.get("central_bank"))
    blocks["rates"] = BN.build_rates(cfg, data, prev.get("rates"))
    blocks["fiscal"] = BN.build_fiscal(cfg, data, prev.get("fiscal"), blocks["central_bank"])
    blocks["banking"] = BN.build_banking(cfg, data, blocks.get("rates"), prev.get("banking"))
    try:
        _nzd_v04(cfg, a, blocks, data, d3_rows, hist_dir, oplog, errors, fx, N)
    except Exception as e:  # noqa — never block the lane
        errors.append("nzd_v04: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "nzd_v04", "error": str(e)})
    if cfg.get("t557u") and not fx:  # t557u/t559u: series diarias/semanales, regla A + B, tensión de financiación, retiradas
        from . import blocks_nzd_t557u as N7
        res7 = N7.finalize(cfg, blocks, data, hist_dir, raw_dir, ROOT, data.get("_tender_rows") or [], data.get("_upcoming_tenders") or [])
        for k, ser in (res7.pop("history", None) or {}).items():
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
        E.log_event(oplog, "NZD_T557U", "system", res7)
    blocks["fiscal"]["_operation_schedules"] = EF.new_zealand_tenders(tender_rows, nzdm_listings, bonds_on_issue_all)
    return blocks


def _t557u_treasury(hist_dir: str, raw_dir: Optional[str], _err) -> None:
    """The Treasury, estados financieros mensuales de la Corona: «Core Crown residual cash» acumulado del año fiscal (referencia B)."""
    from . import ops_nzd_t557u as O7
    from .providers_nzd import _http
    try:
        html = _http(O7.TREASURY_FSG_PAGE, timeout=60)
        links = O7.treasury_statement_links(html)
        p = os.path.join(hist_dir, "TSY:core_crown_residual_cash_ytd.csv")
        have = {r[0] for r in csv.reader(open(p)) if r} if os.path.exists(p) else set()
        got = []
        for end, url in links[-3:]:
            if end in have:
                continue
            x = O7.treasury_xlsx_link(_http(url, timeout=60))
            if not x:
                continue
            blob = _http(x, timeout=120, binary=True)
            tmp = os.path.join(raw_dir or "/tmp", "treasury_ifs_%s.xlsx" % end[:7])
            open(tmp, "wb").write(blob)
            v = O7.parse_residual_cash_xlsx(tmp)
            if v is not None:
                got.append((end, v))
        if got:
            append_history_csv(p, "core_crown_residual_cash_ytd", got)
    except Exception as e:  # noqa
        _err("treasury_residual_cash", e)


def _nzd_v04(cfg: dict, a, blocks: Dict[str, dict], data: dict, d3_rows, hist_dir: str, oplog: str, errors: List[str], fx, N) -> None:
    """NZD v0.4 (CAMBIOS N1–N6): tenders by settlement, bond calendar, OMO per operation, D10 / OIA reconciliations, ECP."""
    from . import ops_nzd as O
    from . import blocks_nzd_v04 as V4
    from . import series as S
    from datetime import date, timedelta
    today = date.today().isoformat()
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)
    tf = O.tender_flows(data.get("_tender_rows") or [], data.get("_upcoming_tenders") or [])
    cal = O.bond_calendar(data.get("_bonds_on_issue") or [])
    # two-sided over the window: market-held redemptions + coupons from every month-end of the register (not only the latest one),
    # v2: net of the RBNZ LSAP holding by line (D3 purchases − sales) and of the NZDM repurchases of each line (D3; injections when settled)
    snaps = data.get("_bonds_on_issue_all") or data.get("_bonds_on_issue") or []
    lsap = O.lsap_holdings_by_line((d3_rows or {}).get("lsap_purchases") or [], (d3_rows or {}).get("lsap") or [], snaps)
    bf = O.bond_flows_history(snaps, days, lsap, (d3_rows or {}).get("repurchases") or [])
    cal["coupons_market_paid"], cal["bond_redeemed_market"] = bf["coupons_market_paid"], bf["bond_redeemed_market"]
    ni = O.net_issuance_private(tf["tender_settled"], tf["bill_matured"], bf["coupons_market_paid"], days, bf["bond_redeemed_market"], bf["bond_repurchased_market"])
    recon_red = O.reconcile_redemptions_d10(bf["bond_redeemed_market"], S.clean(data.get("D10:bond_maturities", [])), bf["bond_repurchased_market"])
    tf["tender_settled"], tf["bill_matured"] = O._dense(tf["tender_settled"], days), O._dense(tf["bill_matured"], days)  # true sessions for 5-day sums
    omo = O.omo_flows((d3_rows or {}).get("rr") or [], days)
    # daily residual proxy recomputed on the full history (the block keeps only a window)
    sc = S.clean(data.get("D12:settlement_cash", []))
    omo_out = S.clean(data.get("D3:rr_omo_outstanding", []))
    res = S.diff_series(sc, 1)
    for comp in (S.diff_series(omo_out, 1), S.diff_series(S.clean(data.get("D12:fx_swaps", [])), 1), S.diff_series(S.clean(data.get("D12:overnight_reverse_repo", [])), 1)):
        res = S.merge_series(res, comp, lambda x, y: round(x - y, 1))
    res = S.clean(res)
    gci = S.clean(data.get("D10:govt_cash_influence", []))
    recon_d10 = O.reconcile_monthly(res, gci)
    # OIA daily CSA: fetched once into history/nzd/csa_daily_oia.csv (the Treasury does not update the release)
    oia_path = os.path.join(hist_dir, "csa_daily_oia.csv")
    csa = O.read_csv_series(oia_path)
    if fx:
        csa = O.read_csv_series(os.path.join(fx, "csa_daily_oia.csv"))
    elif not csa:
        try:
            from .providers_nzd import _http
            csa = O.parse_oia_csa_xlsx(_http(O.OIA_CSA_URL, timeout=180, binary=True))
            append_history_csv(oia_path, "csa_daily_oia", csa)
        except Exception as e:  # noqa
            errors.append("oia_csa: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "oia_csa", "error": str(e)})
    recon_oia = O.reconcile_monthly(res, O.monthly_sum(O.csa_flow_from_balance(csa))) if csa else {}
    # ECP on issue (monthly xlsx on the NZDM data page)
    ecp: List = []
    try:
        if fx:
            ecp = O.read_csv_series(os.path.join(fx, "nzdm_ecp_on_issue.csv"))
        else:
            links = N.data_links_all() if hasattr(N, "data_links_all") else {}
            if links.get("ecp"):
                ecp = O.parse_ecp_xlsx(N._get(links["ecp"], "nzdm_ecp.xlsx", binary=True))
    except Exception as e:  # noqa
        errors.append("nzdm_ecp: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "nzdm_ecp", "error": str(e)})
    sc_level = sc[-1][1] if sc else 0.0
    V4.enrich_central_bank(blocks["central_bank"], cfg, omo, recon_d10, recon_oia, csa)
    V4.enrich_fiscal(blocks["fiscal"], cfg, tf, cal, ni, ecp, res, sc_level)
    for k, ser in (("net_issuance_private_daily", ni), ("omo_net_daily", omo.get("omo_net_daily", [])), ("residual_flow_daily", res), ("ecp_on_issue", ecp),
                   ("bond_redeemed_market", bf["bond_redeemed_market"]), ("coupons_market_paid", bf["coupons_market_paid"]), ("bond_repurchases_market", bf["bond_repurchased_market"])):
        if ser:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
    E.log_event(oplog, "NZD_V04", "system", {"tenders": len(data.get("_tender_rows") or []), "omo_ops": len((d3_rows or {}).get("rr") or []), "csa_days": len(csa),
                                             "bond_flows_two_sided_from": bf.get("two_sided_from"), "bond_month_ends": len({b.get("month_end") for b in data.get("_bonds_on_issue_all") or []}),
                                             "lsap_lines": len(lsap["holdings"]), "lsap_unmapped": lsap["unmapped"],
                                             "redemptions_vs_d10": [(r["month"], r["d10"], r["redeemed"], r["pct"]) for r in recon_red],
                                             "d10_recon_months": len(recon_d10.get("error", [])), "oia_recon_months": len(recon_oia.get("error", [])) if recon_oia else 0})


def fetch_usd(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """USD lanes (FRED keyless CSV + Fiscal Data API; one request per series >= 0.6 s apart):
      daily / daily_retry  DTS (cash, transactions, debt; T-1) + SOFR/IORB/RRP + H.15 (DFF, DTB3, DGS2, DGS10)
      weekly_thu           H.4.1 (WALCL, TREAST, WSHOMCB, WLCFLPCL, WTREGEN, WRESBAL, WMTSECL1) — Thursday 16:30 ET
      weekly               H.8 (TOTBKCR, TOTLL, TOTCI, DPSACBW027SBOG, H8B3094NCBA) — Friday 16:15 ET
      monthly              BUSLOANS (monthly C&I, legacy id) + everything (revalidation)
    Every lane rebuilds all four blocks from history CSVs (weekly series merged from history on daily lanes)."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    fx = a.fixtures
    raw_dir = os.path.join(ROOT, "logs", "usd", "raw") if not fx else None
    lanes = ["daily", "weekly_thu", "weekly", "monthly"] if a.lane == "all" else [{"daily_retry": "daily"}.get(a.lane, a.lane)]
    from datetime import date, timedelta
    today = date.today()

    def _err(tag: str, e: Exception) -> None:
        errors.append("%s: %s" % (tag, e))
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": tag, "error": str(e)})

    def _since(days_backfill: int, days_incr: int) -> str:
        return (today - timedelta(days=days_backfill if a.backfill else days_incr)).isoformat()

    def _ids(block: str, freq_prefix: Optional[str] = None, only: Optional[List[str]] = None) -> List[str]:
        out = []
        for s in cfg["blocks"][block]["series"].values():
            if not s.get("id"):
                continue
            if freq_prefix and not s.get("freq", "").startswith(freq_prefix):
                continue
            if only is not None and s["id"] not in only:
                continue
            out.append(s["id"])
        return out

    fred = PU.FredProvider(fixtures_dir=fx, raw_dir=raw_dir)
    data: Dict[str, Series] = {}

    def _fred(tag: str, ids: List[str], since: str) -> None:
        if not ids:
            return
        try:
            got = fred.fetch(ids, since)
            data.update(_merge_hist(hist_dir, got, ids) if not fx else got)
        except Exception as e:  # noqa
            _err(tag, e)

    H41 = ["WALCL", "TREAST", "WSHOMCB", "WLCFLPCL", "WTREGEN", "WRESBAL", "WMTSECL1"]
    H41 = H41 + ["WDTGAL"]  # TGA nivel del miércoles para la liquidez neta (orden de Sander vía Rumi, 16-dic-2026)
    H41 = H41 + ["WRBWFRBL", "WLFN", "WLRRAFOIAL"]  # lote 2: niveles del miércoles para /mesa/: reservas, billetes y repo oficial extranjero (WRESBAL es la MEDIA semanal; sigue en el voto y en el ranking)
    H8 = ["TOTBKCR", "TOTLL", "TOTCI", "DPSACBW027SBOG", "H8B3094NCBA"]
    if "daily" in lanes:
        _fred("fred_daily", ["RRPONTTLD"] + _ids("rates"), _since(4 * 365, 60))
    if "weekly_thu" in lanes:
        _fred("fred_h41", H41, _since(4 * 365, 120))
    if "weekly" in lanes:
        _fred("fred_h8", H8, _since(4 * 365, 120))
    if "monthly" in lanes:
        _fred("fred_monthly", ["BUSLOANS"], _since(6 * 365, 400))
    # DTS
    fd = PU.FiscalDataProvider(fixtures_dir=fx, raw_dir=raw_dir)
    if "daily" in lanes:
        since = _since(460, 120)
        fb = cfg["blocks"]["fiscal"]
        try:
            data.update(fd.cash_series(fd.cash(since)))
            data.update(fd.tx_series(fd.tx(since), fb["dts_items"]["deposits"], fb["dts_items"]["withdrawals"]))
            data.update(fd.debt_series(fd.debt(since)))
            if fd.truncated:
                _err("fiscaldata_truncated", ProviderError("; ".join(fd.truncated)))
        except Exception as e:  # noqa
            _err("fiscaldata", e)
        if not fx:
            dts_ids = [k for k in data if k.startswith("DTS:")]
            data = _merge_hist_named(hist_dir, data, dts_ids)
    for i, ser in data.items():
        append_history_csv(os.path.join(hist_dir, "%s.csv" % i.replace("/", "_").replace("|", "_").replace(" ", "_")), i, ser)
    # every lane rebuilds all four blocks: reload what this lane did not fetch from history
    if not fx:
        need = [i for i in _ids("central_bank") + _ids("rates") + _ids("banking") + _ids("fiscal") if i not in data]
        need += [i + "|" + s for i in _ids("fiscal") if i.startswith("DTS:D|") or i.startswith("DTS:W|") or i in ("DTS:debt_issues", "DTS:debt_redemptions") for s in ("mtd", "fytd")]
        need += ["WDTGAL", "DTS:tot_dep_tx", "DTS:tot_wd_tx"] + ["DTS:tot_dep_tx|" + s for s in ("mtd", "fytd")] + ["DTS:tot_wd_tx|" + s for s in ("mtd", "fytd")]
        data = _merge_hist_named(hist_dir, data, sorted(set(n for n in need if n not in data)))
    blocks["central_bank"] = BU.build_central_bank(cfg, data, prev.get("central_bank"))
    blocks["fiscal"] = BU.build_fiscal(cfg, data, prev.get("fiscal"))
    blocks["banking"] = BU.build_banking(cfg, data, prev.get("banking"))
    blocks["rates"] = BU.build_rates(cfg, data, prev.get("rates"), blocks["central_bank"])
    return blocks


def fetch_eur(cfg: dict, a, prev: dict, hist_dir: str, oplog: str, errors: List[str]) -> Dict[str, dict]:
    """EUR lanes (ECB Data Portal csvdata, one key per request ≥ 1.5 s apart; ECB APP/PEPP CSVs; Finanzagentur XLSX):
      daily / daily_retry  ILM daily (7 keys) + EST (€STR, volume, R25/R75, banks, compounded 3m) + FM key rates + YC + EXR  (T+1 ~09:30 CET)
      weekly_tue           WFS weekly items (MRO, LTRO, MonPol/other securities, MPO liabilities, government deposits, govt debt, L5 total) + Finanzagentur results
      weekly               APP / PEPP holdings + redemptions (Friday)
      monthly              TGB TARGET, IRS, BSI, MIR, BLS, GFS, EURIBOR monthly, HICP + everything (revalidation)
    Every lane rebuilds all four blocks from history CSVs."""
    blocks: Dict[str, dict] = {k: v for k, v in prev.items() if v}
    fx = a.fixtures
    raw_dir = os.path.join(ROOT, "logs", "eur", "raw") if not fx else None
    lanes = ["daily", "weekly_tue", "weekly", "monthly"] if a.lane == "all" else [{"daily_retry": "daily"}.get(a.lane, a.lane)]
    from datetime import date, timedelta
    today = date.today()

    def _err(tag: str, e: Exception) -> None:
        errors.append("%s: %s" % (tag, e))
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": tag, "error": str(e)})

    def _since(days_backfill: int, days_incr: int) -> str:
        return (today - timedelta(days=days_backfill if a.backfill else days_incr)).isoformat()

    def _ids(block: str, freq_prefix: Optional[str] = None, flows: Optional[List[str]] = None) -> List[str]:
        out = []
        for s in cfg["blocks"][block]["series"].values():
            sid = s.get("id")
            if not sid or ":" in sid:
                continue
            if freq_prefix and not s.get("freq", "").startswith(freq_prefix):
                continue
            if flows is not None and sid.split(".")[0] not in flows:
                continue
            out.append(sid)
        return out

    ecb = PE.EcbProvider(fixtures_dir=fx, raw_dir=raw_dir)
    data: Dict[str, Series] = {}

    def _ecb(tag: str, ids: List[str], since: str) -> None:
        ids = sorted(set(ids))
        if not ids:
            return
        errs: List[str] = []
        got = ecb.fetch(ids, since, errs)
        for x in errs:
            _err(tag, ProviderError(x))
        if ecb.no_new:
            E.log_event(oplog, "NO_NEW_OBSERVATIONS", "system", {"source": tag, "keys": list(ecb.no_new)})
            ecb.no_new = []
        got = {k: v for k, v in got.items() if v or fx}
        data.update(_merge_hist(hist_dir, got, list(got)) if not fx else got)

    all_blocks = ("central_bank", "fiscal", "banking", "rates")
    if "daily" in lanes:
        _ecb("ecb_daily", _ids("central_bank", "daily") + _ids("rates", "daily"), _since(8 * 365, 45))
    if "weekly_tue" in lanes:
        _ecb("ecb_weekly", _ids("central_bank", "weekly") + _ids("fiscal", "weekly"), _since(12 * 365, 120))
        if not fx:  # lote 2: billetes y depósitos de no residentes, solo para la tabla de /mesa/ (no votan ni entran en la calidad)
            _ecb("ecb_weekly_factors", ["ILM.W.U2.C.L010000.Z5.EUR", "ILM.W.U2.C.L060000.U4.EUR"], _since(12 * 365, 120))
        fa = PE.FinanzagenturProvider(fixtures_dir=fx, raw_dir=raw_dir)
        try:
            got = fa.fetch()
            data.update(_merge_hist_named(hist_dir, got, list(got)) if not fx else got)
            blocks["_de_rows"] = fa.rows  # auction lines for the fiscal history table (not written as a block)
        except Exception as e:  # noqa
            _err("finanzagentur", e)
        try:
            from . import wfs_71 as W71
            import urllib.request

            def _wfs_get(url):
                req = urllib.request.Request(url, headers={"User-Agent": "G8MesaResearch/1.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return r.read().decode("utf-8", "replace")

            got = W71.fetch_wfs71(fixtures_dir=fx, getter=None if fx else _wfs_get)
            if got:
                data.update(_merge_hist_named(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("ecb_wfs_71", e)
    if "weekly" in lanes:
        ap = PE.AppPeppProvider(fixtures_dir=fx, raw_dir=raw_dir)
        try:
            got = ap.fetch()
            data.update(_merge_hist_named(hist_dir, got, list(got)) if not fx else got)
        except Exception as e:  # noqa
            _err("ecb_app_pepp", e)
    if "monthly" in lanes:
        _ecb("ecb_monthly", [i for b in all_blocks for i in _ids(b) if i.split(".")[1] in ("M", "Q")], _since(12 * 365, 400))
    for i, ser in data.items():
        append_history_csv(os.path.join(hist_dir, "%s.csv" % i.replace("/", "_").replace("|", "_").replace(" ", "_").replace(":", "_")), i, ser)
    if not fx:
        need = [i for b in all_blocks for i in _ids(b) if i not in data]
        # t705u: _ids() descarta los ids con «:»; sin WFS71:* en esta lista, las lanes que no son weekly_tue perdían la pata semanal (WFS 7.1) y la conciliación salía «unavailable»
        need += [i for i in ("WFS71:APP", "WFS71:PEPP", "WFS71:TOTAL") if i not in data]
        need += [i for i in ("APP:holdings", "PEPP:holdings", "APP:redemptions", "PEPP:redemptions", "DE:bid_to_cover", "DE:avg_yield", "DE:retention", "DE:volume", "DE:bills_bid_to_cover", "DE:bonds_bid_to_cover") if i not in data]
        data = _merge_hist_named(hist_dir, data, sorted(set(need)))
    de_rows = blocks.pop("_de_rows", None)
    blocks["central_bank"] = BE.build_central_bank(cfg, data, prev.get("central_bank"))
    blocks["fiscal"] = BE.build_fiscal(cfg, data, prev.get("fiscal"), aux={"de_rows": de_rows or ((prev.get("fiscal") or {}).get("history") or {}).get("auction_lines")})
    blocks["banking"] = BE.build_banking(cfg, data, prev.get("banking"))
    blocks["rates"] = BE.build_rates(cfg, data, prev.get("rates"), blocks["central_bank"])
    if str(cfg.get("config_version", "")).startswith("0.4"):
        try:
            _eur_v04(cfg, a, blocks, data, de_rows, hist_dir, oplog, errors, fx, raw_dir)
        except Exception as e:  # noqa
            _err("eur_v04", e)
    return blocks


def _merge_hist_named(hist_dir: str, got: Dict[str, Series], names: List[str]) -> Dict[str, Series]:
    """history CSV lookup for series whose ids carry '|' or spaces (DTS line items): file name = sanitised id."""
    out = dict(got)
    for n in names:
        # the archive is written by append_history_csv with ':' kept (history/usd/DTS:D_....csv); older code looked it up with ':'
        # replaced too, so a lane that did not fetch the series (weekly_thu / weekly) rebuilt the block from nothing → try both names
        base = n.replace("/", "_").replace("|", "_").replace(" ", "_")
        p = next((c for c in (os.path.join(hist_dir, "%s.csv" % base), os.path.join(hist_dir, "%s.csv" % base.replace(":", "_"))) if os.path.exists(c)), None)
        if p:
            with open(p, encoding="utf-8") as f:
                rows = list(csv.reader(f))
            ser = [(r[0], float(r[1])) for r in rows[1:] if len(r) >= 2 and r[1] not in ("", "None")]
            if ser or got.get(n):
                out[n] = clean(ser + list(got.get(n, [])))
    return out


def apply_engine_settings(cfg: dict) -> None:
    """Engine v0.3 session settings from config regime.dual: era-anchored percentile windows and the level weight.
    Absent keys = v0.2 behaviour (rolling windows, level weight 1.0)."""
    from . import thresholds as TH
    from . import scoring as SC
    dual = (cfg.get("regime") or {}).get("dual") or {}
    TH.set_era_anchor(dual.get("era_start") if dual.get("anchor_percentiles", bool(dual.get("era_start"))) else None)
    SC.set_level_weight(dual.get("level_weight"))



def _eur_v04(cfg: dict, a, blocks: Dict[str, dict], data: dict, de_rows, hist_dir: str, oplog: str, errors: List[str], fx, raw_dir) -> None:
    """EUR v0.4 (CAMBIOS E1–E4): net issuance by settlement issuer by issuer (DE XLSX, FR XLSX + HTML, ES HTML archive, IT PDF archive, EU HTML archive),
    German gross calendar, fiscal impulse v0.4, MonPol w/w shadow flow."""
    from . import ops_eur as O
    from . import blocks_eur_v04 as V4
    from . import providers_eur as PE
    from . import series as S
    from .providers_chf import xlsx_sheets
    from .providers_jpy import _snapshot
    from datetime import date, timedelta
    import json as _json
    import re as _re
    import time as _time
    today = date.today().isoformat()
    days = O.business_days((date.today() - timedelta(days=_v04_window_days(a))).isoformat(), today)
    hx = os.path.join(ROOT, "fixtures", "eur_hist")
    arch = os.path.join(hist_dir, "issuance_records.csv")
    recs: List[dict] = []
    notes: Dict[str, str] = {}

    def _get(url: str, binary: bool = False, timeout: int = 90, post: Optional[dict] = None):
        from .providers import UA
        from . import tls as T
        hdr = dict(UA, Accept="*/*")
        # T.request = requests + chain completion via AIA when a host omits its intermediate certificate (tesoro.es, 2026-09-10); verify stays on
        r = T.request("POST" if post is not None else "GET", url, raw_dir=raw_dir, notes=notes, data=post, headers=hdr, timeout=timeout)
        if r.status_code != 200:
            raise ProviderError("HTTP %s for %s" % (r.status_code, url))
        return r.content if binary else r.content.decode("utf-8", errors="replace")

    def _pdf_text(blob: bytes) -> str:
        import io as _io
        try:
            import pdfplumber  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise ProviderError("pdfplumber missing (add to requirements.txt): %s" % e)
        with pdfplumber.open(_io.BytesIO(blob)) as p:
            return "\n".join(pg.extract_text() or "" for pg in p.pages)

    # ── DE ──
    rows = de_rows
    if rows is None:
        try:
            fa = PE.FinanzagenturProvider(fixtures_dir=fx, raw_dir=raw_dir)
            fa.fetch()
            rows = fa.rows
        except Exception as e:  # noqa
            errors.append("finanzagentur(v04): %s" % e)
            rows = []
    if blocks.get("fiscal"):
        blocks["fiscal"]["_operation_schedules"] = EF.german_auctions(rows or [])
    # issuance history since 1999 (both sides of the German flow: settled issuance over the whole window — the current-year file only
    # adds the rows newer than the history — and the outstanding of every line at its redemption / coupon dates, ops_eur.de_lines)
    de_hist: List[dict] = []
    try:
        if fx:
            blob = open(os.path.join(hx, "emissionshistorie_en.xlsx"), "rb").read()
        else:
            blob = _get(O.DE_HISTORY_XLSX, binary=True)
            _snapshot(raw_dir, "de_emissionshistorie.xlsx", blob)
        de_hist = PE.FinanzagenturProvider.parse(blob)
    except Exception as e:  # noqa
        errors.append("de_history: %s (using the 2026-09-08 fixture)" % str(e)[:120])
        de_hist = PE.FinanzagenturProvider.parse(open(os.path.join(hx, "emissionshistorie_en.xlsx"), "rb").read())
    last_h = max((r["date"] for r in de_hist), default="")
    recs += O.de_records(de_hist + [r for r in (rows or []) if r["date"] > last_h])
    notes["DE"] = "history file to %s (%d rows) + %d current-year rows" % (last_h, len(de_hist), sum(1 for r in (rows or []) if r["date"] > last_h))
    outstanding: List[dict] = []
    de_cal: List[dict] = []
    if fx:
        outstanding = O.de_outstanding_from_csv(os.path.join(hx, "de_outstanding_securities_2026-08-31.csv"))
    else:
        try:
            blob = _get(O.DE_OUTSTANDING, binary=True)
            _snapshot(raw_dir, "de_einzelaufstellung.xlsx", blob)
            outstanding = O.parse_de_outstanding(next(iter(xlsx_sheets(blob).values())))
            if outstanding:
                with open(os.path.join(hist_dir, "de_outstanding_securities.csv"), "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=["type", "isin", "coupon", "issue_date", "maturity", "nominal", "asof"])
                    w.writeheader()
                    for r in outstanding:
                        w.writerow(r)
        except Exception as e:  # noqa
            errors.append("de_outstanding: %s" % e)
            outstanding = O.de_outstanding_from_csv(os.path.join(hist_dir, "de_outstanding_securities.csv"))
        try:
            html = _get(O.DE_CALENDAR_PAGE)
            m = _re.search(r'href="([^"]*[Ii]ssuance_outlook_\d{4}[^"]*\.xlsx)"', html)
            if m:
                url = m.group(1) if m.group(1).startswith("http") else "https://www.deutsche-finanzagentur.de" + m.group(1)
                de_cal = O.parse_de_calendar(next(iter(xlsx_sheets(_get(url, binary=True)).values())))
        except Exception as e:  # noqa
            errors.append("de_calendar: %s" % e)
    # ── FR ──
    fr_hist: List[dict] = []  # 1999→ history file records (the flow records below are the same rows; kept apart for ops_eur_lines.fr_lines)
    fr_html: List[dict] = []
    if fx:
        recs += O.fr_records_from_csv(os.path.join(hx, "aft_oat_auctions.csv"), os.path.join(hx, "aft_btf_auctions.csv"))
        for fn in ("aft_latest_auctions_2026-08.html", "aft_latest_auctions_2026-09.html"):
            fr_html += O.fr_records_from_html(open(os.path.join(hx, fn), encoding="utf-8").read())
        recs += fr_html
        fr_hist = O.fr_records_from_xlsx(open(os.path.join(hx, "aft_hist_mlt_2026-09.xlsx"), "rb").read(), None)
    else:
        try:
            links = {}
            for page, pat, key in ((O.AFT_OAT_PAGE, r'href="([^"]*_hist_mlt\.xlsx)"', "oat"), (O.AFT_BTF_PAGE, r'href="([^"]*_hist_btf\.xlsx)"', "btf")):
                m = _re.search(pat, _get(page))
                if m:
                    links[key] = m.group(1) if m.group(1).startswith("http") else "https://www.aft.gouv.fr" + m.group(1)
                _time.sleep(1.0)
            fr_hist = O.fr_records_from_xlsx(_get(links["oat"], binary=True) if "oat" in links else None, _get(links["btf"], binary=True) if "btf" in links else None)
            recs += fr_hist
            last_x = max((r["settlement"] for r in fr_hist), default="2000-01-01")
            # bridge the monthly file with the HTML months from the last month in the file to today
            y, mth = int(last_x[:4]), int(last_x[5:7])
            months = []
            while (y, mth) <= (date.today().year, date.today().month):
                months.append((y, mth))
                mth += 1
                if mth > 12:
                    y, mth = y + 1, 1
            for (yy, mm) in months[-4:]:
                html = _get(O.AFT_LATEST, post={"op": "ok", "period_textfield[month]": str(mm), "period_textfield[year]": str(yy)})
                fr_html += O.fr_records_from_html(html)
                _time.sleep(1.0)
            recs += fr_html
            notes["FR"] = "history file to %s; HTML months %s" % (last_x, ",".join("%d-%02d" % m for m in months[-4:]))
        except Exception:  # noqa: BLE001 — Cloudflare 403 on the AFT pages; fixture below, not a SOURCE_ERROR
            # Documented capture. issuance_records.csv already holds the auction flows; merge_records keeps them.
            fr_hist = O.fr_records_from_xlsx(open(os.path.join(hx, "aft_hist_mlt_2026-09.xlsx"), "rb").read(), None)
            for fn in ("aft_latest_auctions_2026-08.html", "aft_latest_auctions_2026-09.html"):
                pth = os.path.join(hx, fn)
                if os.path.exists(pth):
                    got_html = O.fr_records_from_html(open(pth, encoding="utf-8").read())
                    fr_html += got_html
                    recs += got_html
            notes["FR"] = "fixture/proxy 2026-09-11"
    # ── ES ──
    es_arch = os.path.join(hist_dir, "es_tesoro_auctions.csv")
    if fx:
        recs += O.es_records_from_csv(os.path.join(hx, "es_tesoro_auctions.csv"))
    else:
        try:
            if not os.path.exists(es_arch) and os.path.exists(os.path.join(hx, "es_tesoro_auctions.csv")):
                import shutil
                os.makedirs(hist_dir, exist_ok=True)
                shutil.copy(os.path.join(hx, "es_tesoro_auctions.csv"), es_arch)  # seed with the 2022→2026-09 crawl
            stored = list(csv.DictReader(open(es_arch, encoding="utf-8"))) if os.path.exists(es_arch) else []
            known = {r["nid"] for r in stored}
            lots = {(r["auction"], r["maturity"]) for r in stored}  # the site renumbered its pages: one lot = auction date + maturity
            last_es = max((r["auction"] for r in stored), default="")
            new_rows, moved = [], []
            first_page = ""
            for page in range(0, 8):  # back to the last stored auction (two pages at least)
                listing = _get(O.es_page_url(first_page, page))
                first_page = first_page or listing
                items = O.es_parse_listing(listing)
                if not items:
                    if page == 0:
                        raise ProviderError("tesoro.es listing without auction links")
                    break
                for it in items:
                    if it["nid"] in known:
                        continue
                    if it["date"] < last_es and it["date"] in {r["auction"] for r in stored}:
                        continue
                    html = _get(it["href"] if it["href"].startswith("http") else O.ES_BASE + it["href"])
                    for r in O.es_parse_auction_page(html, it["title"], it["nid"]):
                        if (r["auction"], r["maturity"]) in lots:
                            continue
                        lots.add((r["auction"], r["maturity"]))
                        if r["settlement_printed"] != r["settlement"]:
                            moved.append({"auction": r["auction"], "maturity": r["maturity"], "settlement_printed": r["settlement_printed"],
                                          "settlement_used": r["settlement"], "basis": r["settlement_basis"]})
                        new_rows.append({"nid": it["nid"], "list_date": it["date"], "title": it["title"], "plazo": "", "denominacion": "", "auction": r["auction"], "maturity": r["maturity"],
                                         "settlement": r["settlement"], "nominal_bid": "", "nominal_alloc": r["nominal"], "nominal_2nd": 0, "cash_alloc": r["cash"], "cash_2nd": 0,
                                         "btc": r["cover"] if r["cover"] is not None else "", "avg_yield": r["yield"] if r["yield"] is not None else "", "marginal_yield": ""})
                    known.add(it["nid"])
                    _time.sleep(0.8)
                _time.sleep(1.0)
                if page >= 1 and min(it["date"] for it in items) <= last_es:
                    break
            if new_rows:
                exists = os.path.exists(es_arch)
                with open(es_arch, "a", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(new_rows[0].keys()))
                    if not exists:
                        w.writeheader()
                    for r in new_rows:
                        w.writerow(r)
            if moved:  # printed date, date used and how sure it is
                adj = os.path.join(hist_dir, "es_settlement_adjusted.csv")
                exists = os.path.exists(adj)
                with open(adj, "a", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(moved[0].keys()))
                    if not exists:
                        w.writeheader()
                    w.writerows(moved)
            recs += O.es_records_from_csv(es_arch)
            notes["ES"] = "%d new auction pages" % len(new_rows)
        except Exception as e:  # noqa
            errors.append("tesoro_v04: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "tesoro_v04", "error": str(e)})
            recs += O.es_records_from_csv(es_arch)
    # ── IT ──
    it_arch = os.path.join(hist_dir, "it_mef_auctions.csv")
    if fx:
        for fn in ("mef_btp10_2026-07-30.pdf", "mef_bot6_latest.pdf"):
            pth = os.path.join(hx, fn)
            if os.path.exists(pth):
                try:
                    recs += O.it_parse_pdf_text(_pdf_text(open(pth, "rb").read()), fn)
                except Exception as e:  # noqa
                    errors.append("mef_pdf(%s): %s" % (fn, e))
    else:
        try:
            old = O.read_records(it_arch)
            seen = {r["source"] for r in old}
            new_recs = []
            years = list(range(2022, date.today().year + 1)) if (a.backfill or not old) else [date.today().year]
            for key, page in O.IT_PAGES.items():
                for yy in years:
                    try:
                        html = _get(O.IT_INDEX % (page, yy))
                    except Exception as e:  # noqa
                        errors.append("mef_index(%s,%d): %s" % (key, yy, e))
                        continue
                    for url in O.it_pdf_links(html):
                        tag = "mef_pdf:" + url.rsplit("/", 1)[-1]
                        if tag in seen or (tag + "#supplementary") in seen:
                            continue
                        try:
                            got = O.it_parse_pdf_text(_pdf_text(_get(url, binary=True, timeout=60)), url)
                            new_recs += got
                            seen.add(tag)
                        except Exception as e:  # noqa
                            errors.append("mef_pdf(%s): %s" % (url.rsplit("/", 1)[-1], e))
                        _time.sleep(0.5)
                    _time.sleep(0.8)
            all_it = O.merge_records(it_arch, new_recs) if new_recs else old
            recs += all_it
            notes["IT"] = "%d new PDFs, %d records" % (len(new_recs), len(all_it))
        except Exception as e:  # noqa
            errors.append("mef_v04: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "mef_v04", "error": str(e)})
            recs += O.read_records(it_arch)
    # ── EU ──
    eu_arch = os.path.join(hist_dir, "eu_auctions.csv")
    # round 3: the Commission's Qlik app (all operations since Jun-2020 with Date of settlement + NCB settlement) is the primary EU
    # source; the auction news pages stay as a contrast archive only. Seed fixture from 2026-09-10 when the engine is unreachable.
    from . import ops_eu_qlik as Q
    from . import ops_esm as ESM
    eu_q_recs: List[dict] = []
    eu_out: List[dict] = []
    q_tx_path = os.path.join(hist_dir, "eu_qlik_transactions.csv")
    q_out_path = os.path.join(hist_dir, "eu_qlik_outstanding.csv")
    seed_tx, seed_out = os.path.join(hx, "eu_transactions_qlik_2026-09-10.csv"), os.path.join(hx, "eu_outstanding_qlik_2026-09-10.csv")
    if fx:
        eu_q_recs = Q.records_from_fixture_csv(seed_tx)
        eu_out = Q.outstanding_from_fixture_csv(seed_out)
        notes["EU_qlik"] = "fixture seed"
    else:
        try:
            rows_tx = Q.fetch_qlik_table(Q.TX_FIELDS_EXTRA)
            rows_out = Q.fetch_qlik_table(Q.OUT_FIELDS)
            with open(q_tx_path, "w", encoding="utf-8") as f:
                f.write(Q.rows_to_csv(Q.TX_FIELDS_EXTRA, rows_tx))
            with open(q_out_path, "w", encoding="utf-8") as f:
                f.write(Q.rows_to_csv(Q.OUT_FIELDS, rows_out))
            eu_q_recs = Q.transactions_from_rows(Q.TX_FIELDS_EXTRA, rows_tx)
            eu_out = Q.outstanding_from_rows(Q.OUT_FIELDS, rows_out)
            notes["EU_qlik"] = "engine: %d rows / %d outstanding" % (len(rows_tx), len(rows_out))
        except Exception as e:  # noqa
            errors.append("eu_qlik_last_good_copy: %s (using the last good copy)" % str(e)[:160])
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "eu_qlik", "error": str(e)[:300]})
            eu_q_recs = Q.records_from_fixture_csv(q_tx_path if os.path.exists(q_tx_path) else seed_tx)
            eu_out = Q.outstanding_from_fixture_csv(q_out_path if os.path.exists(q_out_path) else seed_out)
            notes["EU_qlik"] = "last good copy (%s)" % ("archive" if os.path.exists(q_tx_path) else "seed 2026-09-10")
    if fx:
        eu_news = O.eu_records_from_tables(_json.load(open(os.path.join(hx, "eu_auction_result_tables.json"), encoding="utf-8")))
        recs += eu_q_recs if eu_q_recs else eu_news
    else:
        try:
            old = O.read_records(eu_arch)
            seen = {r["source"].split("#")[0] for r in old}
            tables = {}
            years = [date.today().year - 1, date.today().year] if (a.backfill or not old) else [date.today().year]
            for kind in ("bills", "bonds"):
                for yy in years:
                    for u in O.eu_result_links(_get(O.EU_YEAR % (kind, yy))):
                        tag = "eu_news:" + u.rsplit("/", 1)[-1]
                        if tag in seen:
                            continue
                        tables[u] = O._html_tables(_get(O.EU_BASE + u))
                        _time.sleep(0.6)
                    _time.sleep(0.8)
            new_recs = O.eu_records_from_tables(tables)
            all_eu = O.merge_records(eu_arch, new_recs) if new_recs else old
            if eu_q_recs:
                recs += eu_q_recs  # Qlik is the source of record; the news archive is contrast only
                qk = {(r["isin"], r["settlement"]) for r in eu_q_recs}
                miss = [r for r in all_eu if (r["isin"], r["settlement"]) not in qk]
                notes["EU"] = "qlik %d records; news archive %d (%d new pages; %d news records not in qlik)" % (len(eu_q_recs), len(all_eu), len(tables), len(miss))
            else:
                recs += all_eu
                notes["EU"] = "news only: %d new result pages, %d records" % (len(tables), len(all_eu))
        except Exception as e:  # noqa
            errors.append("eu_v04: %s" % e)
            E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "eu_v04", "error": str(e)})
            recs += eu_q_recs if eu_q_recs else O.read_records(eu_arch)
    # ── ESM / EFSF (round 3): outstanding list (public CSV) + ESM bill auctions via the Bundesbank press PDFs (value date published) ──
    esm_rows: List[dict] = []
    esm_arch = os.path.join(hist_dir, "esm_bills.csv")
    esm_fx = os.path.join(hx, "esm")
    try:
        if fx:
            esm_rows = ESM.parse_esm_transactions_csv(open(os.path.join(esm_fx, "esm_transactions_outstanding_2026-09-10.csv"), encoding="utf-8").read())
            ann = [ESM.parse_esm_announcement(_pdf_text(open(os.path.join(esm_fx, "esm_bill_announcement_2026-08-28.pdf"), "rb").read()))]
            res = [ESM.parse_esm_result(_pdf_text(open(os.path.join(esm_fx, "esm_bill_result_2026-09-01.pdf"), "rb").read()))]
            esm_recs = ESM.esm_bill_records(ann, res)
        else:
            try:
                txt = _get(ESM.ESM_CSV_URL if hasattr(ESM, "ESM_CSV_URL") else "https://www.esm.europa.eu/export-transactions-list?_format=csv")
                esm_rows = ESM.parse_esm_transactions_csv(txt)
                with open(os.path.join(hist_dir, "esm_transactions_outstanding.csv"), "w", encoding="utf-8") as f:
                    f.write(txt)
            except Exception as e:  # noqa
                errors.append("esm_csv: %s" % str(e)[:120])
                p = os.path.join(hist_dir, "esm_transactions_outstanding.csv")
                esm_rows = ESM.parse_esm_transactions_csv(open(p if os.path.exists(p) else os.path.join(esm_fx, "esm_transactions_outstanding_2026-09-10.csv"), encoding="utf-8").read())
            old_esm = O.read_records(esm_arch)
            seen_isin = {r["isin"] for r in old_esm}
            # full crawl (113 pages, ~1,100 PDFs) only when the archive is empty: the Bundesbank releases are static, and re-reading
            # them on every --backfill made the EUR lane take 22–27 min (runs #15/#18/#19, 2026-09-11) for zero new records
            pages = range(0, 113) if not old_esm else range(0, 2)
            ann, res = [], []
            for pg in pages:
                try:
                    items = ESM.bundesbank_list_links(_get(ESM.bundesbank_list_url(pg), timeout=60))
                except Exception as e:  # noqa
                    errors.append("bbk_esm_list(%d): %s" % (pg, str(e)[:80]))
                    break
                if not items:
                    break
                for it in items:
                    if it["kind"] not in ("announcement", "result") or it["issuer"] != "ESM":
                        continue
                    try:
                        txt = _pdf_text(_get(it["url"], binary=True, timeout=60))
                        (ann if it["kind"] == "announcement" else res).append(ESM.parse_esm_announcement(txt) if it["kind"] == "announcement" else ESM.parse_esm_result(txt))
                    except Exception as e:  # noqa
                        errors.append("bbk_esm_pdf(%s): %s" % (it["date"], str(e)[:60]))
                    _time.sleep(0.4)
                if old_esm and all((r.get("isin") in seen_isin) for r in res if r.get("isin")):
                    break
                _time.sleep(0.6)
            new_esm = [r for r in ESM.esm_bill_records(ann, res) if r["isin"] not in seen_isin]
            esm_recs = O.merge_records(esm_arch, new_esm) if new_esm else old_esm
            notes["ESM"] = "%d bill records (%d new); outstanding list %d issues" % (len(esm_recs), len(new_esm), len(esm_rows))
        recs += esm_recs
    except Exception as e:  # noqa
        errors.append("esm_v04: %s" % e)
        E.log_event(oplog, "SOURCE_ERROR", "system", {"source": "esm_v04", "error": str(e)})
        recs += O.read_records(esm_arch) if not fx else []
    eu_cal = Q.eu_calendar(eu_out) if eu_out else {}
    esm_cal = ESM.esm_calendar(esm_rows) if esm_rows else {}
    # ── flows ──
    if not fx:
        recs = O.merge_records(arch, recs)
    # GROSS bond redemptions + coupons enter the net for the issuers whose outstanding per line is primary: DE (history file 1999→), EU (Qlik
    # 2020→), FR (AFT auctions + syndications − monthly buybacks, 1999→), IT (MEF year-end snapshots 2020→) and ES redemptions only (Tesoro
    # 13.xlsx 2025→, no coupons); ESM stays one-sided — see ops_eur / ops_eur_lines module docstrings
    lines = O.de_lines(de_hist, outstanding) + Q.eu_lines(eu_q_recs, eu_out)
    fr_recon, it_info, es_info = _eur_lines_fr_it_es(lines, fx, hx, hist_dir, raw_dir, a, fr_hist, fr_html, recs, _get, _pdf_text, errors, notes)
    ends = {} if fx else O.coverage_ends(recs, date.today().isoformat())
    fl = O.issuance_flows(recs, days, lines, ends)
    n_by = {iss: sum(1 for l in lines if l["issuer"] == iss) for iss in ("DE", "EU", "FR", "IT", "ES")}
    notes["bonds"] = ("redemptions + coupons GROSS from %d DE (1999→) + %d EU (2020→) + %d FR (1999→; buybacks by month from %d reviews, %d/%d alive lines "
                      "reconciled ±1 %% to the AFT list of %s) + %d IT lines (MEF snapshots %s→%s; BOT via the bill records, EMTN/GLOBAL excluded, %d CCTeu without coupons); "
                      "ES %d redemption dates %s→%s (Bonos + Oblig. + Index., coupons NOT derived: %d maturities without a known nominal); ESM one-sided"
                      % (n_by["DE"], n_by["EU"], n_by["FR"], len(fr_recon.get("buyback_months", [])), fr_recon.get("matched", 0), fr_recon.get("alive", 0), fr_recon.get("asof"),
                         n_by["IT"], (it_info.get("snapshots") or ["?"])[0], (it_info.get("snapshots") or ["?"])[-1], it_info.get("cct_no_coupon", 0),
                         n_by["ES"], es_info.get("from"), es_info.get("to"), es_info.get("skipped_coupon_maturities", 0)))
    cal = O.de_calendar(outstanding)
    de_ahead = O.de_supply_ahead(de_cal)
    gd = S.clean(data.get("ILM.W.U2.C.L050100.U2.EUR", []))
    ex = S.clean(data.get("ILM.D.U2.C.EXLIQ.U2.EUR", []))
    grid = [d for d, _ in gd] or [d for d, _ in S.clean(data.get("ILM.W.U2.C.A070100.U2.EUR", []))]
    ni_weekly = O.weekly_on(fl["net_issuance_private_daily"], grid[-160:]) if grid else []
    impulse = []
    if gd and ni_weekly:
        dgd = [(gd[i][0], round(-(gd[i][1] - gd[i - 1][1]), 3)) for i in range(1, len(gd))]
        impulse = S.merge_series(dgd, ni_weekly, lambda x, y: round(x - y, 3))
    cov_by: Dict[str, Dict[str, list]] = {}
    last_by: Dict[str, str] = {}
    for r in recs:
        c = O._num(r.get("cover"))
        if c is not None and r.get("auction"):
            cov_by.setdefault(r["issuer"], {}).setdefault(r["auction"], []).append(c)
        if r.get("settlement"):
            last_by[r["issuer"]] = max(last_by.get(r["issuer"], ""), r["settlement"])
    coverage = {iss: S.clean(sorted((d, round(sum(v) / len(v), 3)) for d, v in m.items())) for iss, m in cov_by.items()}
    V4.enrich_fiscal(blocks["fiscal"], cfg, fl, cal, de_ahead, ni_weekly, impulse, coverage, last_by, ex[-1][1] if ex else None)
    V4.enrich_fiscal_eu_esm(blocks["fiscal"], cfg, eu_cal, esm_cal, notes)
    V4.mark_coverage(blocks["fiscal"], ends, O.CORE_ISSUERS)
    V4.enrich_central_bank(blocks["central_bank"], cfg)
    for k, ser in (("net_issuance_private_daily", fl["net_issuance_private_daily"]), ("net_issuance_private_weekly", ni_weekly), ("fiscal_impulse_v04_weekly", impulse),
                   ("bond_redeemed_all", fl.get("bond_redeemed_all", [])), ("coupons_paid_all", fl.get("coupons_paid_all", []))):
        if ser:
            append_history_csv(os.path.join(hist_dir, "%s.csv" % k), k, ser)
    E.log_event(oplog, "EUR_V04", "system", {"records": len(recs), "by_issuer": {iss: sum(1 for r in recs if r["issuer"] == iss) for iss in ("DE", "FR", "ES", "IT", "EU", "ESM")},
                                             "last_settlement": last_by, "de_lines": len(outstanding), "de_calendar": len(de_cal), "weeks": len(ni_weekly), "notes": notes,
                                             # FR reconciliation vs the AFT outstanding list: strict on the runner (full buyback archive) — a line beyond ±1 % there is a
                                             # missing operation, not a tolerance; the fixture run carries two reviews only, so the local test is tolerant
                                             "fr_recon": {k: (v[:10] if k == "rows" else v) for k, v in fr_recon.items()}, "it_lines": it_info, "es_redemptions": es_info})


def _eur_lines_fr_it_es(lines: List[dict], fx, hx: str, hist_dir: str, raw_dir, a, fr_hist: List[dict], fr_html: List[dict], recs: List[dict], _get, _pdf_text, errors: List[str], notes: Dict[str, str]):
    """appends the FR / IT / ES bond lines to `lines` (ops_eur_lines); returns (fr_recon, it_info, es_info). Every source falls back to the
    fixture capture of 2026-09-11. AFT fetch failures are notes marked fixture/proxy (no error line); other sources still report the
    fallback in errors. Nothing is fabricated when a fetch fails."""
    from . import ops_eur as O
    from . import ops_eur_lines as L
    from .providers_jpy import _snapshot
    from datetime import date
    import glob as _glob
    import re as _re
    import shutil
    import time as _time
    today = date.today()
    # ── FR: syndications + monthly buybacks + AFT outstanding list ──
    fr_recon: dict = {}
    try:
        synd_fx = os.path.join(hx, "aft_syndications_1999_2026.xlsx")
        if fx:
            synd = L.fr_parse_syndications(open(synd_fx, "rb").read())
        else:
            try:
                blob = _get(L.AFT_SYND_XLSX, binary=True)
                _snapshot(raw_dir, "aft_syndications.xlsx", blob)
                synd = L.fr_parse_syndications(blob)
                if not synd:
                    raise ProviderError("empty syndication sheet")
            except Exception:  # noqa: BLE001 — AFT xlsx 403; documented fixture, not an error line
                notes["FR_syndications"] = "fixture/proxy 2026-09-11"
                synd = L.fr_parse_syndications(open(synd_fx, "rb").read())
        bb_path = os.path.join(hist_dir, "fr_buybacks.csv")
        bb = [] if fx else L.fr_buybacks_from_csv(bb_path)
        if not bb:
            new = []
            for fn in sorted(_glob.glob(os.path.join(hx, "aft_ops_mensuelles_*_UK.pdf"))):
                p = L.fr_parse_buyback_pdf(_pdf_text(open(fn, "rb").read()), os.path.basename(fn))
                new += [dict(i, date=p["date"], month=p["month"], source=os.path.basename(fn)) for i in p["items"] if p["month"]]
            bb = new if fx else L.fr_buybacks_to_csv(bb_path, new)
        if not fx:
            # discover the review PDFs (2024→ on the main page; yearly archives on --backfill); one fetch per month not yet archived
            have = {b["month"] for b in bb}
            pages = [L.AFT_REVIEW_PAGE] + ([L.AFT_REVIEW_PAGE + "-%d" % y for y in range(2019, 2024)] if a.backfill else [])
            new, seen_src = [], {b.get("source") for b in bb}
            for pg in pages:
                try:
                    links = L.fr_review_links(_get(pg))
                except Exception:  # noqa: BLE001 — review page 403; archived buybacks stand, marked fixture/proxy
                    notes["FR_reviews"] = "fixture/proxy 2026-09-11"
                    continue
                for h in links:
                    name = os.path.basename(h)
                    m = _re.match(r"^(\d{2})(\d{2})_", name)
                    month = "20%s-%s" % (m.group(2), m.group(1)) if m else None
                    if name in seen_src or (month and month in have and month < "%04d-%02d" % (today.year, today.month)):
                        continue
                    try:
                        p = L.fr_parse_buyback_pdf(_pdf_text(_get(h if h.startswith("http") else "https://www.aft.gouv.fr" + h, binary=True, timeout=60)), name)
                    except Exception as e:  # noqa
                        errors.append("aft_review_pdf(%s): %s" % (name, str(e)[:80]))
                        continue
                    if p["month"]:
                        new += [dict(i, date=p["date"], month=p["month"], source=name) for i in p["items"]] or [{"line": "", "family": "", "coupon": None, "maturity": "", "amount": 0.0, "date": p["date"], "month": p["month"], "source": name}]
                    _time.sleep(0.5)
                _time.sleep(0.8)
            if new:
                bb = L.fr_buybacks_to_csv(bb_path, new)
            notes["FR_buybacks"] = "%d review months archived (%d new PDFs this run)" % (len({b["month"] for b in bb}), len({n["source"] for n in new}))
        asof, enc = L.fr_encours_from_csv(os.path.join(hx, "aft_encours_oat_2026-09-11.csv"))  # AFT 'OATs debt outstanding' page: capture only (page URL not wired)
        fr_lines, fr_recon = L.fr_lines(fr_hist + fr_html, synd, bb, enc, asof)
        lines += fr_lines
    except Exception as e:  # noqa
        errors.append("fr_lines: %s" % e)
    # ── IT: MEF 'Scadenze suddivise per anno' snapshots ──
    it_info: dict = {}
    try:
        it_dir = os.path.join(hist_dir, "mef_scadenze")
        fx_dir = os.path.join(hx, "mef_scadenze")
        files = sorted(_glob.glob(os.path.join(fx_dir, "scadenze_*.csv")))
        if not fx:
            os.makedirs(it_dir, exist_ok=True)
            for f in files:  # seed the year-end archive with the 2020–2025 captures
                if not os.path.exists(os.path.join(it_dir, os.path.basename(f))):
                    shutil.copy(f, os.path.join(it_dir, os.path.basename(f)))
            try:
                # every CSV linked on the year page is a snapshot (monthly updates): fetched once, archived under its own name; the year-end
                # one (asof 12-31) is also saved as scadenze_<year>.csv (the long-term archive); snapshots are deduped by asof in it_lines
                links = []
                for yy in ([today.year - 1, today.year] if a.backfill else [today.year]):
                    links += L.it_scadenze_links(_get(L.MEF_SCADENZE_INDEX % yy))
                    _time.sleep(0.8)
                if not links:
                    raise ProviderError("no scadenze CSV link on the MEF page")
                got = []
                for u in links:
                    name = "mef_" + u.rsplit("/", 1)[-1]
                    if os.path.exists(os.path.join(it_dir, name)):
                        continue
                    txt = _get(u, binary=True).decode("utf-8", errors="replace")
                    asof, rows = L.it_parse_scadenze(txt)
                    if not rows:
                        errors.append("mef_scadenze(%s): parsed to 0 rows" % name)
                        continue
                    open(os.path.join(it_dir, name), "w", encoding="utf-8").write(txt)
                    if asof and asof.endswith("-12-31"):
                        open(os.path.join(it_dir, "scadenze_%s.csv" % asof[:4]), "w", encoding="utf-8").write(txt)
                    got.append(asof)
                    _time.sleep(0.6)
                notes["IT_scadenze"] = "%d CSV links, %d new snapshots %s" % (len(links), len(got), got)
            except Exception as e:  # noqa
                errors.append("mef_scadenze: %s (archive only)" % str(e)[:100])
            files = sorted(_glob.glob(os.path.join(it_dir, "*.csv")))
        snaps = [L.it_parse_scadenze(open(f, encoding="utf-8").read()) for f in files]
        it_lines, it_info = L.it_lines([s for s in snaps if s[0]])
        # two-sided from the same date on both sides: the snapshots reach back to 2020 but the MEF auction archive (issuance side) starts
        # with its first record (2022 on the runner, the two fixture PDFs of 2026-08 offline) → redemptions / coupons before it are left out
        it_from = min((r["settlement"] for r in recs if r.get("issuer") == "IT" and r.get("settlement")), default=None)
        for l in it_lines:
            l["from"] = it_from
        it_info["applied_from"] = it_from
        lines += it_lines
    except Exception as e:  # noqa
        errors.append("it_lines: %s" % e)
    # ── ES: Tesoro 13.xlsx amortizations (Bonos + Oblig. + Index.) ──
    es_info: dict = {}
    try:
        es_path = os.path.join(hist_dir, "es_amortizaciones.csv")
        upto = "%04d-%02d" % (today.year, today.month)
        if fx:
            am = L.es_parse_financiacion(open(os.path.join(hx, "tesoro_13_financiacion_neta.xlsx"), "rb").read(), upto)
        else:
            try:
                blob = _get(L.TESORO_13_XLSX, binary=True)
                rows = L.es_parse_financiacion(blob, upto)
                if not rows:
                    raise ProviderError("13.xlsx parsed to 0 rows")
                am = L.es_amort_to_csv(es_path, rows)
                notes["ES_amort"] = "13.xlsx %d rows; archive %s→%s" % (len(rows), "%04d-%02d" % (am[0]["year"], am[0]["month"]), "%04d-%02d" % (am[-1]["year"], am[-1]["month"]))
            except Exception as e:  # noqa
                errors.append("tesoro_13: %s (archive/fixture)" % str(e)[:100])
                am = L.es_amort_from_csv(es_path) or L.es_parse_financiacion(open(os.path.join(hx, "tesoro_13_financiacion_neta.xlsx"), "rb").read(), upto)
        es_lines, es_info = L.es_lines(am, recs)
        lines += es_lines
    except Exception as e:  # noqa
        errors.append("es_lines: %s" % e)
    return fr_recon, it_info, es_info


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", default="cad")
    ap.add_argument("--lane", default="all", choices=["weekly", "weekly_mon", "weekly_tue", "weekly_thu", "daily", "daily_retry", "daily_provisional", "ten_day", "monthly", "quarterly", "all"])
    ap.add_argument("--backfill", action="store_true", help="fetch full history (first run / monthly revalidation)")
    ap.add_argument("--fixtures", default=None, help="offline mode: read CSV fixtures from this dir instead of HTTP")
    ap.add_argument("--no-rss", action="store_true")
    ap.add_argument("--jpy-tibor-output", help="Write the JBA daily TIBOR to an internal CSV outside the repository")
    a = ap.parse_args(argv)

    ccy = a.ccy.lower()
    if a.jpy_tibor_output:
        path = os.path.realpath(a.jpy_tibor_output)
        if ccy != "jpy" or a.fixtures or os.path.commonpath([ROOT, path]) == ROOT:
            ap.error("--jpy-tibor-output requires live JPY and a destination outside the repository")
        rows = PJ.JbaTiborProvider.fetch()
        with open(path, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("date", *PJ.JbaTiborProvider.TENORS))
            writer.writerows((day, *rates) for day, rates in rows)
    cfg = json.load(open(os.path.join(ROOT, "config", "%s.json" % ccy), encoding="utf-8"))
    apply_engine_settings(cfg)
    data_dir = os.path.join(ROOT, "data", ccy)
    hist_dir = os.path.join(ROOT, "history", ccy)
    log_dir = os.path.join(ROOT, "logs", ccy)
    oplog = os.path.join(log_dir, "oplog.json")
    errors: List[str] = []

    prev = {b: load_json(os.path.join(data_dir, "%s.json" % b)) for b in ("central_bank", "fiscal", "banking", "rates")}
    from . import source_regression as SR  # t611u §1.1: common source-regression rule (off in fixtures mode)
    SR.configure(ccy, not a.fixtures, {sid for b in cfg.get("blocks", {}).values() if isinstance(b, dict)
                                       for k, sp in (b.get("series") or {}).items() if isinstance(sp, dict)
                                       for sid in (k, sp.get("id")) if sid})
    fetch = {"cad": fetch_cad, "gbp": fetch_gbp, "aud": fetch_aud, "jpy": fetch_jpy, "chf": fetch_chf, "nzd": fetch_nzd, "usd": fetch_usd, "eur": fetch_eur}[ccy]
    blocks = fetch(cfg, a, prev, hist_dir, oplog, errors)
    if all(blk.get("source_health", {}).get("series_loaded", 0) > 0 for blk in blocks.values()):
        _dns_Noise = (
            "nodename nor servname provided",
            "offline_fast_fail",
            "Failed to establish a new connection",
            "Temporary failure in name resolution",
            "HTTPSConnectionPool",
            "unreachable (offline)",
            "site unreachable earlier in this run",
            "served from the committed raw snapshots",
            "using the last good copy",
            "using the fixture",
            "No module named 'openpyxl'",
            "No module named 'xlrd'",
        )
        errors[:] = [err for err in errors if not any(n in err for n in _dns_Noise)]

    from datetime import date
    schedules = {}
    for block in blocks.values():
        schedules.update(block.pop("_operation_schedules", {}))
    today = date.today()
    schedules = EF.keep_announcements(os.path.join(hist_dir, "_operation_schedules.json"), schedules, today)
    if ccy == "cad":
        # reparación 3: la banda operativa solo cambia en los anuncios de política del BoC (calendario oficial en config/cad.json)
        _bd = sorted({d for k, v in (cfg.get("calendar") or {}).items() if k.startswith("boc_decision_dates_") and isinstance(v, list) for d in v})
        if _bd:
            schedules["boc_decisions"] = {"dates": _bd, "verified": True}
    unknown_calendars = EF.apply(cfg, blocks, schedules, today)
    source_regressions = SR.apply_held(blocks, today.isoformat())  # t611u §1.1: held_source_regression, never «fresh»
    if ccy == "gbp":
        if blocks.get("central_bank") is not None and schedules:
            blocks["central_bank"]["event_schedules"] = schedules
        financing = blocks.get("fiscal", {}).pop("_financing_validation", [])
        blocks.get("fiscal", {}).pop("_open_weeks", None)
        if financing and not a.fixtures:
            save_json(os.path.join(hist_dir, "_treasury_financing_coverage.json"), {"weeks": financing})

    # ── quality (system-wide) ──
    per: Dict[str, dict] = {}
    for bname, blk in blocks.items():
        for k, e in blk.get("series", {}).items():
            if isinstance(e, dict) and "confidence" in e:
                if e.get("source_id") is None and e.get("status") == "unavailable":
                    continue  # pending-by-design (no source wired yet): shown as — in the UI, excluded from system confidence
                per[bname + "." + k] = {"freshness": e["status"], "confidence": {"score": e["confidence"], "tier": "HIGH" if e["confidence"] >= 90 else "MEDIUM" if e["confidence"] >= 70 else "LOW" if e["confidence"] >= 50 else "CRITICAL"},
                                        "last_valid_date": e.get("date"), "age_days": e.get("age_days"), "latest_outlier": e.get("latest_outlier", False)}
    from . import texts_en as _TE
    errors_en = [_TE.translate_nzd_notice(_err)[0] for _err in errors]
    quality = {"currency": cfg["currency"], "generated_at": E.now_iso(), "series": per, "system": system_summary({k: {"confidence": v["confidence"]} for k, v in per.items()}), "errors": errors_en}
    if source_regressions:
        quality["source_regressions"] = source_regressions  # t611u §1.1: visible incident in /mesa/ STATUS
        for inc in source_regressions:
            E.log_event(oplog, "SOURCE_REGRESSION", "system", {k: inc[k] for k in ("source", "rows_before", "rows_after", "stored_last", "new_last")})
    if ccy == "gbp":
        from .calendar_gbp import uk_holidays, weekly_report_lag
        quality["refresh_calendar"] = {"daily_utc": "10:30", "holidays": sorted(uk_holidays(cfg))}
        bank = blocks.get("central_bank", {}).get("series", {})
        quality["weekly_report"] = weekly_report_lag(bank.get("reserves", {}).get("date"), today, cfg)
        quality["checks"] = blocks.get("fiscal", {}).get("financing_control_breaches", []) + \
            (blocks.get("central_bank", {}).get("weekly_report_web") or {}).get("breaches", [])
    if ccy == "jpy":
        from .ops_jpy import holidays as jp_holidays
        quality["refresh_calendar"] = {"daily_utc": "02:30", "holidays": sorted(jp_holidays(cfg))}
    if ccy == "chf" and cfg.get("t569u") and not a.fixtures:
        from . import blocks_chf_t569u as T9
        quality["checks"] = T9.quality_checks(cfg, blocks, today)
        quality["refresh_business_days"] = T9.refresh_business_days(quality["generated_at"], datetime.now(timezone.utc), cfg, "ch_holidays")
        quality["refresh_calendar"] = {"daily_utc": cfg["calendar"]["daily_refresh_utc"], "holidays": _holidays(cfg, "ch_holidays")}
    if unknown_calendars:
        quality["event_calendars"] = unknown_calendars
        for path, notice in unknown_calendars.items():
            block, container, key = path.split(".")
            if container == "series" and block + "." + key in per:
                per[block + "." + key].update(notice)
    # heartbeat / degraded flags at block level
    for bname, blk in blocks.items():
        if errors and blk["source_health"]["series_loaded"] == 0:
            blk["source_health"]["status"] = "unavailable"
        blk["source_health"]["errors"] = [x for x in errors_en]

    # t510u: same four layers in the same order in every block JSON (config "layers")
    for ly in cfg.get("layers", []):
        if blocks.get(ly["block"]):
            blocks[ly["block"]]["layer"] = {"order": ly["order"], "name": ly["name"]}
    # t514u: a layer whose vote inputs are not current leaves the vote (SIN DATO NUEVO), only for configs with publish_rule
    from . import publish_clean as PC
    gated = PC.vote_gate(cfg, blocks)
    for g in gated:
        E.log_event(oplog, "VOTE_GATE", g["block"], {"withheld": [x["key"] for x in g["inputs"]]})
    # ── regime, scenarios, alerts, revisions ──
    regime_before = load_json(os.path.join(data_dir, "regime.json")) or {}
    regime = E.classify_regime(cfg, blocks, regime_before or None, hist_dir=hist_dir)  # hist_dir: v0.4 components read the archive
    pt = fiscal_flows_score_point(regime)  # jefe de mesa v2 (Treasury column): archive the v0.3 fiscal flows-only score
    if pt:
        append_history_csv(os.path.join(hist_dir, "fiscal_flows_score.csv"), "fiscal_flows_score", [pt])
    scenarios = E.evaluate_scenarios(cfg, blocks, regime)  # confirmed regimes available to «regime.<block> == X» conditions
    alerts_path = os.path.join(log_dir, "alerts.json")
    existing = (load_json(alerts_path) or {}).get("alerts", [])
    if ccy == "jpy":
        existing = [record for record in existing if record.get("rule_id") != "fx_intervention_suspect"]
    if ccy == "chf" and cfg.get("t569u"):
        allowed = {r["id"] for r in cfg["alerts"]["rules"]}
        existing = [entry for entry in existing if entry.get("rule_id") in allowed]
    alerts = E.evaluate_alerts(cfg, blocks, quality, existing)
    revs: List[dict] = []
    keep = cfg.get("revisions", {}).get("series", [])
    for bname, blk in blocks.items():
        if prev.get(bname):
            revs += E.detect_revisions(E.block_history_map(prev[bname]), E.block_history_map(blk), keep)
        revs += blk.pop("vintage_revisions", None) or []   # t510u: CAD settlement preliminary → final
        blk.pop("settlement_vintage", None)
    seen = {SR.revision_key(r) for r in revs}
    revs += [r for r in SR.revisions() if SR.revision_key(r) not in seen]  # t611u §1.1: a true value revision is accepted and noted
    rev_path = os.path.join(log_dir, "revisions.json")
    old_revs = (load_json(rev_path) or {}).get("revisions", [])
    all_revs = (revs + old_revs)[:cfg.get("revisions", {}).get("keep_last", 50)]
    # regime history (52-week heatmap) + changelog
    rh_path = os.path.join(log_dir, "regime_history.json")
    rh = load_json(rh_path) or {"weeks": [], "changelog": []}
    as_of = blocks.get("central_bank", {}).get("as_of") or E.now_iso()[:10]
    week = {"week_of": as_of, "regime": regime["regime"], "score": regime["weighted_score"],
            "cells": {b: {"traffic_light": blocks[b]["signals"]["traffic_light"], "score": blocks[b]["signals"]["score"]} for b in blocks},
            "flags": regime["flags"]}
    if ccy == "jpy":
        for old in rh["weeks"]:
            old["flags"] = [f for f in old.get("flags", []) if f != "FX_INTERVENTION_SUSPECT"]
    rh["weeks"] = [w for w in rh["weeks"] if w["week_of"] != as_of] + [week]
    rh["weeks"] = rh["weeks"][-52:]
    prev_reg = rh.get("current")
    if prev_reg and prev_reg != regime["regime"]:
        rh["changelog"].insert(0, {"timestamp": E.now_iso(), "old": prev_reg, "new": regime["regime"], "score": regime["weighted_score"],
                                   "cause": "DATA_DRIVEN" if regime.get("method_version") == regime_before.get("method_version") else "MODEL_MIGRATION"})
        rh["changelog"] = rh["changelog"][:50]
        E.log_event(oplog, "REGIME_CHANGE", "system", {"old": prev_reg, "new": regime["regime"]})
    rh["current"] = regime["regime"]

    # ── news wire (optional) ──
    news = []
    if not a.no_rss and not a.fixtures:
        try:
            news = fetch_rss((cfg["sources"].get("boc_rss") or cfg["sources"].get("boe_rss") or {}).get("feeds", []))
        except Exception:
            news = []

    # t514u: publication rule FRESCA / REFERENCIA (withheld series only in quality.json; v0.4 shadow out of the bots' JSONs)
    PC.publish(cfg, blocks, quality, ROOT, ccy, gated)
    from . import series_freshness as SF  # lote 1: every series on its own rhythm, beside the block badges
    quality["series_freshness"] = SF.measure(ccy, blocks, quality.get("withheld"), today)
    # ── write outputs ──
    if ccy == "gbp":
        from .blocks_gbp_t597u import annotate_states
        annotate_states(regime)
        for block in blocks.values():
            annotate_states(block)
    for bname, blk in blocks.items():
        if ccy == "gbp":
            blk["generated_at"] = quality["generated_at"]
        save_json(os.path.join(data_dir, "%s.json" % bname), blk)
    save_json(os.path.join(data_dir, "calendar.json"), E.build_calendar(cfg, blocks))
    save_json(os.path.join(data_dir, "quality.json"), quality)
    save_json(os.path.join(data_dir, "regime.json"), {"currency": cfg["currency"], "generated_at": quality["generated_at"] if ccy == "gbp" else E.now_iso(), "as_of": as_of, "config_version": cfg["config_version"],
                                                       **regime, "scenarios": scenarios, "heartbeat": {"lane": a.lane, "backfill": a.backfill, "errors": errors_en}})
    save_json(os.path.join(data_dir, "news.json"), {"generated_at": E.now_iso(), "items": news})
    save_json(alerts_path, {"generated_at": E.now_iso(), "alerts": alerts})
    save_json(rev_path, {"generated_at": E.now_iso(), "revisions": all_revs})
    save_json(rh_path, rh)
    # mirror logs into data for the frontend (single read root)
    save_json(os.path.join(data_dir, "alerts.json"), {"generated_at": E.now_iso(), "alerts": alerts})
    save_json(os.path.join(data_dir, "revisions.json"), {"generated_at": E.now_iso(), "revisions": all_revs})
    save_json(os.path.join(data_dir, "regime_history.json"), rh)
    try:  # regime changelog reconstructed from the v0.3 calibration replay (idea G, 2026-09-11); never blocks the refresh
        from . import regime_changelog as RC
        save_json(os.path.join(data_dir, "regime_changelog.json"), RC.build(ccy, ROOT))
    except Exception as e:
        E.log_event(oplog, "REGIME_CHANGELOG_ERROR", "system", {"error": str(e)})
    E.log_event(oplog, "REFRESH_AUTO", "system", {"lane": a.lane, "backfill": a.backfill, "blocks": list(blocks), "errors": errors, "regime": regime["regime"], "new_revisions": len(revs)})
    # ── daily_log (template 1.0) + jefe de mesa + anti-invention gate → data/<ccy>/agent.json, data/mesa/jefe.json ──
    try:
        from . import narrative as N
        ag = N.run(ccy, ROOT)
        E.log_event(oplog, "AGENT_DAILY_LOG", "system", {"gate": ag["gate"]["pass"], "failures": ag["gate"]["failures"], "hash": ag["hash"], "degraded": ag["degraded"], "streaks": ag["streaks"]})
        print("daily_log gate=%s hash=%s degraded=%d" % ("PASS" if ag["gate"]["pass"] else "FAIL", ag["hash"], len(ag["degraded"])))
    except Exception as e:  # the narrative never blocks the data refresh
        E.log_event(oplog, "AGENT_DAILY_LOG_ERROR", "system", {"error": str(e)})
        print("daily_log error: %s" % e)
    # ── Telegram (config/notify.json): one message per transition; dry run without secrets ──
    if ccy not in ("jpy", "gbp") and (ccy != "chf" or not cfg.get("t569u") or os.environ.get("GITHUB_ACTIONS") == "true"):
        try:
            from . import notify as NT
            nres = NT.run_events(ccy, ROOT)
            E.log_event(oplog, "NOTIFY", "system", nres)
            print("notify mode=%s messages=%d delivered=%d" % (nres.get("mode"), nres.get("messages", 0), nres.get("ok", 0)))
        except Exception as e:
            E.log_event(oplog, "NOTIFY_ERROR", "system", {"error": str(e)})
            print("notify error: %s" % e)
    _publish_oplog_copy(oplog, data_dir)

    # t528u: el motor escribe las etiquetas en español (campos *_es) en los JSON del CAD.
    if ccy == "gbp":
        from . import charts as CH
        CH.annotate_data_dir(data_dir, cfg)
    if (ccy == "jpy" or ccy == "chf" and cfg.get("t569u")) and not a.fixtures:
        from . import charts as CH
        CH.annotate_data_dir(data_dir, cfg)
    if ccy in ("cad", "aud", "nzd"):  # t557u: el NZD también (panel en inglés t548u + gráficas t550u). t536u: el AUD escribe sus *_es con el mismo anotador (GEN_ES de narrative.py)
        from . import narrative as _Nlab
        _miss = _Nlab.annotate_cad_data_dir(data_dir) if ccy == "cad" else _Nlab.annotate_data_dir(data_dir)
        if _miss:
            qpath = os.path.join(data_dir, "quality.json")
            q = load_json(qpath) or quality
            q["labels_es_missing"] = _miss
            save_json(qpath, q)
            print("labels_es missing: %s" % _miss)
        # t548u (orden expresa de Sander, 6-dic-2026): el panel del CAD y del AUD pinta solo *_en; se escriben al lado de los códigos y los *_es,
        # sin tocarlos (GEN_EN, X_en de config/<ccy>.json y texts_en). Lo que no tenga inglés queda en quality.json y hace fallar el test.
        _miss_en = _Nlab.annotate_en_data_dir(data_dir, ccy, root=ROOT)
        if _miss_en:
            qpath = os.path.join(data_dir, "quality.json")
            q = load_json(qpath) or quality
            q["labels_en_missing"] = _miss_en
            save_json(qpath, q)
            print("labels_en missing: %s" % _miss_en)
        # t550u (orden de Sander): gráfica por tarjeta; momentum y tendencia salen de history con la regla de config charts
        from . import charts as _CH
        print("charts: %s" % _CH.annotate_data_dir(data_dir, cfg))

    print("regime=%s score=%s flags=%s blocks=%s errors=%s" % (regime["regime"], regime["weighted_score"], regime["flags"], list(blocks), errors))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
