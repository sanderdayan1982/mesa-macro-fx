"""t519u / t520u (órdenes de Sander 6-dic-2026) · CAD · tres arreglos con método.

1 · Coherencia de la prime con el objetivo: caso real 02-dic-2026 4,45 / 2,50 → retenida (quality.json retenidas con su causa);
    caso sano 25-nov-2026 4,70 / 2,50 → fresca.
2 · FUNDING STRESS: CORRA − objetivo, media 5 d, era 30-ene-2025, sin mirar adelante: 03-dic-2026 FRICCIÓN; episodio
    29-jul→07-ago-2026 ESTRÉS; ningún ESTRÉS con era_thin; etiqueta del bloque de tipos, escenario L4 y alerta «funding» = mismo nivel.
3 · Fases por anuncio y activo: 2026 → REPOSICION (no QE); QE / ESTABLE / QT en sus ventanas."""
from __future__ import annotations

import copy
import csv
import json
import os

from . import blocks as B
from . import engine as EN
from . import funding_cad as F
from . import publish_clean as PC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))
H = os.path.join(ROOT, "history", "cad")


def hist(i):
    return [(r[0], float(r[1])) for r in csv.reader(open(os.path.join(H, i + ".csv"))) if r and r[0] != "date" and r[1] not in ("", None)]


