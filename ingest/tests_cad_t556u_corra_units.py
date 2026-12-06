"""t556u · orden expresa de Sander 6-dic-2026: el volumen total de CORRA se expresa en miles de millones
(C$ ≈ 71.9B) y las unidades de las series CORRA coinciden con las de Valet.

Valet publica CORRA_TOTAL_VOLUME y CORRA_TRIMMED_VOLUME en dólares canadienses; el panel las trataba como
millones (fM = v/1000 B) y pintaba +C$71885377.9B. El motor divide entre 1 000 000 y deja la unidad de mesa
en CAD millions. El índice compuesto no es un porcentaje.
"""
from __future__ import annotations

import csv
import json
import urllib.request
from pathlib import Path

from .blocks import build_rates

ROOT = Path(__file__).resolve().parents[1]

# Unidad que publica Valet (seriesDetails.metadata.unit) y unidad de mesa resultante.
# Los volúmenes se reescalan a CAD millions (divisor 1 000 000); el resto no cambia de magnitud.
VALET_UNITS = {
    "CORRA_TOTAL_VOLUME": "Canadian dollars (CAD)",
    "CORRA_TRIMMED_VOLUME": "Canadian dollars (CAD)",
    "CORRA_RATE_AT_PERCENTILE_5": "Percent",
    "CORRA_RATE_AT_PERCENTILE_25": "Percent",
    "CORRA_RATE_AT_PERCENTILE_75": "Percent",
    "CORRA_RATE_AT_PERCENTILE_95": "Percent",
    "CORRA.COMPOUNDED.INDEX": "Index (base\u202f=\u202f100 on\u202f2020\u201106\u201112)",
    "AVG.INTWO": "Percent",
}

DESK_UNITS = {
    "corra_total_volume": "CAD millions",
    "corra_volume": "CAD millions",
    "corra_p5": "%",
    "corra_p25": "%",
    "corra_p75": "%",
    "corra_p95": "%",
    "corra_compounded_index": "index",
    "overnight_rate": "%",
}

# Valet uses a narrow no-break space and a non-breaking hyphen in the index unit; compare loosely.
def _norm(s: str) -> str:
    return " ".join((s or "").replace("\u2011", "-").split())


def _fM(v: float) -> str:
    """Misma fórmula que cad/index.html: fM = (v/1000).toFixed(1) + 'B'."""
    return ("+" if v >= 0 else "") + "C$" + ("%.1f" % (v / 1000.0)) + "B"


