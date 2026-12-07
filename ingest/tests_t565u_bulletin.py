"""Check published bulletin inputs without writing agent.json."""
import json
from pathlib import Path

from . import liquidity_reporter as LR

ROOT = Path(LR.ROOT)


def read(ccy, name):
    return json.loads((ROOT / "data" / ccy / f"{name}.json").read_text())


def main():
    for ccy in LR.CCYS:
        regime = read(ccy, "regime")["regimes"]
        bulletin = LR.build_for_ccy(ccy, root=ROOT, write_agent=False)
        for prefix, layer in (("cb", "central_bank"), ("treasury", "fiscal")):
            state = regime[layer].get("confirmed") or regime[layer]["regime"]
            expected = state if state in {"INJECTION", "DRAIN", "NEUTRAL"} else None
            assert bulletin[f"{prefix}_direction"] == expected, (ccy, layer)
            assert bulletin[f"{prefix}_direction_source"] == "regime_confirmed", (ccy, layer)
            assert "—" not in bulletin[f"{prefix}_message"], (ccy, layer, bulletin)
        if ccy in LR.BUILDERS_EN:
            english = LR.build_en_for_ccy(ccy, root=ROOT)
            assert all("—" not in msg and "sin dato" not in msg for msg in english.values()), english
        if ccy == "nzd":
            weekly_date = read(ccy, "fiscal")["derived"]["govt_cash_influence_residual"]["date"]
            assert bulletin["treasury_date"] >= weekly_date
            assert "Cuenta de la Corona" not in bulletin["treasury_message"]

    cb = {"series": {"settlement_cash_daily": {"value": 20000, "change_abs": -500}}}
    regimes = {"regimes": {"central_bank": {"confirmed": "NEUTRAL", "regime": "DRAIN"},
                           "fiscal": {"regime": "NO SIGNAL"}}}
    probe = LR._build_nzd(cb, {}, regimes)
    assert probe["cb_direction"] == "NEUTRAL"
    assert probe["treasury_direction"] is None and probe["treasury_direction_source"] == "regime_confirmed"
    assert probe["cb_date"] == "—" and "sin dato" in probe["cb_message"]
    assert "NZ$sin dato" not in probe["cb_message"] and "sin dato mm" not in probe["cb_message"]
    fallback = LR._build_nzd(cb, {}, {})
    assert fallback["cb_direction"] == "DRAIN" and fallback["cb_direction_source"] == "flow_fallback_no_regime"
    for builder in LR.BUILDERS_EN.values():
        messages = builder({}, {}, {})
        assert all("no data" in msg and "—" not in msg for msg in messages.values())
    print("Ocho boletines, gemelos CAD/AUD y sondas de régimen y ausencia de dato: OK")


if __name__ == "__main__":
    main()
