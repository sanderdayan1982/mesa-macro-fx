"""t514u (orden de Sander 5-dic-2026) — regla de publicación FRESCA / REFERENCIA.

What the bots read (data/<ccy>/agent.json and the central_bank, fiscal, banking, rates, regime JSONs) and what the panel shows can
only carry two states:
  FRESCA      (status "fresh")      current with its real calendar (incl. «al día con la fuente»);
  REFERENCIA  (status "reference")  monthly / quarterly reference with its real date (role reference_monthly, vote 0.15).
Anything else (stale, unavailable, degraded, proxy not approved) leaves those JSONs and the panel and is recorded ONLY in
quality.json («withheld», with its cause); it comes back by itself on the first run after the source publishes.

vote_gate(): before the regime, a layer whose vote inputs (config publish_rule.vote_inputs) are not current leaves the vote
(traffic NONE, label «SIN DATO NUEVO», score None): the engine spreads its weight over the other layers and keeps the hysteresis.
Never the old value. Only active when the currency config has «publish_rule»."""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

OK_FRESH = ("fresh", "source_current")
CONTAINERS = ("series", "derived", "series_v04")
STATE_KEYS = ("status", "calendar_status")
CONFIRM_STATES = ("CONFIRMA", "SIN CONTRADICCIÓN", "CONTRADICE", "SIN DATO NUEVO")


def rule(cfg: dict) -> Optional[dict]:
    return cfg.get("publish_rule")


def _is_reference(e: dict) -> bool:
    return e.get("role") == "reference_monthly" or e.get("badge") == "mensual · referencia"


def classify(e: dict) -> Optional[str]:
    """→ 'fresh' | 'reference' | None (withheld)."""
    st, cs = e.get("status"), e.get("calendar_status")
    if st == "reference":
        return "reference"
    if st not in OK_FRESH or cs == "stale":
        return None
    return "reference" if _is_reference(e) else "fresh"


def _cause(e: dict) -> str:
    st, cs = e.get("status"), e.get("calendar_status")
    if st == "stale" or cs == "stale":
        nx = e.get("next_publication")
        return "la fuente no ha publicado según su calendario real (último dato %s%s)" % (e.get("date") or "—", ", próxima publicación esperada %s" % nx if nx else "")
    if st == "unavailable":
        return "sin dato de la fuente en esta ejecución"
    if st == "degraded":
        return "fallo en la fuente (serie degradada)"
    if st == "proxy":
        return "aproximación no aprobada / no vota: no se publica"
    return "estado %s" % st


def vote_gate(cfg: dict, blocks: Dict[str, dict]) -> List[dict]:
    pr = rule(cfg)
    if not pr:
        return []
    out = []
    for bname, keys in (pr.get("vote_inputs") or {}).items():
        b = blocks.get(bname)
        if not b or not isinstance(keys, list):
            continue
        bad = []
        for k in keys:
            e = next((b.get(c, {}).get(k) for c in CONTAINERS if isinstance(b.get(c, {}).get(k), dict)), None)
            if e is None or e.get("status") not in OK_FRESH or e.get("calendar_status") == "stale":
                bad.append({"key": k, "label": (e or {}).get("label"), "date": (e or {}).get("date"), "cause": _cause(e or {"status": "unavailable"})})
        if bad:
            sg = b["signals"]
            sg["vote_gate"] = {"withheld": [x["key"] for x in bad], "previous_label": sg.get("label")}
            sg.update({"traffic_light": "NONE", "score": None, "label": "SIN DATO NUEVO"})
            out.append({"block": bname, "inputs": bad})
    return out


def _walk_states(o, fn):
    if isinstance(o, dict):
        for k in STATE_KEYS:
            if k in o and isinstance(o[k], str):
                fn(o, k)
        for v in o.values():
            _walk_states(v, fn)
    elif isinstance(o, list):
        for v in o:
            _walk_states(v, fn)


