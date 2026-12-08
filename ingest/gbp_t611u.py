"""t611u (orden de Sander, 8-dic-2026) — GBP: etiquetas y estados descriptivos (2.1–2.4, tarjeta SONIA).

Nada de esto vota ni cambia el régimen: son textos y estados descriptivos sobre valores ya calculados.
  2.1 repo_dependence_ratio → elemento de contexto «HIGH (pNN de NNN semanas) · contexto, no tensión»; la bandera de contexto
      REPO_DEPENDENCE_HIGH va en signals.context_flags (no en signals.flags: sin efecto en el régimen).
  2.2 repo_maturities_next_4w → «STR/ILTR/CTRF que vencen en 4 semanas (bruto; se renueva por diseño, no es drenaje)».
  2.3 qt_pace → al lado, el cambio real de la última semana del préstamo del APF; «media de 26 semanas, no el ritmo actual».
  2.4 curve_10y_5y_bps → estado por nivel (config t611u.curve_states, mismos umbrales que hoy) y, aparte, el cambio del
      diferencial en 5 sesiones («se empina» / «se aplana» y su valor en pb).
  1.2 SONIA → «fuente gratuita: D+2 días hábiles (la publicación de D+1 es de pago)»."""
from __future__ import annotations


def _num_es(v: float, digits: int = 1) -> str:
    s = ("%+." + str(digits) + "f") % v
    return s.replace("-", "−").replace(".", ",")


def _num_en(v: float, digits: int = 1) -> str:
    return (("%+." + str(digits) + "f") % v).replace("-", "−")


def _context(e: dict, es: str, en: str) -> None:
    e["context_es"], e["context_en"] = es, en


def repo_dependence(cfg: dict, bank: dict) -> None:
    e = (bank.get("derived") or {}).get("repo_dependence_ratio")
    if not isinstance(e, dict) or e.get("value") is None:
        return
    high = e.get("level") in ("WATCH", "STRESS", "CRISIS")
    weeks = (e.get("thresholds") or {}).get("n") or str(e.get("window") or "").rstrip("w")
    pct = e.get("percentile")
    tag = "p%s de %s semanas" % (int(round(pct)) if pct is not None else "—", weeks)
    tag_en = "p%s of %s weeks" % (int(round(pct)) if pct is not None else "—", weeks)
    lv_es, lv_en = ("HIGH", "HIGH") if high else ("NORMAL", "NORMAL")
    e.pop("level", None)  # no longer a tension level (schema levels untouched): a context reading with its own badge
    e.update(level_es=lv_es, level_en=lv_en, role="context", display_only=True, votes=False,
             context_level="HIGH" if high else "NORMAL")
    _context(e, "%s (%s) · contexto, no tensión" % (lv_es, tag), "%s (%s) · context, not stress" % (lv_en, tag_en))
    sg = bank.setdefault("signals", {})
    sg["flags"] = [f for f in sg.get("flags", []) if not f.startswith("REPO_DEPENDENCE_")]
    sg["context_flags"] = (["REPO_DEPENDENCE_HIGH"] if high else [])
    sg["context_flags_note"] = cfg["t611u"]["repo_dependence"]["origin"]
    for a in sg.get("alerts", []) or []:
        if isinstance(a, dict) and a.get("metric") == "repo_dependence_ratio":
            a.update(level="HIGH" if high else "NORMAL", context=True)


def repo_maturities(bank: dict) -> None:
    e = (bank.get("derived") or {}).get("repo_maturities_next_4w")
    if not isinstance(e, dict):
        return
    e.update(label="STR/ILTR/CTRF maturing in 4 weeks (gross; rolled over by design, not a drain)",
             label_en="STR/ILTR/CTRF maturing in 4 weeks (gross; rolled over by design, not a drain)",
             label_es="STR/ILTR/CTRF que vencen en 4 semanas (bruto; se renueva por diseño, no es drenaje)",
             gross_total_of=["str", "iltr", "ctrf"])


