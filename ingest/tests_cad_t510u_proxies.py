"""t510u (orden de Sander 5-dic-2026): CAD monthly metrics replaced by daily / weekly series.
New tests; no existing threshold or formula is edited.
  python -m ingest.tests_cad_t510u_proxies
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import date
from pathlib import Path

from . import blocks as B
from . import ops_cad as O
from .quality import real_calendar_freshness, REAL_CALENDARS

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "cad.json").read_text(encoding="utf-8"))
HTML = (ROOT / "cad" / "index.html").read_text(encoding="utf-8")
DATA = ROOT / "data" / "cad"
RETIRED = ("V36811", "V36691", "V36875")


def check(cond, msg, fails):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def _all_ids(cfg):
    out = []
    for bn, b in cfg["blocks"].items():
        for grp in ("series", "series_v04"):
            for k, sc in (b.get(grp) or {}).items():
                if sc.get("id"):
                    out.append((bn, k, sc))
    return out


def test_config(fails):
    ids = {sc["id"] for _, _, sc in _all_ids(CFG)}
    check(not (ids & set(RETIRED)), "retired V36811 / V36691 / V36875 are no longer configured", fails)
    check(CFG["regime"]["weights"] == {"central_bank": 0.45, "rates": 0.25, "fiscal": 0.2, "banking": 0.1}, "CAD regime weights unchanged (0.45 / 0.25 / 0.20 / 0.10)", fails)
    monthly = sorted(sc["id"] for _, _, sc in _all_ids(CFG) if sc.get("frequency") == "monthly")
    check(monthly == sorted(["V36852", "V41552773", "v1304432223", "v1231415582", "V36717"]), "only the 5 block-B references are monthly", fails)
    for bn, k, sc in _all_ids(CFG):
        if sc.get("frequency") == "monthly":
            check(sc.get("regime_vote") is False and sc.get("role") == "reference_monthly", "%s.%s monthly reference does not vote" % (bn, k), fails)
    new = {"GOCCADDEPAP", "GOCCADDEPTOT", "DTBOCTOTUAW", "DTGOCTOTUAW", "DTGPTOTUAW", "TOTAL_SETTLEMENT_BALANCES", "REAL_TIME_RAIL_AMOUNT",
           "V80691311", "V80691333", "V80691334", "V80691335", "V80691336", "V80691339", "V80691340", "V80691341",
           "TB.CDN.30D.MID", "TB.CDN.180D.MID", "TB.CDN.1Y.MID", "CL.CDN.MOST.1DL", "OPERATING.BAND.LO", "OPERATING.BAND.HI"}
    check(new <= ids, "all t510u series are configured", fails)
    check("GOCCADDEPBOC" not in ids and "GOCCADDEPBOC" in CFG["blocks"]["fiscal"]["series"]["government_account_cb"].get("equivalent_ids", []),
          "GOCCADDEPBOC not duplicated; equivalence with V36628 noted in config", fails)
    for i in ("FORECAST_SETTLEMENT_BALANCES", "TARGET", "CDOR"):
        check(i not in ids, "%s not used" % i, fails)
    for bn, k, sc in _all_ids(CFG):
        if sc["id"] in new:
            check(sc.get("calendar") in REAL_CALENDARS, "%s has a real publication calendar" % sc["id"], fails)
    check([ly["block"] for ly in CFG["layers"]] == ["central_bank", "fiscal", "banking", "rates"], "four layers in the fixed order", fails)
    fs = CFG["blocks"]["fiscal"]["series"]
    check(all(fs[k].get("regime_vote") is False for k in ("treasury_cash_outside_boc", "treasury_cash_total")), "anti double count: GOCCADDEP* do not vote", fails)


def test_real_calendars(fails):
    hol = {"calendar": {"ca_market_holidays_2026": ["2026-12-25", "2026-12-28"]}}
    r = real_calendar_freshness(date(2026, 12, 3), date(2026, 12, 5), "boc_daily_t1", hol)
    check(r["published"] == "2026-12-04" and r["next_publication"] == "2026-12-07" and r["status"] == "fresh", "daily T+1: Thu print published Fri, next due Mon", fails)
    r = real_calendar_freshness(date(2026, 12, 2), date(2026, 12, 8), "boc_daily_t1", hol)
    check(r["status"] == "stale", "daily T+1 overdue → stale", fails)
    r = real_calendar_freshness(date(2026, 12, 24), date(2026, 12, 28), "boc_daily_t1", hol)
    check(r["published"] == "2026-12-29", "holidays skipped (25 and 28 Dec)", fails)
    r = real_calendar_freshness(date(2026, 11, 25), date(2026, 12, 5), "boc_weekly_b2", hol)
    check(r["published"] == "2026-12-04" and r["next_publication"] == "2026-12-11" and r["status"] == "fresh", "weekly B2: Wed + 9 = Fri", fails)
    r = real_calendar_freshness(date(2026, 11, 18), date(2026, 12, 5), "boc_weekly_b2", hol)
    check(r["status"] == "stale", "weekly B2 one week overdue → stale", fails)
    r = real_calendar_freshness(date(2026, 12, 2), date(2026, 12, 5), "boc_weekly_posted_rates", hol)
    check(r["published"] == "2026-12-03" and r["next_publication"] == "2026-12-10", "posted rates: Wed + 1 = Thu", fails)
    r = real_calendar_freshness(date(2026, 10, 29), date(2027, 6, 1), "boc_step_band", hol)
    check(r["status"] == "fresh" and "next_publication" not in r, "operating band is a step: never stale by age", fails)


def test_price_volume_rules(fails):
    def wk(vals, start="2026-10-07"):
        d0 = date.fromisoformat(start)
        from datetime import timedelta
        return [((d0 + timedelta(days=7 * i)).isoformat(), v) for i, v in enumerate(vals)]
    down = {"r%d" % i: wk([5.0, 5.0, 5.0, 5.0, 4.75]) for i in range(5)}
    p = B.price_direction(down, list(down))
    check(p["direction"] == "RELAJA" and p["valid"] == 5, "block A: majority of posted rates down 25 bp in 4 weeks → RELAJA", fails)
    mixed = dict(down, **{"u%d" % i: wk([5.0] * 5) for i in range(6)})
    check(B.price_direction(mixed, list(mixed))["direction"] == "ESTABLE", "block A: no strict majority → ESTABLE", fails)
    check(B.price_direction(down, ["r0", "r1"])["direction"] == "NO SIGNAL", "block A: fewer than 4 valid → NO SIGNAL", fails)

    def mo(levels):
        return [("2026-%02d-01" % (i + 1), v) for i, v in enumerate(levels)]
    acc = {"v%d" % i: mo([100, 101, 102, 103, 105]) for i in range(5)}
    brk = {"v%d" % i: mo([100, 102, 104, 106, 106.5]) for i in range(5)}
    check(B.volume_direction(acc, list(acc))["direction"] == "ACELERA", "block B: m/m above prior 3-month mean → ACELERA", fails)
    check(B.volume_direction(brk, list(brk))["direction"] == "FRENA", "block B: m/m below prior 3-month mean → FRENA", fails)
    check(B.volume_direction({"v0": mo([1, 2])}, ["v0"])["direction"] is None, "block B: too short → no reading", fails)
    check(B.confirm_state("RELAJA", "FRENA", False) == "CONTRADICE", "RELAJA vs FRENA → CONTRADICE", fails)
    check(B.confirm_state("ENDURECE", "ACELERA", False) == "CONTRADICE", "ENDURECE vs ACELERA → CONTRADICE", fails)
    check(B.confirm_state("RELAJA", "ACELERA", False) == "CONFIRMA", "RELAJA vs ACELERA → CONFIRMA", fails)
    check(B.confirm_state("RELAJA", "ACELERA", True) == "SIN DATO NUEVO", "block B past its calendar → SIN DATO NUEVO", fails)
    check(B.confirm_state("NO SIGNAL", "ACELERA", False) == "SIN DATO NUEVO", "no price reading → SIN DATO NUEVO", fails)


def test_contradice_lowers_confidence(fails):
    from datetime import timedelta
    today = date.today()
    wed = today - timedelta(days=(today.weekday() - 2) % 7 or 7)
    raw = {}
    sc = CFG["blocks"]["banking"]["series"]
    for k, s in sc.items():
        if s.get("block") == "A":
            raw[s["id"]] = [((wed - timedelta(days=7 * (5 - i))).isoformat(), v) for i, v in enumerate([5.0, 5.0, 5.0, 5.0, 4.75, 4.75])]
    m0 = date(today.year, today.month, 1)
    months = []
    y, m = m0.year, m0.month
    for _ in range(6):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        months.append("%d-%02d-01" % (y, m))
    months = sorted(months)[-5:]
    for k, s in sc.items():
        if s.get("block") == "B":
            raw[s["id"]] = list(zip(months, [100.0, 102.0, 104.0, 106.0, 106.5]))
    blk = B.build_banking(CFG, raw, None, None)
    vc = blk["derived"]["volume_confirmation"]
    check(blk["signals"]["price_direction"] == "RELAJA", "synthetic: price RELAJA", fails)
    if vc["state"] == "CONTRADICE":
        check("TRANSMISION_DIVERGENTE" in blk["signals"]["flags"], "CONTRADICE raises TRANSMISION_DIVERGENTE", fails)
        check(blk["signals"]["confidence"] != blk["signals"]["confidence_base"] or blk["signals"]["confidence_base"] == "baja", "CONTRADICE lowers the layer confidence one level", fails)
        check(blk["signals"]["traffic_light"] == "GREEN", "CONTRADICE keeps the direction (GREEN)", fails)
    else:
        check(vc["state"] == "SIN DATO NUEVO", "synthetic block B past calendar can only be SIN DATO NUEVO, got %s" % vc["state"], fails)
    check("referencia mensual de" in vc["text"], "panel/bot text «volumen de crédito (referencia mensual de …)»", fails)


def test_vintages(fails):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "TOTAL_SETTLEMENT_BALANCES.csv")
        r1 = O.settlement_vintages(p, [("2026-12-04", 86000.0)], "2026-12-04")
        check(r1 == [] and O.read_vintages(p)["2026-12-04"]["vintage"] == "preliminary", "same-day print stored as preliminary", fails)
        r2 = O.settlement_vintages(p, [("2026-12-04", 86382.0)], "2026-12-07")
        row = O.read_vintages(p)["2026-12-04"]
        check(len(r2) == 1 and r2[0]["kind"] == "preliminar→definitivo" and r2[0]["old_value"] == 86000.0 and r2[0]["new_value"] == 86382.0,
              "next-morning final replaces the preliminary and is logged as a revision", fails)
        check(row["vintage"] == "final" and float(row["preliminary_value"]) == 86000.0 and row["composition"] == "lynx+rtr", "archive keeps preliminary value and composition", fails)
        O.settlement_vintages(p, [("2026-10-20", 60000.0)], "2026-12-07")
        check(O.read_vintages(p)["2026-10-20"]["composition"] == "lynx", "pre-RTR day marked Lynx-only (no silent splice)", fails)


def test_outputs(fails):
    for i in RETIRED:
        check((ROOT / "history" / "cad" / "_retiradas" / ("%s.csv" % i)).exists() and not (ROOT / "history" / "cad" / ("%s.csv" % i)).exists(),
              "%s CSV moved to history/cad/_retiradas/" % i, fails)
    check("Error de identificación" in (ROOT / "history" / "cad" / "_retiradas" / "README.md").read_text(encoding="utf-8"), "V36875 note explains the identification error", fails)
    bk = json.loads((DATA / "banking.json").read_text(encoding="utf-8"))
    ag = json.loads((DATA / "agent.json").read_text(encoding="utf-8"))
    check(bk["derived"]["volume_confirmation"]["state"] in ("CONFIRMA", "CONTRADICE", "SIN DATO NUEVO"), "banking.json publishes the volume confirmation state", fails)
    check((ag.get("banking_volume_confirmation") or {}).get("state") == bk["derived"]["volume_confirmation"]["state"], "agent.json carries the same state", fails)
    for n, b in enumerate(("central_bank", "fiscal", "banking", "rates"), 1):
        check(json.loads((DATA / ("%s.json" % b)).read_text(encoding="utf-8")).get("layer", {}).get("order") == n, "%s.json is layer %d" % (b, n), fails)
    cb = json.loads((DATA / "central_bank.json").read_text(encoding="utf-8"))
    st = cb["series_v04"].get("settlement_total") or {}
    check(st.get("source_id") == "TOTAL_SETTLEMENT_BALANCES" and (st.get("break") or {}).get("date") == "2026-11-04", "daily total with RTR break published", fails)
    for lbl in ("Caja del Tesoro fuera del BoC", "Caja total del Tesoro", "Repos RG vivos", "Variación neta diaria = colocado − vencido", "Presión repo CAD overnight",
                "Transmisión por precio", "mensual · referencia"):
        check(lbl in HTML, "panel label «%s»" % lbl, fails)
    check("reserves_on_bank_books" not in HTML and "borrowings_interbank" not in HTML, "retired cards gone from the panel", fails)
    i1, i2, i3, i4 = (HTML.index("layerHdr(%d," % n) for n in (1, 2, 3, 4))
    check(i1 < i2 < i3 < i4, "panel shows the four layers in order", fails)


def main():
    fails = []
    for t in (test_config, test_real_calendars, test_price_volume_rules, test_contradice_lowers_confidence, test_vintages, test_outputs):
        t(fails)
    print("fails=%d" % len(fails))
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
