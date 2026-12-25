"""AUD technical fixes: A3 blank sf_repos_margin, net issuance bulletin key, banking generated_at."""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path

from . import blocks_aud
from . import blocks_aud_t526u as T6
from . import liquidity_reporter as LR
from . import publish_clean
from .blocks import now_iso

ROOT = Path(__file__).resolve().parents[1]


def _cfg():
    return json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))


def _aud_cb_data():
    cfg = _cfg()
    ids = {k: cfg["blocks"]["central_bank"]["series"][k]["id"] for k in
           ("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb")}
    data = {
        "AESAT": [("2026-12-20", 160000.0), ("2026-12-21", 168140.0)],
        ids["sf_repos_surplus_rate"]: [("2026-08-31", 3868.0)],
        ids["sf_repos_margin"]: [("2026-08-13", 1.0)],
        ids["omo_repos_absorb"]: [("2026-08-13", 24.0)],
        "_rba_missing": set(),
    }
    return cfg, ids, data


def test_sf_repos_margin_blank_is_no_data(fails):
    cfg, ids, data = _aud_cb_data()
    spec = cfg["blocks"]["central_bank"]["series"]["sf_repos_margin"]
    if spec.get("blank_policy") != "no_data":
        fails.append("config/aud.json sf_repos_margin.blank_policy debe ser no_data")
    if cfg["blocks"]["central_bank"]["series"]["omo_repos_absorb"].get("blank_policy") == "no_data":
        fails.append("omo_repos_absorb no debe cambiar de política")
    E = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {},
                            cfg["blocks"]["central_bank"]["thresholds"],
                            zero_if_empty=("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb"))
    margin = E["sf_repos_margin"]
    if margin.get("value") is not None or margin.get("status") != "unavailable":
        fails.append("sf_repos_margin vacío no puede publicarse como 0 FRESCA: %s" % {k: margin.get(k) for k in ("value", "status")})
    if ids["sf_repos_margin"] not in (margin.get("withheld_cause") or "") or "2026-08-13" not in (margin.get("withheld_cause") or ""):
        fails.append("sf_repos_margin retenido debe citar AORRLFPR y el último dato 2026-08-13")
    absorb = E["omo_repos_absorb"]
    if (absorb.get("value"), absorb.get("status")) != (0.0, "fresh"):
        fails.append("omo_repos_absorb vacío conserva la convención A3 de cero")
    withheld = publish_clean.clean_block("central_bank", {"series": E})
    if "sf_repos_margin" in E or not any(x["key"] == "sf_repos_margin" for x in withheld):
        fails.append("la publicación debe retirar sf_repos_margin a quality.withheld")


def test_sf_repos_margin_present_on_latest_day(fails):
    cfg, ids, data = _aud_cb_data()
    data[ids["sf_repos_margin"]] = [("2026-08-13", 1.0), ("2026-12-21", 12.0)]
    E = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {},
                            cfg["blocks"]["central_bank"]["thresholds"],
                            zero_if_empty=("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb"))
    margin = E["sf_repos_margin"]
    if margin.get("value") != 12.0 or margin.get("status") == "unavailable":
        fails.append("un uso real de AORRLFPR el último día A3 debe conservarse")


def test_build_central_bank_survives_missing_or_none_margin(fails):
    cfg = _cfg()
    data = {"AESAT": [("2026-12-21", 168140.0)]}
    try:
        cb = blocks_aud.build_central_bank(cfg, data, None)
    except Exception as e:  # noqa: BLE001 — the assertion is that this path does not raise
        fails.append("build_central_bank no debe fallar si sf_repos_margin falta o es None: %s" % e)
        return
    e = (cb.get("series") or {}).get("sf_repos_margin") or {}
    if e.get("value") == 0.0 and e.get("status") == "fresh":
        fails.append("sin serie AORRLFPR no se fabrica value 0.0 fresh")
    cfg2 = copy.deepcopy(cfg)
    del cfg2["blocks"]["central_bank"]["series"]["sf_repos_margin"]
    try:
        blocks_aud.build_central_bank(cfg2, data, None)
    except Exception as e:  # noqa: BLE001
        fails.append("build_central_bank no debe fallar si sf_repos_margin no está en E: %s" % e)


