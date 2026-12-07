"""The OMO flag follows the change in share even when the stock is constant."""
import json
from datetime import date, timedelta
from pathlib import Path

from . import blocks_nzd as B
from .ops_nzd_t557u import ROOT

ROOT = Path(ROOT)
CFG = json.loads((ROOT / "config/nzd.json").read_text())
RULE = CFG["t565u"]["omo_reliance_rising"]
FLAG = "OMO_RELIANCE_RISING"
METRIC = "omo_reliance_share_change_20d"


def synthetic(first, middle, last):
    days = [(date(2026, 10, 1) + timedelta(days=i)).isoformat() for i in range(RULE["sessions"] + 1)]
    return B.build_central_bank(CFG, {"D12:settlement_cash": list(zip(days, [first] + [middle] * (len(days) - 2) + [last])),
                                     "D3:rr_omo_outstanding": [(d, 9000) for d in days]})


def main():
    cases = ((15000, 15000, 18000, False), (18000, 18000, 15000, True), (50000, 20000, 45000, False))
    for first, middle, last, expected in cases:
        result = synthetic(first, middle, last)
        share = result["derived"]["omo_reliance_share"]
        change = result["derived"][METRIC]
        assert change["value"] == round(round(9000 / last, 4) - round(9000 / first, 4), 4)
        assert change["date"] == share["date"] and change["origin"] == RULE["origin"]
        assert change["window"] == f'{RULE["sessions"]}d'
        assert (FLAG in result["signals"]["flags"]) == expected
        if first < 20000:
            assert share["level"] != "SAFE"
    cb = json.loads((ROOT / "data/nzd/central_bank.json").read_text())
    regime = json.loads((ROOT / "data/nzd/regime.json").read_text())
    share = cb["derived"]["omo_reliance_share"]
    change = cb["derived"][METRIC]
    assert change["date"] == share["date"] and change["origin"] == RULE["origin"]
    assert change["window"] == f'{RULE["sessions"]}d'
    trail = share["sparkline"]
    assert change["value"] == round(trail[-1] - trail[-1 - RULE["sessions"]], 4)
    should_flag = change["value"] > 0 and share["level"] != "SAFE"
    assert (FLAG in cb["signals"]["flags"]) == (FLAG in regime["flags"]) == should_flag
    print(f"OMO: cambio publicado {change['value']:+.4f} al {change['date']}, bandera {should_flag}")


if __name__ == "__main__":
    main()
