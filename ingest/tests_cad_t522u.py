"""t522u (orden de Sander 6-dic-2026) · CAD · salida de ESTRÉS.

Se baja a FRICCIÓN si media5 ≤ p90 o el dato del día ≤ p80 de la era (sin mirar adelante).
Caso 04→05-nov-2025: el 04 sale ESTRÉS y el 05 sale FRICCIÓN."""
from __future__ import annotations

import csv
import json
import os

from . import funding_cad as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))
H = os.path.join(ROOT, "history", "cad")


def hist(i, end=None):
    return [(r[0], float(r[1])) for r in csv.reader(open(os.path.join(H, i + ".csv")))
            if r and r[0] != "date" and r[1] not in ("", None) and (end is None or r[0] <= end)]


def main() -> int:
    fails = []
    fs = CFG["blocks"]["rates"]["funding_stress"]
    ex = fs.get("stress_exit") or {}
    if "t522u" not in str(ex.get("order", "")) or "p80" not in (ex.get("rule") or "") or not ex.get("origin"):
        fails.append("config: falta funding_stress.stress_exit con origin (t522u)")
    ops = list(csv.DictReader(open(os.path.join(H, "groups", "TERM_REPO_RESULTS.csv"), encoding="utf-8")))
    res = dict(hist("REAL_TIME_RAIL_AMOUNT"))
    resd = [(d, v + res.get(d, 0.0)) for d, v in hist("ACTUAL")]
    lo = CFG["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    rows = F.path(fs, hist("AVG.INTWO"), hist("V39079"), hist("OPERATING.BAND.LO"), hist("V39078"),
                  hist("SPRA_OUT"), ops, resd, lo, end="2026-12-03")
    lv = {r["date"]: r["level"] for r in rows}
    if lv.get("2025-11-04") != "STRESS":
        fails.append("04-nov-2025 debería ser ESTRÉS, es %s" % lv.get("2025-11-04"))
    if lv.get("2025-11-05") != "WATCH":
        fails.append("05-nov-2025 debería ser FRICCIÓN, es %s" % lv.get("2025-11-05"))
    st = [r["date"] for r in rows if r["level"] == "STRESS"]
    if len(st) != 29:
        fails.append("días ESTRÉS en la era %d, se esperaban 29" % len(st))
    for d in ("2025-11-06", "2026-03-30", "2026-04-20", "2026-07-07"):
        if lv.get(d) == "STRESS":
            fails.append("%s (dato del día ≤ p80) no puede seguir en ESTRÉS" % d)
    if lv.get("2026-12-03") != "WATCH":
        fails.append("03-dic-2026 debe seguir FRICCIÓN, es %s" % lv.get("2026-12-03"))
    if lv.get("2026-07-31") != "STRESS" or lv.get("2026-08-07") != "STRESS":
        fails.append("31-jul y 07-ago-2026 deben seguir ESTRÉS: %s / %s" % (lv.get("2026-07-31"), lv.get("2026-08-07")))
    for x in fails:
        print("FAIL", x)
    print("tests_cad_t522u: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
