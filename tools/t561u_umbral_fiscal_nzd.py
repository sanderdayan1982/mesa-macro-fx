"""t561u (orden de Sander, 6-dic-2026) · NZD · umbral A fiscal: ±0,5 σ expansiva de la suma de 4 semanas frente al fijo de ±1.000 m.
Escribe validation/nzd_fiscal_threshold.csv (semana a semana: suma 4 s, umbral σ, dirección con cada umbral) y
validation/nzd_fiscal_threshold_episodios.csv (episodios conocidos: cierre del año fiscal de la Corona el 30-jun —
The Treasury, Financial Statements of the Government «Year Ended 30 June», https://www.treasury.govt.nz/publications/financial-statements-government —
y días de impuesto provisional 28-ago, 15-ene, 7-may y de la opción ratio 28-jun/28-oct/28-feb, config calendar.tax_dates, fuente ird.govt.nz).
Uso: python tools/t561u_umbral_fiscal_nzd.py"""
import csv
import json
import os
import sys
from collections import Counter
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import blocks_nzd_t557u as T  # noqa: E402

cfg = json.load(open(os.path.join(ROOT, "config/nzd.json"), encoding="utf-8"))
fc = cfg["t557u"]["a_direction_cuts"]["fiscal"]
FIX = float(fc["threshold_m"])
rows = list(csv.reader(open(os.path.join(ROOT, "history/nzd/t557u_govt_cash_influence_residual_weekly.csv"), encoding="utf-8")))[1:]
weekly = [(d, float(v)) for d, v in rows if v not in ("", None)]
path = T.fiscal_sigma_path(weekly, float(fc["k_sigma"]), int(fc["min_weeks"]))
for r in path:
    v = r["sum4"]
    r["direction_fixed_1000"] = "INYECTA" if v > FIX else "DRENA" if v < -FIX else "ESTABLE"
EN = {"INYECTA": "INJECTION", "DRENA": "DRAIN", "ESTABLE": "NEUTRAL", None: "NO THRESHOLD"}
out = os.path.join(ROOT, "validation/nzd_fiscal_threshold.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["week_end", "sum_4w_m", "n_sums", "threshold_sigma_m", "direction_sigma", "direction_fixed_1000", "changes"])
    for r in path:
        w.writerow([r["date"], r["sum4"], r["n"], r["threshold"], EN[r["direction"]], EN[r["direction_fixed_1000"]],
                    "yes" if r["direction"] and r["direction"] != r["direction_fixed_1000"] else "no"])
ok = [r for r in path if r["direction"]]
c_sig, c_fix = Counter(EN[r["direction"]] for r in ok), Counter(EN[r["direction_fixed_1000"]] for r in ok)
td = cfg["calendar"]["tax_dates"]
mmdd = sorted(set(td["provisional_tax_standard"] + td["provisional_tax_ratio"]))
ep = []
for r in ok:
    we = date.fromisoformat(r["date"])
    ws = we - timedelta(days=6)
    tags = []
    for y in {ws.year, we.year}:
        for md in ["06-30"] + mmdd:
            d = date(y, int(md[:2]), int(md[3:]))
            if ws <= d <= we:
                tags.append(("cierre año fiscal 30-jun" if md == "06-30" else "impuesto provisional %s" % md) + " %d" % y)
    if tags:
        ep.append((r, "; ".join(sorted(set(tags)))))
out2 = os.path.join(ROOT, "validation/nzd_fiscal_threshold_episodios.csv")
with open(out2, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["week_end", "episode", "sum_4w_m", "threshold_sigma_m", "direction_sigma", "direction_fixed_1000", "changes", "source"])
    for r, t in ep:
        w.writerow([r["date"], t, r["sum4"], r["threshold"], EN[r["direction"]], EN[r["direction_fixed_1000"]],
                    "yes" if r["direction"] != r["direction_fixed_1000"] else "no",
                    "Treasury FSG (año fiscal 1-jul→30-jun)" if "30-jun" in t else "IRD, fechas de impuesto provisional (config calendar.tax_dates)"])
chg = sum(1 for r, _ in ep if r["direction"] != r["direction_fixed_1000"])
summ = {"weeks_with_threshold": len(ok), "first": ok[0]["date"] if ok else None, "last": path[-1]["date"],
        "threshold_sigma_now_m": path[-1]["threshold"], "threshold_fixed_m": FIX,
        "sigma_threshold_min_max_m": [min(r["threshold"] for r in ok), max(r["threshold"] for r in ok)],
        "counts_sigma": dict(c_sig), "counts_fixed_1000": dict(c_fix),
        "weeks_changing": sum(1 for r in ok if r["direction"] != r["direction_fixed_1000"]),
        "episode_weeks": len(ep), "episode_weeks_changing": chg}
json.dump(summ, open(os.path.join(ROOT, "validation/nzd_fiscal_threshold_resumen.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
