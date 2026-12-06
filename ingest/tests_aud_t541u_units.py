"""t541u · orden expresa de Sander 6-dic-2026: M3 se expresa en miles de millones de AUD según RBA D3."""
from __future__ import annotations

import json
from pathlib import Path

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
    for failure in fails:
        print("FAIL", failure)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