def _valet_unit(sid: str) -> str | None:
    url = "https://www.bankofcanada.ca/valet/series/%s/json" % sid
    req = urllib.request.Request(url, headers={"User-Agent": "mesa-macro-fx-tests-t556u"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    meta = (data.get("seriesDetails") or {}).get("metadata") or {}
    return meta.get("unit")


def main() -> int:
    cfg = json.loads((ROOT / "config/cad.json").read_text(encoding="utf-8"))
    published = json.loads((ROOT / "data/cad/rates.json").read_text(encoding="utf-8"))
    series = published["series"]
    fails: list[str] = []

    tot = series["corra_total_volume"]
    if tot.get("unit") != "CAD millions" or tot.get("unit_en") != "CAD millions":
        fails.append("data/cad/rates.json: corra_total_volume.unit debe ser CAD millions")
    if tot.get("value") is None:
        fails.append("data/cad/rates.json: corra_total_volume.value ausente")
    else:
        # miles de millones de CAD: 10B–200B tras fM (v en millones / 1000)
        billions = tot["value"] / 1000.0
        if not (10.0 <= billions <= 200.0):
            fails.append("corra_total_volume debe salir en orden de C$ decenas de miles de millones, no de dólares crudos (valor=%s, fM=%s)"
                         % (tot["value"], _fM(tot["value"])))
        if tot.get("date") == "2026-12-03" and _fM(tot["value"]) != "+C$71.9B":
            fails.append("fixture 2026-12-03: fM debe ser +C$71.9B, salió %s" % _fM(tot["value"]))
        hist = tot.get("history") or {}
        if hist.get("dates") and hist["dates"][-1] != tot.get("date"):
            fails.append("history.dates[-1] debe coincidir con date")
        if hist.get("values") and hist["values"][-1] != tot.get("value"):
            fails.append("history.values[-1] debe coincidir con value")

    for key, unit in DESK_UNITS.items():
        got = (series.get(key) or {}).get("unit")
        if got != unit:
            fails.append("data/cad/rates.json: %s.unit=%r, se esperaba %r" % (key, got, unit))

    rates_cfg = cfg["blocks"]["rates"]["series"]
    for key in ("corra_total_volume", "corra_volume"):
        sc = rates_cfg[key]
        if sc.get("unit") != "CAD millions" or sc.get("divisor") != 1000000:
            fails.append("config/cad.json: %s debe llevar unit CAD millions y divisor 1000000" % key)
        if "Valet" not in (sc.get("unit_origin") or "") or "Canadian dollars" not in (sc.get("unit_origin") or ""):
            fails.append("config/cad.json: %s.unit_origin debe citar Valet y Canadian dollars" % key)

    idx_origin = rates_cfg["corra_compounded_index"].get("unit_origin") or ""
    if rates_cfg["corra_compounded_index"].get("unit") != "index" or "Index" not in idx_origin:
        fails.append("config/cad.json: corra_compounded_index.unit debe ser index, con unit_origin de Valet")

    # el archivo histórico se queda en dólares de Valet
    hist_path = ROOT / "history/cad/CORRA_TOTAL_VOLUME.csv"
    rows = [(r[0], float(r[1])) for r in csv.reader(hist_path.open(encoding="utf-8")) if r and r[0] != "date"]
    last_d, last_v = rows[-1]
    if last_d == tot.get("date") and abs(last_v / 1_000_000.0 - float(tot["value"])) > 1e-6:
        fails.append("el value de mesa no es el último CORRA_TOTAL_VOLUME del archivo histórico ÷ 1 000 000")
    if last_v < 1_000_000_000:
        fails.append("history/cad/CORRA_TOTAL_VOLUME.csv debe seguir en dólares de Valet, no en millones")

    # build_rates aplica unidad y divisor (serie sintética)
    mini = {
        "currency": "CAD",
        "blocks": {"rates": {"series": rates_cfg, "thresholds": cfg["blocks"]["rates"]["thresholds"]}},
        "quality": cfg.get("quality") or {},
        "calendars": cfg.get("calendars") or {},
    }
    built = build_rates(mini, {"CORRA_TOTAL_VOLUME": [("2026-12-02", 82_338_122_099.0), ("2026-12-03", 71_885_377_889.0)]})
    be = built["series"]["corra_total_volume"]
    if be.get("unit") != "CAD millions":
        fails.append("build_rates debe tomar la unidad de corra_total_volume de la configuración")
    if abs((be.get("value") or 0) - 71_885.377889) > 1e-6:
        fails.append("build_rates debe dividir CORRA_TOTAL_VOLUME entre 1 000 000 (value=%s)" % be.get("value"))
    if _fM(be["value"]) != "+C$71.9B":
        fails.append("build_rates: fM del sintético debe ser +C$71.9B, salió %s" % _fM(be["value"]))

    # unidades en vivo contra Valet (si la red falla, no se inventa: se informa y no se falla el mapeo documentado)
    live_ok = 0
    for sid, expected in VALET_UNITS.items():
        try:
            got = _valet_unit(sid)
        except Exception as e:
            fails.append("aviso: no pude leer Valet %s (%s); el mapeo documentado se sigue exigiendo en el fixture" % (sid, type(e).__name__))
            break
        else:
            if _norm(got or "") != _norm(expected):
                fails.append("Valet %s.unit=%r, se esperaba %r" % (sid, got, expected))
            else:
                live_ok += 1
    if live_ok == len(VALET_UNITS):
        print("OK valet live units %d/%d" % (live_ok, len(VALET_UNITS)))

    hard = [f for f in fails if not f.startswith("aviso:")]
    for failure in fails:
        print("FAIL" if not failure.startswith("aviso:") else "WARN", failure)
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())
