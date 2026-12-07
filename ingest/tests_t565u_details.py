"""Verify D3 labels/settlement, D12 imputation age and bilingual NZD calendar."""
import json
from datetime import datetime, timezone
from pathlib import Path

from . import engine, narrative
from .ops_nzd_t557u import ROOT, Raw

ROOT = Path(ROOT)
DATA = ROOT / "data/nzd"


def read(name):
    return json.loads((DATA / f"{name}.json").read_text())


def main():
    cfg = json.loads((ROOT / "config/nzd.json").read_text())
    series = read("central_bank")["series"]
    assert "solo NZGB" in series["bmls_holdings"]["label"]
    assert "NZGB only" in series["bmls_holdings"]["label_en"]
    assert "fecha de liquidación" in series["bond_repurchases"]["label"]
    assert "settlement date" in series["bond_repurchases"]["label_en"]
    raw = Raw(str(ROOT / "logs/nzd/raw"))
    assert ("2026-12-02", "2026-12-04", "2027-04-15", 100) in raw.repurchases()
    blf, d12 = series["blf_usage_daily"], series["settlement_cash_daily"]
    assert blf["date"] == d12["date"] and blf["age_days"] == d12["age_days"] > 0
    assert blf["value"] == 0
    now = datetime(2026, 12, 7, tzinfo=timezone.utc)
    calendar = engine._calendar_nzd(cfg, cfg["calendar"], now)
    blocks, regime, previous, _, alerts = narrative.load("nzd", ROOT)
    agent = narrative.build("nzd", blocks, regime, previous, previous["jefe"], calendar, alerts)
    items = agent["calendar_next"]
    ocr = next(event for event in items if event["date"] == "2026-12-09")
    assert all("14:00 NZT" in ocr[key] for key in ("title", "title_en"))
    tender = next(event for event in items if "NZDM bond tender" in event.get("title_en", ""))
    assert "14:00–14:30 NZT, results ~14:35" in tender["title_en"]
    assert "14:00–14:30 NZT, resultados ~14:35" in tender["title"]
    print("Rótulos, edad BLF y títulos del calendario NZD: OK")


if __name__ == "__main__":
    main()
