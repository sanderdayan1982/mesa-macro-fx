"""GBP t606u: provisional Exchequer residual between two Weekly Report editions. Context only: it never votes.

estimate = piece 2 (net Treasury financing of the sessions already settled since the last official Wednesday, own calculation · DMO method,
no coupons) + piece 1 (fiscal_flow_ex_financing_weekly of the last official week, assumed equal). Unsettled sessions add 0: nothing is imputed.
Every Weekly Report edition closes its week and the error (official − estimate) goes to history/gbp/exchequer_residual_provisional_errors.csv."""
import csv
import os
from datetime import date, timedelta

KEY = "exchequer_residual_provisional"
ERRORS_FILE = "exchequer_residual_provisional_errors.csv"
FIELDS = ["week", "estimate_m", "official_m", "error_m", "sign_hit", "piece2_m", "piece1_m", "piece1_week", "origin"]
MONTHS = {"es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
          "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}


def _sign(value):
    return (value > 0) - (value < 0)


def _day(text, lang):
    day = date.fromisoformat(text)
    return ("%d-%s" if lang == "es" else "%d %s") % (day.day, MONTHS[lang][day.month - 1])


def _amount(value, lang):
    """Signed whole £mn with the language's separators (− for negative, + for positive)."""
    number = int(abs(value) + 0.5)
    text = format(number, ",")
    if lang == "es":
        text = text.replace(",", ".")
    return "0" if number == 0 else ("−" if value < 0 else "+") + text


def _hist(card):
    return dict(zip(card.get("history", {}).get("dates", []), card.get("history", {}).get("values", [])))


def reconstruct(residual, financing, flow_ex, weeks=None):
    """Weekly estimate rebuilt with the same method: financing of the week + piece 1 of the previous official week (never the week's own piece 1).
    Returns (rows, unmeasurable): weeks whose previous week has no piece 1 are listed apart and never imputed."""
    rows, skipped = [], []
    for week in sorted(set(residual) & set(financing)):
        previous = (date.fromisoformat(week) - timedelta(days=7)).isoformat()
        if previous not in flow_ex:
            skipped.append(week)
            continue
        estimate = round(financing[week] + flow_ex[previous], 6)
        error = round(residual[week] - estimate, 6)
        rows.append({"week": week, "estimate_m": estimate, "official_m": residual[week], "error_m": error,
                     "sign_hit": int(_sign(estimate) == _sign(residual[week])), "piece2_m": financing[week],
                     "piece1_m": flow_ex[previous], "piece1_week": previous})
    return rows, skipped


def aggregates(rows):
    if not rows:
        return {"weeks_measured": 0, "mean_abs_error_m": None, "max_abs_error_m": None, "max_abs_error_week": None,
                "sign_hit_pct": None, "mean_abs_official_m": None, "mean_abs_error_pct_of_official": None}
    n = len(rows)
    mean_error = sum(abs(r["error_m"]) for r in rows) / n
    mean_official = sum(abs(r["official_m"]) for r in rows) / n
    worst = max(rows, key=lambda r: abs(r["error_m"]))
    return {"weeks_measured": n, "mean_abs_error_m": round(mean_error, 3),
            "max_abs_error_m": round(abs(worst["error_m"]), 3), "max_abs_error_week": worst["week"],
            "sign_hit_pct": round(100 * sum(r["sign_hit"] for r in rows) / n, 1),
            "mean_abs_official_m": round(mean_official, 3),
            "mean_abs_error_pct_of_official": round(100 * mean_error / mean_official) if mean_official else None}


def _load(path):
    if not path or not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["week"]: row for row in csv.DictReader(handle)}


def _number(row):
    out = dict(row)
    for key in ("estimate_m", "official_m", "error_m", "piece2_m", "piece1_m"):
        out[key] = float(out[key])
    out["sign_hit"] = int(out["sign_hit"])
    return out


