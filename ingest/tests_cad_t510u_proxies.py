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
    check(monthly == sorted(["V41552773", "v1304432223", "v1231415582", "V36717"]), "only the 4 block-B references are monthly (t514u: V36852 retired)", fails)
    for bn, k, sc in _all_ids(CFG):
        if sc.get("frequency") == "monthly":
            check(sc.get("role") == "reference_monthly", "%s.%s is a monthly reference" % (bn, k), fails)
    # t511u
    for bn in ("banking", "fiscal"):
        m = CFG["blocks"][bn]["layer_mix"]
        check(m["A"] == 0.85 and m["B"] == 0.15, "%s layer mix 0.85 A + 0.15 B" % bn, fails)
    check("bank_assets" not in CFG["blocks"]["banking"]["series"] and any(r["id"] == "V36852" for r in CFG["blocks"]["banking"]["retired"]), "V36852 retired (t514u), out of the block B volume calc", fails)
    check("TARGET" not in ids and "settlement_target" not in CFG["blocks"]["central_bank"].get("series_v04", {}), "TARGET retired", fails)
    sc = {s["id"]: s for s in CFG["scenarios"]["items"]}
    check(sc["L6"]["conditions"] == ["banking.transmission_signal == RED", "rates.corra_dispersion_bps level >= WATCH", "banking.volume_confirmation == CONTRADICE"] and sc["L6"]["min"] == 2,
          "L6: third condition is banking.volume_confirmation == CONTRADICE, min 2", fails)
    check(not any("fiscal_flow" in c or "mom_pct" in c for s in sc.values() for c in s["conditions"]), "no scenario votes with a CSV-RG daily derivative or a monthly series", fails)
    check("PENDIENTE DE DECISIÓN" not in CFG["blocks"]["banking"]["derived"]["transmission_signal"]["rule"], "block A rule approved (no pending mark)", fails)
    # t514u: GOCCADDEPTOT no longer downloaded (TOT = AP + BoC, calculated); checked in tests_cad_t514u_publish_rule
    new = {"GOCCADDEPAP", "DTBOCTOTUAW", "DTGOCTOTUAW", "DTGPTOTUAW", "TOTAL_SETTLEMENT_BALANCES", "REAL_TIME_RAIL_AMOUNT",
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
    check(B.confirm_state("ENDURECE", "FRENA", False) == "CONFIRMA", "ENDURECE vs FRENA → CONFIRMA", fails)
    check(B.confirm_state("ESTABLE", "FRENA", False) == "SIN CONTRADICCIÓN", "price ESTABLE → SIN CONTRADICCIÓN (not a confirmation)", fails)
    check(B.confirm_state("RELAJA", "ESTABLE", False) == "SIN CONTRADICCIÓN", "volume ESTABLE → SIN CONTRADICCIÓN", fails)
    check(B.confirm_state("INYECTA", "DRENA", False) == "CONTRADICE", "treasury weekly vs RG monthly opposite → CONTRADICE", fails)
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
    mix = blk["signals"]["mix"]
    if mix["b_current"]:
        check(abs(blk["signals"]["score"] - (0.85 * mix["score_a"] + 0.15 * mix["score_b"])) < 1e-6, "layer score = 0.85 A + 0.15 B when B is current", fails)
    else:
        check(blk["signals"]["score"] == mix["score_a"], "B past its calendar → its 0.15 goes back to A", fails)
    check("bank_assets" not in vc["per_series"], "V36852 not in the volume calc", fails)
    # ESTABLE price + any volume → SIN CONTRADICCIÓN, no flag, no confidence drop
    raw2 = dict(raw)
    for k, s in sc.items():
        if s.get("block") == "A":
            raw2[s["id"]] = [(d, 5.0) for d, _ in raw[s["id"]]]
    blk2 = B.build_banking(CFG, raw2, None, None)
    if blk2["derived"]["volume_confirmation"]["state"] != "SIN DATO NUEVO":
        check(blk2["derived"]["volume_confirmation"]["state"] == "SIN CONTRADICCIÓN" and not blk2["signals"]["flags"]
              and blk2["signals"]["confidence"] == blk2["signals"]["confidence_base"], "ESTABLE price: SIN CONTRADICCIÓN, no flag, no confidence drop", fails)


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
    check(bk["derived"]["volume_confirmation"]["state"] in B.CONFIRM_STATES, "banking.json publishes the volume confirmation state (4 states)", fails)
    fi = json.loads((DATA / "fiscal.json").read_text(encoding="utf-8"))
    check(fi["derived"]["rg_monthly_confirmation"]["state"] in B.CONFIRM_STATES, "fiscal.json publishes the RG monthly confirmation state", fails)
    check(all(fi["series"][k].get("badge") == "mensual · referencia" for k in ("rg_closing_balance", "rg_term_deposits", "rg_prudential_fund")), "RG CSV series are «mensual · referencia»", fails)
    # t514u (orden de Sander 5-dic-2026): the RG CSV daily derivatives are no longer published at all (stronger than «do not vote»)
    check(not any(k in fi["derived"] for k in ("reserve_impact_daily", "fiscal_flow_proxy_daily", "fiscal_flow_zscore", "fiscal_flow_7d_cum")), "RG CSV daily derivatives neither vote nor are published", fails)
    fm = fi["signals"]["mix"]
    check(fm["score_a"] is None or abs(fi["signals"]["score"] - (fm["score_a"] * (0.85 if fm["b_current"] else 1.0) + (0.15 * fm["score_b"] if fm["b_current"] else 0.0))) < 1e-6,
          "fiscal score = 0.85 × V36628 + 0.15 × RG (or V36628 alone when RG is past its calendar)", fails)
    check("settlement_target" not in HTML and (ROOT / "history" / "cad" / "_retiradas" / "settlement_target.csv").exists(), "TARGET card gone and its CSV in _retiradas", fails)
    check("bank_assets" not in bk["series"] and os.path.exists(os.path.join(ROOT, "history", "cad", "_retiradas", "V36852.csv")), "V36852 retired to _retiradas (t514u), not in banking.json", fails)
    check((ag.get("banking_volume_confirmation") or {}).get("state") == bk["derived"]["volume_confirmation"]["state"], "agent.json carries the same state", fails)
    for n, b in enumerate(("central_bank", "fiscal", "banking", "rates"), 1):
        check(json.loads((DATA / ("%s.json" % b)).read_text(encoding="utf-8")).get("layer", {}).get("order") == n, "%s.json is layer %d" % (b, n), fails)
    cb = json.loads((DATA / "central_bank.json").read_text(encoding="utf-8"))
    st = cb["series_v04"].get("settlement_total") or {}
    check(st.get("source_id") == "TOTAL_SETTLEMENT_BALANCES" and (st.get("break") or {}).get("date") == "2026-11-04", "daily total with RTR break published", fails)
    # t548u: los mismos siete rótulos, con su equivalente inglés exacto del panel
    for lbl in ("Treasury cash outside the BoC", "Total Treasury cash", "RG repos outstanding", "Daily net change = placements − maturities", "CAD overnight repo pressure",  # t548u
                "Price transmission", "monthly · reference"):  # t548u
        check(lbl in HTML, "panel label «%s»" % lbl, fails)
    check("reserves_on_bank_books" not in HTML and "borrowings_interbank" not in HTML, "retired cards gone from the panel", fails)
    i1, i2, i3, i4 = (HTML.index("layerHdr(%d," % n) for n in (1, 2, 3, 4))
    check(i1 < i2 < i3 < i4, "panel shows the four layers in order", fails)


def test_l6_condition(fails):
    from .engine import _resolve_condition
    mk = lambda st: {"banking": {"derived": {"volume_confirmation": {"state": st}}, "series": {}}}
    c = "banking.volume_confirmation == CONTRADICE"
    check(_resolve_condition(c, mk("CONTRADICE")) is True, "L6 condition true on CONTRADICE", fails)
    check(_resolve_condition(c, mk("SIN CONTRADICCIÓN")) is False, "L6 condition false on SIN CONTRADICCIÓN", fails)
    check(_resolve_condition(c, mk("SIN DATO NUEVO")) is None, "L6 condition has no data on SIN DATO NUEVO", fails)


def test_fiscal_divergente(fails):
    """t513u: fiscal CONTRADICE → FISCAL_DIVERGENTE + confidence −1 level, direction unchanged."""
    from datetime import date as _d, timedelta as _td
    import copy
    today = _d.today()
    wed = today - _td(days=(today.weekday() - 2) % 7 or 7)
    # weekly V36628 falls sharply at the last print (−Δ big → INYECTA)
    gcb = [((wed - _td(days=7 * (30 - i))).isoformat(), 100000.0 + (i % 3) * 500.0) for i in range(30)] + [(wed.isoformat(), 60000.0)]
    # RG monthly: total cash rises 20 % over 28 days → DRENA (opposite)
    d0 = today - _td(days=40)
    cb = [((d0 + _td(days=i)).isoformat(), 20000.0 if i < 10 else 24000.0) for i in range(0, 38)]
    rg = {"rg_closing_balance": cb, "rg_term_deposits": [(d, 1000.0) for d, _ in cb], "rg_prudential_fund": [(d, 20000.0) for d, _ in cb]}
    blk = B.build_fiscal(copy.deepcopy(CFG), {"V36628": gcb}, rg, None)
    rc = blk["derived"]["rg_monthly_confirmation"]
    sg = blk["signals"]
    if rc["state"] == "CONTRADICE":
        check("FISCAL_DIVERGENTE" in sg["flags"] and rc.get("flag") == "FISCAL_DIVERGENTE", "fiscal CONTRADICE raises FISCAL_DIVERGENTE", fails)
        check(sg["confidence"] != sg["confidence_base"] or sg["confidence_base"] == "baja", "fiscal CONTRADICE lowers the layer confidence one level", fails)
        check(sg["label"] in ("INJECTION", "NEUTRAL") and rc["weekly_direction"] == "INYECTA", "fiscal direction unchanged (still from V36628)", fails)
    else:
        check(rc["state"] == "SIN DATO NUEVO", "synthetic RG past its calendar can only be SIN DATO NUEVO, got %s" % rc["state"], fails)
    check(B.confirm_state("INYECTA", "DRENA", False) == "CONTRADICE", "INYECTA vs DRENA → CONTRADICE", fails)
    check(B.FISCAL_DIR_Z == 0.5 and B.FISCAL_RG_STABLE_PCT == 2.0, "approved fiscal thresholds (t513u)", fails)
    check("thresholds_t513u" in CFG["blocks"]["fiscal"], "fiscal thresholds written in config", fails)


def main():
    fails = []
    for t in (test_config, test_real_calendars, test_price_volume_rules, test_contradice_lowers_confidence, test_vintages, test_outputs, test_l6_condition, test_fiscal_divergente):
        t(fails)
    print("fails=%d" % len(fails))
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