def _fi_blocks(ni_key, ni_val):
    cb = {
        "series": {
            "es_balances_daily": {"value": 168140.0, "date": "2026-12-21", "change_abs": 2032.0},
            "aud_investments": {"value": 300000.0, "change_abs": -1740.0},
            "government_account": {"value": 69540.0, "date": "2026-12-16"},
        },
        "derived": {"omo_outstanding": {"value": 47800.0, "change_abs": 2900.0}},
    }
    derived = {"fiscal_flow_weekly": {"value": -210.0}}
    if ni_key:
        derived[ni_key] = {"value": ni_val, "date": "2026-12-22"}
    fi = {"series": {}, "derived": derived}
    return cb, fi, {}


def test_aud_bulletin_reads_private_net_issuance(fails):
    cb, fi, reg = _fi_blocks("net_issuance_private_5d", 6054.77)
    es = LR._build_aud(cb, fi, reg)["treasury_message"]
    en = LR._build_aud_en(cb, fi, reg)["treasury_message"]
    if "sin dato" in es.split("emisión neta")[-1][:80]:
        fails.append("boletín ES sigue sin dato de emisión neta: %s" % es)
    if "+6,05" not in es:
        fails.append("boletín ES debe mostrar +6,05 mm a partir de 6054,77: %s" % es)
    if "no data" in en.split("net issuance")[-1][:80]:
        fails.append("boletín EN sigue no data de net issuance: %s" % en)
    if "+6.05" not in en:
        fails.append("boletín EN debe mostrar +6.05 bn a partir de 6054.77: %s" % en)
    cb, fi, reg = _fi_blocks("net_issuance_5d", 1000.0)
    fi["derived"]["net_issuance_private_5d"] = {"value": 6054.77}
    es = LR._build_aud(cb, fi, reg)["treasury_message"]
    if "+1,00" not in es:
        fails.append("si existe net_issuance_5d debe preferirse al fallback: %s" % es)
    cb, fi, reg = _fi_blocks(None, None)
    es = LR._build_aud(cb, fi, reg)["treasury_message"]
    en = LR._build_aud_en(cb, fi, reg)["treasury_message"]
    if "sin dato" not in es or "no data" not in en:
        fails.append("sin ninguna clave de emisión neta el boletín debe seguir diciendo sin dato / no data")


def test_banking_generated_at_is_now(fails):
    cfg = _cfg()
    frozen = "2026-12-03T01:51:54+00:00"
    before = datetime.now(timezone.utc).replace(microsecond=0)
    out = T6.banking(cfg, {"generated_at": frozen, "history": {}}, {"series": {}, "derived": {}}, {}, [])
    after = datetime.now(timezone.utc).replace(microsecond=0)
    got = out.get("generated_at")
    if got == frozen:
        fails.append("banking.json no puede conservar generated_at congelado en 2026-12-03")
    try:
        ts = datetime.fromisoformat(got)
    except Exception:
        fails.append("generated_at no es ISO UTC: %r" % got)
        return
    if ts.tzinfo is None:
        fails.append("generated_at debe llevar zona UTC")
        return
    ts = ts.astimezone(timezone.utc)
    if ts < before or ts > after:
        fails.append("generated_at %s fuera de la ventana de generación %s … %s" % (got, before.isoformat(), after.isoformat()))
    if got != now_iso() and abs((datetime.fromisoformat(now_iso()) - ts).total_seconds()) > 2:
        fails.append("generated_at debe usar el mismo reloj UTC que los demás bloques")


def main() -> int:
    fails = []
    test_sf_repos_margin_blank_is_no_data(fails)
    test_sf_repos_margin_present_on_latest_day(fails)
    test_build_central_bank_survives_missing_or_none_margin(fails)
    test_aud_bulletin_reads_private_net_issuance(fails)
    test_banking_generated_at_is_now(fails)
    for failure in fails:
        print("FAIL", failure)
    print("tests_aud_tech_fixes: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
