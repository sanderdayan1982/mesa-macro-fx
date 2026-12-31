"""AUD false-data regressions (2026-12-28): empty A3 SF Repos at Margin stay null; TIB yields stay out of tb_wa_yield."""
from __future__ import annotations

import json
from pathlib import Path

from . import blocks_aud, ops_aud as A, publish_clean
from .providers_chf import xlsx_sheets

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb")


def _cfg():
    return json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))


def _cb_data(latest="2026-12-23"):
    cfg = _cfg()
    ids = {k: cfg["blocks"]["central_bank"]["series"][k]["id"] for k in KEYS}
    data = {
        "AESAT": [("2026-12-22", 169566.0), (latest, 170510.0)],
        ids["sf_repos_surplus_rate"]: [("2026-08-31", 3868.0)],
        ids["sf_repos_margin"]: [("2026-08-13", 1.0)],
        ids["omo_repos_absorb"]: [],
        "_rba_missing": set(),
    }
    return cfg, ids, data


def test_empty_a3_margin_is_null(fails):
    cfg, ids, data = _cb_data()
    E = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {},
                            cfg["blocks"]["central_bank"]["thresholds"],
                            zero_if_empty=KEYS)
    margin = E["sf_repos_margin"]
    if margin.get("value") is not None or margin.get("status") == "fresh" or margin.get("value") == 0.0:
        fails.append("celda A3 vacía de AORRLFPR no puede publicarse como 0: %s" % {k: margin.get(k) for k in ("value", "status", "date")})
    cause = margin.get("withheld_cause") or ""
    if ids["sf_repos_margin"] not in cause or "2026-08-13" not in cause:
        fails.append("sf_repos_margin retenido debe citar AORRLFPR y el último dato 2026-08-13: %s" % cause)
    absorb = E["omo_repos_absorb"]
    if (absorb.get("value"), absorb.get("status")) != (0.0, "fresh"):
        fails.append("omo_repos_absorb vacío no forma parte de este arreglo y debe seguir en 0 FRESCA")
    withheld = publish_clean.clean_block("central_bank", {"series": dict(E)})
    if not any(x["key"] == "sf_repos_margin" for x in withheld):
        fails.append("la publicación debe retirar sf_repos_margin cuando la celda A3 está vacía")


def test_published_margin_on_latest_a3_day_is_kept(fails):
    cfg, ids, data = _cb_data()
    data[ids["sf_repos_margin"]] = [("2026-08-13", 1.0), ("2026-12-23", 12.0)]
    E = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {},
                            cfg["blocks"]["central_bank"]["thresholds"],
                            zero_if_empty=KEYS)
    margin = E["sf_repos_margin"]
    if margin.get("value") != 12.0 or margin.get("status") == "unavailable":
        fails.append("un uso publicado de AORRLFPR el último día A3 debe conservarse: %s" % {k: margin.get(k) for k in ("value", "status", "date")})


def test_tib_excluded_from_tb_wa_yield(fails):
    recs = {
        "tb": [{"held": "2026-12-09", "settled": "2026-12-11", "amount allotted": 1_000_000_000.0,
                "weighted average issue yield": 4.4155625, "highest accepted yield": 4.42}],
        "tn": [],
        "tib": [{"held": "2026-12-10", "settled": "2026-12-14", "amount allotted": 150_000_000.0,
                 "weighted average issue yield": 2.31915, "highest accepted yield": 2.33}],
    }
    days = A.business_days("2026-12-09", "2026-12-11")
    iss = A.issuance_flows(recs, {}, days)
    tb_y = dict(iss["tb_wa_yield"])
    if tb_y.get("2026-12-09") != 4.4156:
        fails.append("tb_wa_yield 2026-12-09 debe ser el TB nominal 4.4156, no %s" % tb_y.get("2026-12-09"))
    if "2026-12-10" in tb_y:
        fails.append("tb_wa_yield no puede incluir el día TIB 2026-12-10: %s" % tb_y.get("2026-12-10"))
    if any(abs(v - 2.3192) < 1e-9 or abs(v - 2.31915) < 1e-9 for v in tb_y.values()):
        fails.append("el rendimiento real TIB 2.31915 no puede entrar en tb_wa_yield: %s" % tb_y)
    tail = dict(iss["tb_tail_bp"])
    if "2026-12-10" in tail:
        fails.append("tb_tail_bp ya filtraba kind==tb; el TIB no debe aparecer")


def test_live_aofm_tb_yield_excludes_tib314(fails):
    hx = ROOT / "history" / "aud"
    recs = {}
    for kind, fn in (("tb", "aofm_tb_issuance.xlsx"), ("tn", "aofm_tn_issuance.xlsx"), ("tib", "aofm_tib_issuance.xlsx")):
        recs[kind] = A.parse_transactions(xlsx_sheets((hx / fn).read_bytes())["Transactions"])
    last_tb = recs["tb"][-1]
    last_tib = recs["tib"][-1]
    if last_tb.get("held") != "2026-12-09" or last_tb.get("tender number") != "TB1736":
        fails.append("último TB AOFM debe ser TB1736 el 2026-12-09, no %s %s" % (last_tb.get("tender number"), last_tb.get("held")))
    if abs(float(last_tb.get("weighted average issue yield")) - 4.4155625) > 1e-9:
        fails.append("TB1736 WA yield oficial 4.4155625, no %s" % last_tb.get("weighted average issue yield"))
    if last_tib.get("held") != "2026-12-10" or last_tib.get("tender number") != "TIB314":
        fails.append("último TIB AOFM debe ser TIB314 el 2026-12-10, no %s %s" % (last_tib.get("tender number"), last_tib.get("held")))
    if abs(float(last_tib.get("weighted average issue yield")) - 2.31915) > 1e-9:
        fails.append("TIB314 WA yield oficial 2.31915, no %s" % last_tib.get("weighted average issue yield"))
    days = A.business_days("2026-10-01", "2026-12-11")
    iss = A.issuance_flows(recs, {"tb": [], "tib": []}, days)
    tb_y = dict(iss["tb_wa_yield"])
    if tb_y.get("2026-12-09") != 4.4156:
        fails.append("tb_wa_yield publicado debe cerrar en TB1736 4.4156 el 2026-12-09, no %s" % tb_y.get("2026-12-09"))
    mixed = ("2026-10-08", "2026-10-22", "2026-11-12", "2026-11-26", "2026-12-10")
    leaked = [d for d in mixed if d in tb_y]
    if leaked:
        fails.append("fechas TIB filtradas en tb_wa_yield: %s → %s" % (leaked, {d: tb_y[d] for d in leaked}))
    tib_yields = {round(float(r["weighted average issue yield"]), 4) for r in recs["tib"] if r.get("held") in mixed}
    if tib_yields & set(tb_y.values()):
        fails.append("rendimientos TIB presentes en tb_wa_yield: %s" % sorted(tib_yields & set(tb_y.values())))


def main() -> int:
    fails = []
    test_empty_a3_margin_is_null(fails)
    test_published_margin_on_latest_a3_day_is_kept(fails)
    test_tib_excluded_from_tb_wa_yield(fails)
    test_live_aofm_tb_yield_excludes_tib314(fails)
    for failure in fails:
        print("FAIL", failure)
    print("tests_aud_false_data_20261228: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
