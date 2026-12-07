"""t589u · CAD BoC weekly layer freshness.

1. regression: a DAILY-lane run with Valet already carrying a newer Wednesday must move central_bank to that date
   (before t589u only the weekly lane refreshed it: 2026-12-02 published late stayed out until the next Friday).
2. lag rule (ingest/bc_lag_cad.py) on synthetic cases, margin read from config (origin t589u).
3. live: data/cad/central_bank.json against the latest weekly date Valet publishes now (skipped, not failed, offline).
Run: python -m ingest.tests_t589u_bc_lag"""
from __future__ import annotations
import argparse, copy, json, os, shutil, sys, tempfile
from datetime import datetime, timezone

from . import run as R
from . import bc_lag_cad as L
from .providers import ProviderError, ValetProvider

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json")))


def _fails(cond, msg, fails):
    print(("  ok  " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def t_regression(fails):
    print("[1] daily lane refreshes the BoC weekly layer")
    cb_ids = R.series_ids(CFG, "central_bank")
    tmp = tempfile.mkdtemp(prefix="t589u_")
    try:
        hist = os.path.join(tmp, "hist")
        shutil.copytree(os.path.join(ROOT, "history", "cad"), hist)
        prev = {k: R.load_json(os.path.join(ROOT, "data", "cad", "%s.json" % k)) for k in ("central_bank", "fiscal", "banking", "rates")}
        prev_cb = copy.deepcopy(prev["central_bank"])
        # synthetic newer Wednesday one week after the layer's last date: same values + 1 (only the date matters here)
        last = prev_cb["history"]["dates"][-1]
        from datetime import date, timedelta
        new_d = (date.fromisoformat(last) + timedelta(days=7)).isoformat()

        def fake_fetch(self, ids, start_date=None, recent=None):
            if set(ids) == set(cb_ids):
                out = {}
                for i in ids:
                    p = os.path.join(hist, "%s.csv" % i)
                    rows = [l.strip().split(",") for l in open(p) if l.strip() and not l.startswith("date")] if os.path.exists(p) else []
                    lastv = float(rows[-1][1]) if rows else 0.0
                    out[i] = [(new_d, lastv + 1.0)]
                return out
            raise ProviderError("offline test stub")

        def offline(*a, **k):
            raise ProviderError("offline test stub")

        saved = (ValetProvider.fetch,)
        ValetProvider.fetch = fake_fetch
        patched = []
        for name in dir(R):
            obj = getattr(R, name)
            if isinstance(obj, type) and name.endswith("Provider") and name != "ValetProvider" and hasattr(obj, "fetch"):
                patched.append((obj, obj.fetch)); obj.fetch = offline
        orig_rss = R.fetch_rss; R.fetch_rss = lambda *a, **k: []
        try:
            a = argparse.Namespace(lane="daily", backfill=False, fixtures=None, ccy="cad")
            errors = []
            try:
                blocks = R.fetch_cad(CFG, a, prev, hist, os.path.join(tmp, "oplog.json"), errors)
            except Exception as e:   # other blocks may refuse to build offline; the CB layer is built first
                blocks = None
                print("  note: fetch_cad stopped after the CB layer offline: %s" % type(e).__name__)
        finally:
            ValetProvider.fetch = saved[0]
            for obj, f in patched:
                obj.fetch = f
            R.fetch_rss = orig_rss
        v36636 = [l.split(",")[0] for l in open(os.path.join(hist, "V36636.csv")) if l.strip()]
        _fails(v36636[-1] == new_d, "history V36636 reaches %s on a DAILY run (got %s)" % (new_d, v36636[-1]), fails)
        if blocks is not None:
            cb = blocks.get("central_bank") or {}
            _fails((cb.get("series", {}).get("reserves") or {}).get("date") == new_d, "central_bank reserves date = %s" % new_d, fails)
            _fails((cb.get("series", {}).get("liquidity_repos") or {}).get("date") == new_d, "central_bank liquidity_repos date = %s" % new_d, fails)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_rule(fails):
    print("[2] lag rule (margin %s business day(s), origin: %s)" % (CFG["sources"]["valet"]["params"]["bc_layer_lag_margin_business_days"],
                                                                 CFG["sources"]["valet"]["params"]["bc_layer_lag_origin"][:40] + "…"))
    cb = {"series": {"reserves": {"source_id": "V36636", "date": "2026-11-25"}, "liquidity_repos": {"source_id": "V44201362", "date": "2026-11-25"}}}
    vl = {"V36636": "2026-12-02", "V44201362": "2026-12-02"}
    now = datetime(2026, 12, 7, 23, 0, tzinfo=timezone.utc)   # Monday
    # the incident: behind, never checked after the weekly lane (no stamp) -> LAG
    _fails(not L.check(cb, vl, CFG, now)["ok"], "incident 2026-12-07: layer 11-25 vs Valet 12-02 without a recent check -> LAG", fails)
    c = dict(cb, valet_checked_at="2026-12-04T19:00:00+00:00")   # Fri check, Mon now = 1 business day
    _fails(L.check(c, vl, CFG, now)["ok"], "checked Fri, now Mon (1 business day) -> within margin", fails)
    c = dict(cb, valet_checked_at="2026-12-03T21:30:00+00:00")   # Thu check, Mon now = 2 business days
    _fails(not L.check(c, vl, CFG, now)["ok"], "checked Thu, now Mon (2 business days) -> LAG", fails)
    up = {"series": {"reserves": {"source_id": "V36636", "date": "2026-12-02"}, "liquidity_repos": {"source_id": "V44201362", "date": "2026-12-02"}}}
    _fails(L.check(up, vl, CFG, now)["ok"], "layer = Valet -> OK", fails)
    hol = list(L._holidays(CFG))
    from datetime import date, timedelta
    d0, d1 = date(2026, 12, 24), date(2026, 12, 29)
    expect = sum(1 for k in range(1, (d1 - d0).days + 1) if (d0 + timedelta(days=k)).weekday() < 5 and (d0 + timedelta(days=k)).isoformat() not in hol)
    _fails(any(h.startswith("2026-12-2") for h in hol) and L.business_days_between(d0, d1, hol) == expect < 3,
           "official holidays from config are not business days (24-dic -> 29-dic = %d)" % expect, fails)


def t_live(fails):
    print("[3] live: data/cad/central_bank.json vs Valet")
    cb = json.load(open(os.path.join(ROOT, "data", "cad", "central_bank.json")))
    ids = [cb["series"][k]["source_id"] for k in L.LAYER_SERIES]
    try:
        got = ValetProvider(CFG["sources"]["valet"]["base_url"]).fetch(ids, recent=2)
    except ProviderError as e:
        print("  SKIP live (Valet unreachable: %s)" % e)
        return
    vl = {i: (got.get(i) or [(None, None)])[-1][0] for i in ids}
    r = L.check(cb, vl, CFG)
    for row in r["rows"]:
        print("    %-16s %-10s layer %s · Valet %s · %s" % (row["series"], row["id"], row["layer_date"], row["valet_date"], row["status"]))
    _fails(r["ok"], "central_bank.json not behind Valet beyond %d business day(s)" % r["margin_business_days"], fails)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    fails = []
    t_regression(fails)
    t_rule(fails)
    if not a.no_live:
        t_live(fails)
    print("%d failures" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
