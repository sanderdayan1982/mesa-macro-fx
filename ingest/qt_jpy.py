"""t590u · decisión de Sander 7-dic-2026: QT del BoJ dentro del factor «Treasury funds and others» — dos series de CONTEXTO, sin voto.

Método (BoJ, «Market Operations in Fiscal 2025», ajuste por amortizaciones; JPY_10): al vencimiento, los JGB en poder del BoJ se
tratan como vendidos al mercado; el importe amortizado en poder del BoJ se suma al factor Tesoro y se resta de las compras.
  boj_jgb_runoff_daily               = compras de JGB (fichero diario jd, «Outright purchases of JGBs») − amortizaciones de JGB
                                       en poder del BoJ (− = drena)
  treasury_ex_boj_redemptions_daily  = factor Tesoro definitivo (jd 財政等要因) + amortizaciones de JGB en poder del BoJ
Amortizaciones por día = Σ de la tenencia del BoJ por emisión (mei, última foto anterior al vencimiento) de las emisiones que vencen;
fecha de valor = siguiente sesión del propio fichero diario del BoJ (el MoF paga en la sesión hábil siguiente si vence en inhábil).
Los JGBi se amortizan al principal ajustado = nominal × coeficiente de indexación (MoF), en config t590u.qt_context.iib_indexation.
Unidad: 100 millones de JPY. El voto fiscal no cambia: la refinanciación al BoJ sigue contando como drenaje fiscal (Sander, t590u).
"""
from __future__ import annotations

import csv
import glob
import os
from collections import defaultdict
from datetime import date
from typing import Dict, List, Optional, Tuple

