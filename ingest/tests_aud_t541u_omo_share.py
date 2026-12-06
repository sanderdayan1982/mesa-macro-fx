"""t541u · orden expresa de Sander 6-dic-2026: ESTRÉS en OMO exige tensión de precio y las etiquetas deben coincidir."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .blocks_aud_t526u import omo_share_gate
from .narrative import REPO_DEPENDENCE_ES, annotate_data_dir

ROOT = Path(__file__).resolve().parents[1]
FLAG = "REPO_DEPENDENCE_ELEVATED"
ELEVATED = ("WATCH", "STRESS", "CRISIS")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _coherence(cb: dict, regime: dict, rates: dict) -> list:
    fails = []
    signals = cb["signals"]
    omo = cb["derived"]["omo_share_of_es"]
    if FLAG in signals["flags"]:
        pc = omo.get("price_confirmation") or {}
        flags = regime["flags"]
        repo_flags = [f for f in flags if f in REPO_DEPENDENCE_ES]
        if len(repo_flags) != 1:
            fails.append("regime debe tener una bandera HEALTHY o STRESS")
        else:
            flag = repo_flags[0]
            confirmed = pc.get("confirmed")
            if confirmed is not (flag == "REPO_DEPENDENCE_STRESS"):
                fails.append("la bandera de regime debe coincidir con price_confirmation.confirmed")
            cb_labels, regime_labels = signals.get("flags_es", []), regime.get("flags_es", [])
            if (len(cb_labels) != len(signals["flags"]) or len(regime_labels) != len(flags)
                    or cb_labels[signals["flags"].index(FLAG)] != REPO_DEPENDENCE_ES[flag]
                    or regime_labels[flags.index(flag)] != REPO_DEPENDENCE_ES[flag]):
                fails.append("central_bank y regime deben publicar la misma etiqueta española de dependencia")
    if omo["level"] in ("STRESS", "CRISIS") and rates["derived"].get("funding_stress_5d", {}).get("level") not in ELEVATED:
        fails.append("OMO en STRESS/CRISIS exige funding_stress_5d en WATCH o más")
    return fails


def main() -> int:
    cfg = _read(ROOT / "config/aud.json")
    spec = cfg["blocks"]["central_bank"]["thresholds"]["omo_share_of_es"]
    pc = spec.get("price_confirmation") or {}
    fails = []
    if spec.get("max_level_without_price") != "WATCH" or pc.get("min_level") != "WATCH" or not all(
            x in pc.get("origin", "") for x in ("Jacobs", "https://www.rba.gov.au/speeches/2026/sp-so-2026-08-25.html", "25-ago-2026")):
        fails.append("configuración incompleta del tope OMO o de su origen")
    for initial, funding, expected, confirmed in (("STRESS", "SAFE", "WATCH", False),
                                                    ("STRESS", "WATCH", "STRESS", True),
                                                    ("WATCH", "SAFE", "WATCH", False)):
        omo = {"level": initial}
        alert = {"metric": "omo_share_of_es", "level": initial, "nivel": "ESTRÉS"}
        cb = {"derived": {"omo_share_of_es": omo}, "signals": {"flags": [], "alerts": [alert]}}
        rates = {"derived": {"funding_stress_5d": {"level": funding, "date": "2026-12-03"}}}
        omo_share_gate(cfg, {"central_bank": cb, "rates": rates})
        if (omo["level"] != expected or omo.get("price_confirmation", {}).get("confirmed") is not confirmed
                or FLAG not in cb["signals"]["flags"]):
            fails.append("OMO %s con financiación %s debe quedar en %s" % (initial, funding, expected))
        if initial != expected and (omo.get("percentile_level") != initial or alert["level"] != expected or "nivel" in alert):
            fails.append("el tope debe conservar el percentil y actualizar la alerta")
        regime = {"flags": ["REPO_DEPENDENCE_STRESS" if confirmed else "REPO_DEPENDENCE_HEALTHY"]}
        with TemporaryDirectory() as tmp:
            cb_file, regime_file = Path(tmp) / "central_bank.json", Path(tmp) / "regime.json"
            cb_file.write_text(json.dumps(cb), encoding="utf-8")
            regime_file.write_text(json.dumps(regime), encoding="utf-8")
            annotate_data_dir(tmp)
            fails.extend("anotación sintética (%s): %s" % (confirmed, f)
                         for f in _coherence(_read(cb_file), _read(regime_file), rates))

    path = ROOT / "data/aud"
    fails.extend("data/aud: " + f for f in _coherence(_read(path / "central_bank.json"), _read(path / "regime.json"),
                                                    _read(path / "rates.json")))
    for failure in fails:
        print("FAIL", failure)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
