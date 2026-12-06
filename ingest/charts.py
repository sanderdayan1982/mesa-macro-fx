"""t550u (orden de Sander, 6-dic-2026): datos de la gráfica por tarjeta del CAD y del AUD.

Lee el campo `history` que escribe blocks.entry() (fechas y valores reales de la serie que usa el motor; nada
inventado ni interpolado) y añade `chart` = {momentum, trend}. La regla y su origen están en config/<ccy>.json
"charts". No recalcula valores ni toca ningún otro campo. Solo para monedas cuyo config trae "charts".
"""
from __future__ import annotations
import json
import os
from typing import Dict, List, Optional

STATES = ("GAINING", "FADING", "TURNING", "FLAT")
SECTIONS = ("series", "derived", "series_v04")


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


def noise_min(values: List[float], spec: dict) -> Optional[float]:
    """Percentil `percentile` de |Δ| (Δ ≠ 0) entre lecturas consecutivas de la propia ventana; None con < min_changes."""
    v = [x for x in values if x is not None]
    d = sorted(abs(b - a) for a, b in zip(v, v[1:]) if b != a)
    if len(d) < int(spec.get("min_changes", 8)):
        return None
    p = float(spec.get("percentile", 25)) / 100.0
    # interpolación lineal entre rangos (método «linear» de numpy, el de por defecto)
    k = (len(d) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(d) - 1)
    return round(d[lo] + (d[hi] - d[lo]) * (k - lo), 10)


def momentum(values: List[float], noise: Optional[float], readings: int = 5) -> Optional[str]:
    """Regla fija de config charts.momentum (orden t550u). None si no hay `readings` lecturas o si no aplica ninguno de
    los 4 estados (sin pastilla). Sin noise_min (< min_changes cambios) FLAT solo vale con los 4 cambios exactamente 0."""
    v = [x for x in values if x is not None][-readings:]
    if len(v) < readings:
        return None
    d = [b - a for a, b in zip(v, v[1:])]
    if all(x == 0 for x in d) or (noise is not None and all(abs(x) < noise for x in d)):
        return "FLAT"
    if _sign(d[-2]) != _sign(d[-1]):
        return "TURNING"
    s = {_sign(x) for x in d}
    if len(s) == 1 and 0 not in s:
        a = [abs(x) for x in d]
        if all(x < y for x, y in zip(a, a[1:])):
            return "GAINING"
        if all(x > y for x, y in zip(a, a[1:])):
            return "FADING"
    return None


def would_be_mixed(values: List[float], noise: Optional[float], readings: int = 5) -> bool:
    """Solo para el informe (propuesta MIXED, no aplicada): hay 5 lecturas y ningún estado aplica."""
    v = [x for x in values if x is not None]
    return len(v) >= readings and momentum(v, noise, readings) is None


def trend(values: List[float], state: Optional[str], readings: int = 5, periods: int = 3) -> Optional[List[float]]:
    """Pendiente por mínimos cuadrados de las últimas `readings` lecturas, prolongada `periods` periodos desde la última.
    None con menos de `readings` puntos o con TURNING."""
    v = [x for x in values if x is not None][-readings:]
    if len(v) < readings or state == "TURNING":
        return None
    n = len(v)
    xm, ym = (n - 1) / 2.0, sum(v) / n
    slope = sum((i - xm) * (y - ym) for i, y in enumerate(v)) / sum((i - xm) ** 2 for i in range(n))
    return [round(v[-1] + slope * k, 6) for k in range(1, periods + 1)]


def chart_for(e: dict, cfg: dict) -> Optional[dict]:
    h = e.get("history") or {}
    vals = h.get("values") or []
    if not vals:
        return None
    m = (cfg.get("charts") or {}).get("momentum") or {}
    t = (cfg.get("charts") or {}).get("trend") or {}
    r = int(m.get("readings", 5))
    nz = noise_min(vals, m.get("noise_min") or {})
    st = momentum(vals, nz, r)
    from .narrative import CHART_EN as GEN_EN
    out = {"momentum": st, "noise_min": nz, "readings": r, "trend": trend(vals, st, r, int(t.get("periods", 3)))}
    if st:
        out["momentum_en"] = GEN_EN["CHART_" + st]
    if out["trend"]:
        out["trend_label_en"] = GEN_EN["CHART_TREND_LABEL"]
    return out


def chart_text_en() -> dict:
    """Textos fijos de la gráfica, desde GEN_EN (orden t550u punto 2.7)."""
    from .narrative import CHART_EN as GEN_EN
    return {k: v for k, v in GEN_EN.items() if k.startswith("CHART_")}


def annotate_data_dir(data_dir: str, cfg: dict) -> Dict[str, int]:
    """Añade `chart` a cada entrada con history. Devuelve recuento por fichero."""
    if not (cfg.get("charts") or {}):
        return {}
    out = {}
    for fn in sorted(os.listdir(data_dir)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(data_dir, fn)
        try:
            with open(p, encoding="utf-8") as f:
                raw = f.read()
            d = json.loads(raw)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        n = 0
        ev = (cfg.get("charts") or {}).get("event_series") or {}
        blk = d.get("block") or fn[:-5]
        for sec in SECTIONS:
            for key, e in (d.get(sec) or {}).items():
                if isinstance(e, dict) and e.get("history"):
                    h = e["history"]
                    if not h.get("dates") or h["dates"][-1] != e.get("date") or h["values"][-1] != e.get("value"):
                        # the card's value/date is not the archive's last print (e.g. zero_if_empty fills a day without
                        # operations): a line would misstate it, so no history and no chart (config charts.exceptions says why)
                        e.pop("history", None)
                        e.pop("chart", None)
                        continue
                    c = chart_for(e, cfg)
                    if c is not None:
                        # t563u: lista explícita config charts.event_series → la gráfica solo corta la línea con un null
                        es = ev.get("%s.%s.%s" % (blk, sec, key))
                        if isinstance(es, dict):
                            c["event_series"] = True
                            c["event_kind"] = es.get("kind")
                            c["event_reason_en"] = es.get("reason_en")
                        e["chart"] = c
                        n += 1
        if n:
            d["chart_text_en"] = chart_text_en()
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1, ensure_ascii=False)
                if raw.endswith("\n"):
                    f.write("\n")
            out[fn] = n
    return out
