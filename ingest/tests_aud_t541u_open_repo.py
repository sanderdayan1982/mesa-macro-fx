"""t541u · orden expresa de Sander 6-dic-2026: las columnas ausentes y el open repo vacío quedan sin dato."""
from __future__ import annotations

import json
from pathlib import Path

from . import blocks_aud, publish_clean
from .providers import ProviderError, RbaProvider

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb")


def main() -> int:
    cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
    cb = cfg["blocks"]["central_bank"]
    cfg["blocks"] = {"central_bank": {"series": {k: cb["series"][k] for k in KEYS}}}
    series = cfg["blocks"]["central_bank"]["series"]
    ids = [series[k]["id"] for k in KEYS]
    data = {"AESAT": [("2026-12-02", 10000.0), ("2026-12-03", 10000.0)],
            ids[0]: [("2026-08-31", 3868.0)], ids[1]: [("2026-08-13", 12.0)],
            ids[2]: [("2026-08-13", 24.0)], "_rba_missing": set()}
    fails = []

    def entries() -> dict:
        return blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {}, cb["thresholds"], zero_if_empty=KEYS)

    if series[KEYS[0]].get("blank_policy") != "no_data" or not series[KEYS[0]].get("blank_policy_origin"):
        fails.append("falta la política de celdas vacías o su origen")
    E = entries()
    repo = E[KEYS[0]]
    cause = repo.get("withheld_cause", "")
    if repo["status"] == "fresh" or repo["value"] is not None or ids[0] not in cause or "2026-08-31" not in cause:
        fails.append("open repo vacío debe quedar sin dato con su causa y última fecha")
    margin = E[KEYS[1]]
    cause_m = margin.get("withheld_cause", "")
    if margin["status"] == "fresh" or margin["value"] is not None or ids[1] not in cause_m or "2026-08-13" not in cause_m:
        fails.append("sf_repos_margin vacío debe quedar sin dato con su causa y última fecha (nunca 0)")
    absorb = E[KEYS[2]]
    if (absorb["value"], absorb["status"]) != (0.0, "fresh"):
        fails.append("omo_repos_absorb vacío conserva la convención A3 de cero")
    withheld = publish_clean.clean_block("central_bank", {"series": E})
    if KEYS[0] in E or not any(x["key"] == KEYS[0] and x["cause"] == cause for x in withheld):
        fails.append("la publicación debe retirar open repo y conservar su causa")
    if KEYS[1] in E or not any(x["key"] == KEYS[1] and x["cause"] == cause_m for x in withheld):
        fails.append("la publicación debe retirar sf_repos_margin y conservar su causa")
    # columna renombrada / movida / eliminada (o tabla caída): el id pedido no vuelve en la cabecera → nunca 0 FRESCA
    for key, sid in zip(KEYS, ids):
        data["_rba_missing"] = {sid}
        e = entries()[key]
        if e["status"] == "fresh" or e["value"] == 0.0 or e["status"] != "unavailable" or sid not in e.get("withheld_cause", ""):
            fails.append("%s ausente de la cabecera debe quedar sin dato (nunca 0 FRESCA)" % sid)
    data["_rba_missing"] = set(ids) | {"AESAT"}  # la tabla A3 entera falló: AESAT y las columnas vienen solo del histórico
    for key, e in entries().items():
        if e["status"] == "fresh" and e["value"] == 0.0:
            fails.append("%s: tabla A3 caída no puede dar 0 FRESCA" % key)
    data.pop("_rba_missing")  # sin el marcador (constructores llamados fuera de run.py): una clave ausente en data también es columna ausente
    del data[ids[2]]
    e = entries()[KEYS[2]]
    if e["status"] == "fresh" and e["value"] == 0.0:
        fails.append("%s ausente de data no puede dar 0 FRESCA" % ids[2])

    csv = "Series ID,AESAT,%s\n03-Dec-2026,10000,\n" % ids[0]
    parsed = RbaProvider.parse(csv, ["AESAT", *ids], strict=False)
    if parsed != {"AESAT": [("2026-12-03", 10000.0)], ids[0]: []}:
        fails.append("parse debe distinguir la columna vacía de las ausentes")
    if RbaProvider.parse("", ids, strict=False) != {}:
        fails.append("parse sin cabecera debe devolver un dict vacío")
    try:
        RbaProvider.parse(csv, ids, strict=True)
    except ProviderError:
        pass
    else:
        fails.append("parse estricto debe rechazar una columna ausente")

    for failure in fails:
        print("FAIL", failure)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