def qt_pace(bank: dict) -> None:
    d = bank.get("derived") or {}
    e, raw = d.get("qt_pace"), d.get("qt_pace_weekly_raw")
    if not isinstance(e, dict):
        return
    e.update(label="QT pace = Δ APF loan · 26-week average, not the current pace",
             label_en="QT pace = Δ APF loan · 26-week average, not the current pace",
             label_es="Ritmo de QT = Δ préstamo del APF · media de 26 semanas, no el ritmo actual")
    if isinstance(raw, dict) and raw.get("value") is not None and raw.get("date"):
        bn = raw["value"] / 1000.0
        e["last_week_change"] = {"date": raw["date"], "value": raw["value"], "unit": raw.get("unit")}
        _context(e, "cambio real de la última semana del préstamo del APF: %s mm £ (%s)" % (("%.1f" % bn).replace("-", "−").replace(".", ","), raw["date"]),
                 "Actual change in the APF loan, last week: £%s bn (%s)" % (("%.1f" % bn).replace("-", "−"), raw["date"]))


def curve(cfg: dict, rates: dict) -> None:
    e = (rates.get("derived") or {}).get("curve_10y_5y_bps")
    if not isinstance(e, dict) or e.get("value") is None:
        return
    states = cfg["t611u"]["curve_states"]
    st = states["by_level"].get(e.get("level"))
    if st:
        e.update(curve_state=st["en"], curve_state_es=st["es"], curve_state_en=st["en"], curve_state_basis="level")
    h = e.get("history") or {}
    dates, vals = h.get("dates") or [], h.get("values") or []
    n = cfg["t611u"]["curve_move"]["sessions"]
    pts = [(d, v) for d, v in zip(dates, vals) if v is not None and d <= e["date"]]
    move_es = move_en = short_es = short_en = None
    if len(pts) > n:
        (d0, v0), (d1, v1) = pts[-1 - n], pts[-1]
        ch = round(v1 - v0, 2)
        word_es, word_en = ("se empina", "steepening") if ch > 0 else ("se aplana", "flattening") if ch < 0 else ("sin cambio", "unchanged")
        e["move_5s"] = {"sessions": n, "from_date": d0, "from_value": v0, "to_date": d1, "to_value": v1, "change_bps": ch,
                        "direction_es": word_es, "direction_en": word_en, "votes": False}
        from .source_regression import _day_es, _day_en
        short_es = "%s %s pb (%s frente a %s del %s)" % (word_es, _num_es(ch), ("%.2f" % v1).replace(".", ","), ("%.2f" % v0).replace(".", ","), _day_es(d0))
        short_en = "%s %s bp (%.2f vs %.2f on %s)" % (word_en, _num_en(ch), v1, v0, _day_en(d0))
        move_es, move_en = short_es + " en %d sesiones" % n, short_en + " over %d sessions" % n
        e["move_5s"].update(text_es=move_es, text_en=move_en)
    if st:
        # level and movement as separate parts (t617u/t618u): «STEEP · se aplana −1,9 pb (28,79 frente a 30,64 del 27-nov)»
        e.update(state_text_es=st["es"] + (" · " + short_es if short_es else ""), state_text_en=st["en"] + (" · " + short_en if short_en else ""))
        _context(e, "nivel y movimiento en %d sesiones: %s · descriptivo, no vota" % (n, e["state_text_es"]),
                 "Level and %d-session move: %s · descriptive, does not vote" % (n, e["state_text_en"]))
    sg = rates.get("signals") or {}
    if isinstance(sg.get("detail"), str) and st:
        import re
        sg["detail"] = re.sub(r"10Y−5Y [A-Z_ ]+?(?= ·|$)", "10Y−5Y %s" % e["state_text_en"], sg["detail"])


def sonia(rates: dict) -> None:
    e = (rates.get("series") or {}).get("overnight_rate")
    if isinstance(e, dict):
        _context(e, "fuente gratuita: D+2 días hábiles (la publicación de D+1 es de pago)",
                 "Free source: D+2 business days (the D+1 publication is for paying licensees)")


def apply(cfg: dict, blocks: dict) -> None:
    if not cfg.get("t611u"):
        return
    bank, rates = blocks.get("central_bank"), blocks.get("rates")
    if bank:
        repo_dependence(cfg, bank)
        repo_maturities(bank)
        qt_pace(bank)
    if rates:
        curve(cfg, rates)
        sonia(rates)