def clean_block(bname: str, blk: dict) -> List[dict]:
    """Mutates the block for publication; returns the withheld entries (for quality.json)."""
    withheld = []
    gone = set()
    for c in CONTAINERS:
        cont = blk.get(c)
        if not isinstance(cont, dict):
            continue
        for k in list(cont):
            e = cont[k]
            if not isinstance(e, dict) or "status" not in e:
                continue
            st = classify(e)
            if st is None and e.get("state") in CONFIRM_STATES:
                st = "reference"  # four-state confirmation vs a B reference: «SIN DATO NUEVO» is what the bot must see, never hidden
            if st is None:
                withheld.append({"block": bname, "key": k, "label": e.get("label"), "status": e.get("status"), "calendar_status": e.get("calendar_status"),
                                 "date": e.get("date"), "next_publication": e.get("next_publication"), "cause": _cause(e)})
                gone.add(k)
                del cont[k]
                continue
            e["status"] = st
            if "calendar_status" in e:
                e["calendar_status"] = st
            e["estado"] = "FRESCA" if st == "fresh" else "REFERENCIA"
            if isinstance(e.get("members"), dict):  # grouped cards (repo pressure): members carry their own state
                for m, mv in e["members"].items():
                    if isinstance(mv, dict) and "status" in mv:
                        mv["status"] = "fresh" if mv["status"] in OK_FRESH else "reference" if mv["status"] == "reference" else mv["status"]
    for hk in ("history", "history_daily"):
        rows = (blk.get(hk) or {}).get("rows")
        if isinstance(rows, dict):
            for k in list(rows):
                if k in gone:
                    del rows[k]
    sg = blk.get("signals") or {}
    if isinstance(sg.get("alerts"), list):
        sg["alerts"] = [a for a in sg["alerts"] if a.get("metric") not in gone]
        for a in sg["alerts"]:
            if "status" in a:
                a["status"] = "fresh" if a["status"] in OK_FRESH else a["status"]
    sh = blk.get("source_health")
    if isinstance(sh, dict) and sh.get("status") != "unavailable":
        sh["status"] = "fresh"
        sh.pop("series_missing", None)
    blk["sin_dato_nuevo"] = [w["label"] or w["key"] for w in withheld]
    return withheld


def split_shadow(blocks: Dict[str, dict]) -> Dict[str, dict]:
    """v0.4 shadow components are not in the live regime: out of the bots' JSONs (kept for the record in a file bots do not read)."""
    out = {}
    for bname, blk in blocks.items():
        c = (blk.get("signals") or {}).pop("components_v04", None)
        if c is not None:
            out[bname] = c
    return out


def publish(cfg: dict, blocks: Dict[str, dict], quality: dict, root: str, ccy: str, gated: List[dict]) -> None:
    pr = rule(cfg)
    if not pr:
        return
    withheld = []
    for bname, blk in blocks.items():
        withheld += clean_block(bname, blk)
    shadow = split_shadow(blocks)
    if shadow:
        p = os.path.join(root, pr.get("shadow_file") or "history/%s/_shadow_v04.json" % ccy)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump({"note": "t514u: componentes v0.4 en sombra (no están en el régimen vivo); fuera de los JSON de los bots", "generated_at": quality.get("generated_at"),
                   "components_v04": shadow}, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # quality.json is the record: withheld series with their cause; published series only in «series»
    gone = {w["block"] + "." + w["key"] for w in withheld}
    quality["withheld"] = withheld
    quality["vote_gate"] = gated
    quality["publish_rule"] = {"allowed": pr.get("allowed_states"), "order": pr.get("order")}
    quality["series"] = {k: v for k, v in (quality.get("series") or {}).items() if k not in gone}
    for k, v in quality["series"].items():
        bn, sk = k.split(".", 1)
        e = (blocks.get(bn) or {}).get("series", {}).get(sk) or {}
        if e.get("status") in ("fresh", "reference"):
            v["freshness"] = e["status"]