from . import ops_jpy as J

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_daily(root: str = ROOT) -> Tuple[Dict[str, float], Dict[str, float]]:
    """Final daily Treasury factor and JGB purchases: history/jpy (pipeline, from 2025-10-01; a session without a purchase row
    is 0) and, before that, the long jd seed in fixtures/jpy_hist."""
    hist = os.path.join(root, "history", "jpy")
    tre: Dict[str, float] = {}
    pur: Dict[str, float] = {}
    for name, target in (("treasury.csv", tre), ("jgb_purch.csv", pur)):
        with open(os.path.join(hist, name), encoding="utf-8") as f:
            for r in csv.reader(f):
                if r and r[0][:2] == "20" and len(r) > 1 and r[1] != "":
                    target[r[0]] = float(r[1])
    start = min(tre)
    with open(os.path.join(root, "fixtures", "jpy_hist", "boj_daily_jd_hist_wide.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["date"] >= start:
                continue
            if r.get("treasury") not in (None, ""):
                tre[r["date"]] = float(r["treasury"])
            if r.get("jgb_purch") not in (None, ""):
                pur[r["date"]] = float(r["jgb_purch"])
    return tre, pur


def mei_snapshots(root: str = ROOT, dirs: Optional[List[str]] = None) -> Dict[str, Dict[str, object]]:
    """{asof: holdings by maturity date} from every archived mei file (logs/jpy/raw/mei*.xlsx)."""
    jgb = J.parse_mof_jgb_xls(os.path.join(root, "history", "jpy", "mof_auction_results_jgbs.xls"))
    imap = J.issue_map(jgb)
    snaps: Dict[str, Dict[str, object]] = {}
    for d in dirs or [os.path.join(root, "logs", "jpy", "raw")]:
        for path in sorted(glob.glob(os.path.join(d, "mei*.xlsx"))):
            if os.path.basename(path) == "mei_latest.xlsx":
                continue
            with open(path, "rb") as stream:
                m = J.parse_mei(stream.read(), os.path.basename(path))
            if m.get("asof") and m["asof"] not in snaps:
                snaps[m["asof"]] = J.mei_to_maturity(m, imap)
    return snaps


def held_redemptions(snaps: Dict[str, Dict[str, object]], sessions: List[str], iib: Dict[str, float],
                     value_date: str = "session", closed: Optional[set] = None) -> Dict[str, float]:
    """BoJ-held redemptions by value date. value_date='session': next session of the BoJ daily factor (t588u);
    'calendar': next business day of a given holiday set (the t587u rule, kept to measure the value-date effect)."""
    sessions = sorted(sessions)
    out: Dict[str, float] = defaultdict(float)
    for maturity in sorted({mt for s in snaps.values() for mt in s if not str(mt).startswith("_")}):
        before = [a for a in snaps if a < maturity]
        if not before:
            continue
        v = snaps[max(before)].get(maturity)
        if not v:
            continue
        v = float(v) * float(iib.get(maturity, 1.0))
        if value_date == "session":
            nxt = next((s for s in sessions if s >= maturity), None)
            if nxt is None:
                continue
            out[nxt] += v
        else:
            day = date.fromisoformat(maturity)
            if day.weekday() >= 5 or maturity in (closed or set()):
                day = J.adjacent_session(day, 1, closed or set())
            out[day.isoformat()] += v
    return dict(out)


def iib_coefficients(cfg: dict) -> Dict[str, float]:
    spec = cfg.get("t590u", {}).get("qt_context", {}).get("iib_indexation", {})
    return {k: float(v["coefficient"]) for k, v in spec.items() if isinstance(v, dict) and "coefficient" in v}


def build_rows(cfg: dict, root: str = ROOT, snaps: Optional[dict] = None, value_date: str = "session", iib: Optional[dict] = None,
               closed: Optional[set] = None) -> List[dict]:
    tre, pur = load_daily(root)
    snaps = mei_snapshots(root) if snaps is None else snaps
    red = held_redemptions(snaps, list(tre), iib_coefficients(cfg) if iib is None else iib, value_date, closed)
    first = min(snaps)
    rows = []
    for d in sorted(tre):
        if d <= first:
            continue
        r = round(red.get(d, 0.0), 1)
        p = pur.get(d, 0.0)
        rows.append({"date": d, "treasury_funds": tre[d], "jgb_purchases": p, "boj_held_jgb_redemptions": r,
                     "boj_jgb_runoff": round(p - r, 1), "treasury_ex_boj_redemptions": round(tre[d] + r, 1)})
    return rows


def fy_sum(rows: List[dict], key: str, start: str, end: str) -> float:
    return round(sum(r[key] for r in rows if start <= r["date"] <= end), 1)


def reconcile_fy(rows: List[dict], cfg: dict) -> dict:
    """Annual reconciliation against the BoJ figures in config (gross and ex-effect factor, tn JPY). Residual is reported, never imputed."""
    ref = cfg["t590u"]["qt_context"]["fy_reference"]
    start, end = ref["start"], ref["end"]
    implied = round((ref["boj_ex_tn"] - ref["boj_gross_tn"]) * 10000.0, 1)
    ours = fy_sum(rows, "boj_held_jgb_redemptions", start, end)
    return {"fy": ref["fy"], "start": start, "end": end, "boj_gross_tn": ref["boj_gross_tn"], "boj_ex_tn": ref["boj_ex_tn"],
            "boj_implied_redemptions": implied, "reconstructed_redemptions": ours,
            "treasury_funds_sum": fy_sum(rows, "treasury_funds", start, end),
            "unexplained": round(implied - ours, 1), "unexplained_pct": round(100.0 * (implied - ours) / implied, 2) if implied else None,
            "unexplained_cause": ref["residual_cause"], "imputed": False, "origin": ref["origin"]}


def attach(cfg: dict, blocks: dict, entry_fn, root: str = ROOT) -> None:
    """Adds the two context series (display_only, context_only, never in a vote) to central_bank and fiscal."""
    cb, fi = blocks["central_bank"], blocks["fiscal"]
    unit = cfg["units"]["balance_sheet"]
    try:
        rows = build_rows(cfg, root)
    except (OSError, ValueError, KeyError) as exc:  # the context series never block the refresh
        rows, err = [], "%s: %s" % (type(exc).__name__, exc)
    else:
        err = None
    rec = reconcile_fy(rows, cfg) if rows else None
    specs = (
        (cb, "boj_jgb_runoff_daily", "boj_jgb_runoff", "BoJ JGB runoff (redemptions of BoJ-held JGBs − purchases)",
         "Runoff de JGB del BoJ (amortizaciones de JGB en poder del BoJ − compras)"),
        (fi, "treasury_ex_boj_redemptions_daily", "treasury_ex_boj_redemptions", "Treasury funds ex BoJ JGB redemptions",
         "Factor Tesoro sin las amortizaciones de JGB del BoJ"),
    )
    for block, key, col, en, es in specs:
        ser = [(r["date"], r[col]) for r in rows]
        e = entry_fn(key, ser, en, "daily", unit, cfg, "boj:juq jd + boj:mei", status="fresh" if ser else "unavailable")
        last5 = rows[-5:]
        e.update(label_en=en, label_es=es, display_only=True, context_only=True, votes=False,
                 sign_note="− = drain (purchases − BoJ-held redemptions)" if col == "boj_jgb_runoff" else "− = drain (gross factor + BoJ-held redemptions)",
                 sign_note_es="− = drena (compras − amortizaciones en poder del BoJ)" if col == "boj_jgb_runoff" else "− = drena (factor bruto + amortizaciones en poder del BoJ)",
                 method_tag="boj-redemption-adjustment-t590u")
        if last5:
            e["sum_5d"] = {"from": last5[0]["date"], "to": last5[-1]["date"], "value": round(sum(r[col] for r in last5), 1),
                           "gross_treasury": round(sum(r["treasury_funds"] for r in last5), 1),
                           "boj_held_redemptions": round(sum(r["boj_held_jgb_redemptions"] for r in last5), 1),
                           "jgb_purchases": round(sum(r["jgb_purchases"] for r in last5), 1),
                           "redemption_dates": [r["date"] for r in last5 if r["boj_held_jgb_redemptions"]]}
        if rec:
            e["reconciliation"] = rec
        if err:
            e["error"] = err
        block.setdefault("derived", {})[key] = e