def measured_history(spec, rows, hist_dir):
    """Recorded weeks are never overwritten: a closed week keeps the estimate it was measured with."""
    path = os.path.join(hist_dir, ERRORS_FILE) if hist_dir else None
    stored = _load(path)
    cutoff = spec["reconstructed_through"]["value"]
    for row in rows:
        if row["week"] not in stored:
            stored[row["week"]] = dict(row, origin="reconstruida" if row["week"] <= cutoff else "medida")
    if path:
        os.makedirs(hist_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            for week in sorted(stored):
                writer.writerow({key: stored[week][key] for key in FIELDS})
    return [_number(stored[week]) for week in sorted(stored)]


def provisional_card(cfg, fiscal, residual, financing, flow_ex):
    """Estimate for the weeks after the last official Wednesday; None while piece 1 of that week is not available."""
    spec = cfg["t606u"]["provisional"]
    official = residual.get("date")
    piece1 = flow_ex.get("value") if flow_ex.get("date") == official else None
    if not official or piece1 is None:
        return None
    windows = [w for w in (fiscal.get("_financing_validation") or []) + (fiscal.get("_open_weeks") or []) if w["date"] > official]
    windows = sorted({w["date"]: w for w in windows}.values(), key=lambda w: w["date"])
    if not windows:
        return None
    expected = sum(w["expected_sessions"] for w in windows)
    cash = {d: v for w in windows for d, v in w.get("session_cash", {}).items()}
    if len(windows) == 1 and w_full(windows[0]):
        piece2 = windows[0]["net_financing_cash"]
    else:
        piece2 = round(sum(cash.values()), 6)
    value = round(piece2 + piece1, 6)
    covered = len(cash)
    day = max(cash) if cash else official
    card = {"key": KEY, "label": spec["label_en"], "label_en": spec["label_en"], "label_es": spec["label_es"],
            "method_en": spec["method_en"], "method_es": spec["method_es"], "unit": cfg["units"]["balance_sheet"], "frequency": "daily",
            "status": "reference", "calendar_status": "reference", "value": value, "date": day, "piece2": piece2, "piece1": piece1,
            "piece1_week": official, "sessions": "%d de %d" % (covered, expected), "sessions_covered": covered, "sessions_expected": expected,
            "sessions_es": "%d de %d" % (covered, expected), "sessions_en": "%d of %d" % (covered, expected),
            "display_only": True, "votes": False, "origin": spec["origin"],
            "history": {"dates": [day], "values": [value]}}
    for lang in ("es", "en"):
        card["line_" + lang] = spec["text"][lang]["line"].format(value=_amount(value, lang), sessions=card["sessions_" + lang], week=_day(official, lang))
    return card


def w_full(window):
    return window.get("net_financing_cash") is not None and len(window.get("session_cash", {})) == window["expected_sessions"]


def display_rows(spec, residual_card, financing_card, record, skipped):
    """One row per week of the common history for the panel table: measured weeks as recorded, unmeasurable ones with the reason, never filled."""
    residual, financing = _hist(residual_card), _hist(financing_card)
    by_week = {r["week"]: r for r in record}
    rows = []
    for week in sorted(set(residual) & set(financing)):
        if week in by_week:
            r = by_week[week]
            rows.append({"week": week, "estimate_m": r["estimate_m"], "official_m": residual[week], "error_m": r["error_m"],
                         "sign_hit": bool(r["sign_hit"]), "status": r["origin"]})
        elif week in skipped:
            rows.append({"week": week, "estimate_m": None, "official_m": residual[week], "error_m": None, "sign_hit": None,
                         "status": "no_medible", "reason_es": spec["unmeasurable_reason_es"], "reason_en": spec["unmeasurable_reason_en"]})
    return rows


def attach(cfg, fiscal, hist_dir=None):
    spec = cfg["t606u"]["provisional"]
    derived = fiscal["derived"]
    residual, financing = derived.get("exchequer_residual_weekly", {}), derived.get("net_treasury_financing_weekly", {})
    flow = derived.get("fiscal_flow_ex_financing_weekly", {})
    rows, skipped = reconstruct(_hist(residual), _hist(financing), _hist(flow))
    record = measured_history(spec, rows, hist_dir)
    table = {"label_en": spec["error_label_en"], "label_es": spec["error_label_es"], "origin": spec["origin"],
             "unmeasurable_weeks": skipped, "weeks": record, **aggregates(record)}
    table["rows"] = display_rows(spec, residual, financing, record, skipped)
    fiscal["provisional_error"] = table
    card = provisional_card(cfg, fiscal, residual, financing, flow)
    if card:
        derived[KEY] = card
    elif "_financing_validation" in fiscal or "_open_weeks" in fiscal:
        derived.pop(KEY, None)  # the DMO weekly build ran and the estimate is not available: nothing is carried over
    # otherwise (a lane without the DMO build) the previous card copied by the run stays as it was