def main() -> int:
    fails = []
    # ── 1 · prime ──
    spec = CFG["blocks"]["banking"]["coherence_with_target"]["series"]["prime"]
    tgt = [("2026-10-28", 2.25), ("2026-10-29", 2.5), ("2026-11-25", 2.5), ("2026-12-02", 2.5)]
    bad = B.target_coherence(spec, [("2026-11-25", 4.70), ("2026-12-02", 4.45)], tgt)
    good = B.target_coherence(spec, [("2026-11-18", 4.70), ("2026-11-25", 4.70)], tgt)
    if not bad or bad["ok"] or bad["cause"] != "la fuente publica un valor incoherente con el objetivo (4,45 con objetivo 2,50)":
        fails.append("prime 02-dic 4,45/2,50 debería retenerse con la causa literal: %s" % bad)
    if not good or not good["ok"]:
        fails.append("prime 25-nov 4,70/2,50 debería ser fresca: %s" % good)
    chg = B.target_coherence(spec, [("2026-10-29", 4.45)], tgt)  # target changed that day → not withheld
    if not chg or not chg["ok"]:
        fails.append("prime con cambio de objetivo en los 7 días previos no debe retenerse: %s" % chg)
    blk = {"series": {"prime": {"label": "Prime rate", "source_id": "V80691311", "status": "incoherent", "date": "2026-12-02", "coherence": bad}}}
    w = PC.clean_block("banking", blk)
    if "prime" in blk["series"] or not w or w[0]["cause"] != bad["cause"]:
        fails.append("publish_clean no retiene la prime incoherente con su causa")
    q = json.load(open(os.path.join(ROOT, "data", "cad", "quality.json"), encoding="utf-8"))
    bk = json.load(open(os.path.join(ROOT, "data", "cad", "banking.json"), encoding="utf-8"))
    pr = [r for r in q.get("retenidas", []) if r.get("clave") == "prime"]
    if bk["series"].get("prime", {}).get("date") == "2026-12-02" or (not bk["series"].get("prime") and not pr):
        fails.append("data/cad: la prime del 02-dic no debe publicarse y debe estar en retenidas")
    # ── 2 · funding ──
    fs = CFG["blocks"]["rates"]["funding_stress"]
    ops = list(csv.DictReader(open(os.path.join(H, "groups", "TERM_REPO_RESULTS.csv"), encoding="utf-8")))
    res = dict(hist("REAL_TIME_RAIL_AMOUNT"))
    resd = [(d, v + res.get(d, 0.0)) for d, v in hist("ACTUAL")]
    lo = CFG["blocks"]["central_bank"]["thresholds"]["reserves"]["primary_absolute"]["boc_target_range"][0]
    rows = F.path(fs, hist("AVG.INTWO"), hist("V39079"), hist("OPERATING.BAND.LO"), hist("V39078"), hist("SPRA_OUT"), ops, resd, lo, end="2026-12-03")
    lv = {r["date"]: r["level"] for r in rows}
    if lv.get("2026-12-03") != "WATCH":
        fails.append("03-dic-2026 debería ser FRICCIÓN, es %s" % lv.get("2026-12-03"))
    for d in ("2026-07-31", "2026-08-04", "2026-08-05", "2026-08-06", "2026-08-07"):
        if lv.get(d) != "STRESS":
            fails.append("%s (episodio 29-jul→07-ago-2026) debería ser ESTRÉS, es %s" % (d, lv.get(d)))
    if any(r.get("era_thin") and r["level"] in ("STRESS", "CRISIS") for r in rows):
        fails.append("hay ESTRÉS/CRISIS con era_thin (< 120 días de era)")
    if fs["crisis"]["slf"]["active"] or fs["intervention"]["market_notice"]["active"]:
        fails.append("SLF y aviso de mercado deben estar inactivos (sin dato diario verificable)")
    rt = json.load(open(os.path.join(ROOT, "data", "cad", "rates.json"), encoding="utf-8"))
    f5 = rt["derived"].get("funding_stress_5d") or {}
    lvl = f5.get("level")
    if rt["signals"]["label"] != F.LABEL.get(lvl):
        fails.append("etiqueta del bloque de tipos %s ≠ nivel funding %s" % (rt["signals"]["label"], lvl))
    al = [a for a in rt["signals"]["alerts"] if a["metric"] == "funding_stress_5d"]
    if not al or al[0]["level"] != lvl:
        fails.append("alerta del bloque funding_stress_5d con nivel distinto")
    blocks = {"rates": rt}
    for r in CFG["alerts"]["rules"]:
        if r.get("category") == "funding":
            if r["metric"] != "rates.funding_stress_5d":
                fails.append("alerta %s no usa la medida nueva" % r["id"])
            hit = EN._rule_hit(r, blocks, {})
            exp = EN.LEVEL_RANK[lvl] >= EN.LEVEL_RANK[r["when"].split()[2]] if ">=" in r["when"] else lvl == r["when"].split()[2]
            if hit != exp:
                fails.append("alerta %s da %s y el nivel %s implica %s" % (r["id"], hit, lvl, exp))
    l4 = next(s for s in CFG["scenarios"]["items"] if s["id"] == "L4")
    req = l4["required"][0]
    if not req.startswith("rates.funding_stress_5d level"):
        fails.append("L4 no usa la medida nueva: %s" % req)
    elif EN._resolve_condition(req, blocks) != (EN.LEVEL_RANK[lvl] >= EN.LEVEL_RANK["STRESS"]):
        fails.append("L4 no coincide con el nivel del bloque de tipos")
    if CFG["regime"].get("stress_spread_metric") != "rates.funding_stress_5d":
        fails.append("la puerta de precio del régimen no lee rates.funding_stress_5d")
    for k in ("overnight_minus_deposit_bps", "overnight_minus_policy_bps"):
        if "level" in (rt["derived"].get(k) or {}):
            fails.append("rates.%s conserva un nivel (debe ser contexto)" % k)
    # ── 3 · fases ──
    ps = CFG["blocks"]["central_bank"]["derived"]["balance_sheet_phase"]
    for d, args, exp in (("2026-11-25", (0.57, 0.06, 9.5), "REPOSICION"), ("2020-06-03", (2.0, 0.0, 0.0), "QE"),
                         ("2023-05-03", (-0.8, 0.0, 0.0), "QT"), ("2022-01-05", (0.1, 0.0, 0.0), "ESTABLE"), ("2026-11-25", (-0.1, -0.1, -1.0), "ESTABLE")):
        got = B.phase_cad(ps, d, *args)[0]
        if got != exp:
            fails.append("fase %s %s → %s, se esperaba %s" % (d, args, got, exp))
    if any("bankofcanada.ca" not in x["origin"] for x in ps["phases"]):
        fails.append("cada fase debe citar el anuncio del Banco en su origin")
    cb = json.load(open(os.path.join(ROOT, "data", "cad", "central_bank.json"), encoding="utf-8"))
    if cb["derived"]["balance_sheet_phase"]["phase"] == "QE":
        fails.append("data/cad: la fase sigue siendo QE")
    for x in fails:
        print("FAIL", x)
    print("tests_cad_t519u_metodo: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
