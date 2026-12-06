"""t541u · orden expresa de Sander 6-dic-2026: M3 se expresa en miles de millones de AUD según RBA D3.
t545u · la serie FIRMMCRIN de RBA F1 se expresa en número de operaciones.
"""
from __future__ import annotations

import json
from pathlib import Path

from .blocks_aud import build_rates
from .blocks_aud_t526u import banking

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
    published = json.loads((ROOT / "data/aud/banking.json").read_text(encoding="utf-8"))
    spec = cfg["blocks"]["banking"]["series"]["m3_level"]
    built = banking(cfg, {}, {}, {spec["id"]: [("2026-07-31", 3497.2)]}, [])
    fails = []
    if spec.get("unit") != "AUD billions" or built["series"]["m3_level"]["unit"] != "AUD billions":
        fails.append("banking debe tomar la unidad de M3 de la configuración de la serie")
    if published["series"]["m3_level"]["unit"] != "AUD billions":
        fails.append("data/aud/banking.json: m3_level.unit debe ser AUD billions")

    key = "cash_market_transactions"
    unit = "número de operaciones"
    rates = cfg["blocks"]["rates"]
    spec = rates["series"][key]
    origin = spec.get("unit_origin") or ""
    if spec.get("unit") != unit:
        fails.append("config/aud.json: cash_market_transactions.unit debe ser número de operaciones")
    if "F1" not in origin or "FIRMMCRIN" not in origin:
        fails.append("config/aud.json: cash_market_transactions.unit_origin debe mencionar F1 y FIRMMCRIN")
    rates_cfg = {
        "currency": cfg["currency"],
        "blocks": {"rates": {"series": rates["series"], "thresholds": rates["thresholds"]}},
    }
    built_rates = build_rates(rates_cfg, {"FIRMMCRIN": [("2026-12-03", 10.0)]})
    if built_rates["series"][key]["unit"] != unit:
        fails.append("build_rates debe tomar la unidad de FIRMMCRIN de la configuración de la serie")
    published_rates = json.loads((ROOT / "data/aud/rates.json").read_text(encoding="utf-8"))
    if published_rates["series"][key]["unit"] != unit:
        fails.append("data/aud/rates.json: cash_market_transactions.unit debe ser número de operaciones")

    for failure in fails:
        print("FAIL", failure)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
