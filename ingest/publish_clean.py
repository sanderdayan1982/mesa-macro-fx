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
    if st == "held_source_regression":
        return st  # t611u §1.1: the last official value, shown with its own state (never «fresh»)
    if st not in OK_FRESH or cs == "stale":
        return None
    return "reference" if _is_reference(e) else "fresh"


def _cause(e: dict) -> str:
    if e.get("withheld_cause"): return e["withheld_cause"]
    st, cs = e.get("status"), e.get("calendar_status")
    if st == "stale" or cs == "stale":
        nx = e.get("next_publication")
        return "la fuente no ha publicado según su calendario real (último dato %s%s)" % (e.get("date") or "—", ", próxima publicación esperada %s" % nx if nx else "")
    if st == "unavailable":
        return "sin dato de la fuente en esta ejecución"
    if st == "degraded":
        return "fallo en la fuente (serie degradada)"
    if st == "incoherent":
        return (e.get("coherence") or {}).get("cause") or "la fuente publica un valor incoherente con el objetivo"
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
                entry = e or {"status": "unavailable"}
                bad.append({"key": k, "label": entry.get("label"), "date": entry.get("date"), "cause": _cause(entry)})
                if entry.get("label_en"):
                    bad[-1]["label_en"] = entry["label_en"]
        if bad:
            sg = b["signals"]
            sg["vote_gate"] = {"withheld": [x["key"] for x in bad], "previous_label": sg.get("label")}
            sg.update({"traffic_light": "NONE", "score": None, "label": "SIN DATO NUEVO"})
            if cfg.get("currency") == "GBP":
                sg["label_en"] = "NO NEW DATA"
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


def clean_block(bname: str, blk: dict, only: Optional[set] = None) -> List[dict]:
    """Mutates the block for publication; returns the withheld entries (for quality.json)."""
    withheld = []
    gone = set()
    for c in CONTAINERS:
        cont = blk.get(c)
        if not isinstance(cont, dict):
            continue
        for k in list(cont):
            if only is not None and (c, k) not in only:
                continue
            e = cont[k]
            if not isinstance(e, dict) or "status" not in e:
                continue
            st = classify(e)
            if st is None and e.get("state") in CONFIRM_STATES:
                st = "reference"  # four-state confirmation vs a B reference: «SIN DATO NUEVO» is what the bot must see, never hidden
            if st is None:
                withheld.append({"block": bname, "key": k, "label": e.get("label"), "source_id": e.get("source_id"), "status": e.get("status"),
                                 "calendar_status": e.get("calendar_status"), "date": e.get("date"),
                                 "next_publication": e.get("next_publication") or e.get("expected_publication"), "cause": _cause(e)})
                if e.get("label_en"):
                    withheld[-1]["label_en"] = e["label_en"]
                gone.add(k)
                del cont[k]
                continue
            e["status"] = st
            if "calendar_status" in e:
                e["calendar_status"] = st
            e["estado"] = "FRESCA" if st == "fresh" else ("MANTENIDA (SERIE NO LLEGÓ)" if (e.get("source_regression") or {}).get("kind") == "disappeared" else "MANTENIDA (FUENTE RETROCEDIÓ)") if st == "held_source_regression" else "REFERENCIA"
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
    if only is not None and not withheld:
        return withheld
    sg = blk.get("signals") or {}
    if isinstance(sg.get("alerts"), list):
        sg["alerts"] = [a for a in sg["alerts"] if a.get("metric") not in gone]
        for a in sg["alerts"]:
            if "status" in a:
                a["status"] = "fresh" if a["status"] in OK_FRESH else a["status"]
    sh = blk.get("source_health")
    if only is None and isinstance(sh, dict) and sh.get("status") != "unavailable":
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


LAYER_ES = {"central_bank": "1 · Banco central", "fiscal": "2 · Tesoro / fiscal", "banking": "3 · Banca", "rates": "4 · Tipos"}


def retenidas(withheld: List[dict], gated: List[dict], previous: Optional[List[dict]], run_date: str) -> List[dict]:
    """t515u (orden de Sander 5-dic-2026): the list the specialist bots read to warn ARGOS and CIRO themselves (no Telegram here).
    One row per late / withheld series with: serie, código, capa, último dato, fecha en que debía publicarse, causa, fuera del voto
    desde. Rebuilt on every run from what is withheld now → it empties by itself on the first run after the source publishes.
    «fuera_del_voto_desde» is carried from the previous quality.json while the series stays withheld (first run date otherwise)."""
    prev = {(r.get("bloque"), r.get("clave")): r for r in (previous or []) if isinstance(r, dict)}
    rows, seen = [], set()
    items = [dict(w, vote_input=False) for w in withheld]
    for g in gated or []:
        for x in g.get("inputs", []):
            items.append(dict(x, block=g["block"], vote_input=True))
    for w in items:
        kk = (w["block"], w["key"])
        if kk in seen:
            for r in rows:
                if (r["bloque"], r["clave"]) == kk and w.get("vote_input"):
                    r["entrada_de_voto"] = True
            continue
        seen.add(kk)
        p = prev.get(kk) or {}
        rows.append({"serie": w.get("label") or w["key"], "codigo": w.get("source_id") or p.get("codigo") or w["key"], "capa": LAYER_ES.get(w["block"], w["block"]),
                     "bloque": w["block"], "clave": w["key"], "ultimo_dato": w.get("date") or p.get("ultimo_dato"),
                     "debia_publicarse": w.get("next_publication") or p.get("debia_publicarse"), "causa": w.get("cause"),
                     "fuera_del_voto_desde": p.get("fuera_del_voto_desde") or run_date, "entrada_de_voto": bool(w.get("vote_input"))})
        if w.get("label_en"):
            rows[-1]["serie_en"] = w["label_en"]
    return rows


def annotate_withholding_en(quality: dict, cfg: dict) -> None:
    """Generate the English twins for retention records in every currency."""
    from .narrative import config_texts_en, free_text_en

    texts = config_texts_en(cfg)

    def annotate(row, keys):
        for key in keys:
            twin = key + "_en"
            if row.get(twin):
                continue
            value = row.get(key)
            if key in ("label", "serie"):
                value = value or row.get("key")
            if isinstance(value, str) and value.strip():
                en, ok = free_text_en(value, texts)
                if ok:
                    row[twin] = en

    for row in quality.get("withheld") or []:
        annotate(row, ("label", "cause"))
    for row in quality.get("retenidas") or []:
        annotate(row, ("serie", "capa", "causa"))
    for block in quality.get("vote_gate") or []:
        for row in block.get("inputs", []):
            annotate(row, ("cause",))


def publish(cfg: dict, blocks: Dict[str, dict], quality: dict, root: str, ccy: str, gated: List[dict]) -> None:
    pr = rule(cfg)
    withheld = []
    if pr:
        for bname, blk in blocks.items():
            withheld += clean_block(bname, blk)
        shadow = split_shadow(blocks)
    else:
        shadow = {}
        # Older configurations do not run the general publication filter.
        for bname, blk in blocks.items():
            overdue = {(section, key) for section in CONTAINERS
                       for key, entry in (blk.get(section) or {}).items()
                       if isinstance(entry, dict) and entry.get("scheduled_event_overdue")}
            if overdue:
                withheld += clean_block(bname, blk, only=overdue)
        if not withheld:
            return
    if shadow:
        p = os.path.join(root, pr.get("shadow_file") or "history/%s/_shadow_v04.json" % ccy)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump({"note": "t514u: componentes v0.4 en sombra (no están en el régimen vivo); fuera de los JSON de los bots", "generated_at": quality.get("generated_at"),
                   "components_v04": shadow}, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # quality.json is the record: withheld series with their cause; published series only in «series»
    gone = {w["block"] + "." + w["key"] for w in withheld}
    quality["withheld"] = withheld
    prev_q = {}
    try:
        prev_q = json.load(open(os.path.join(root, "data", ccy, "quality.json"), encoding="utf-8"))
    except Exception:
        prev_q = {}
    quality["retenidas"] = retenidas(withheld, gated, prev_q.get("retenidas"), (quality.get("generated_at") or "")[:10])
    quality["vote_gate"] = gated
    annotate_withholding_en(quality, cfg)
    if ccy == "gbp":
        layers = {"central_bank": "Central bank", "fiscal": "Treasury", "banking": "Price transmission", "rates": "Rates"}
        by_key = {}
        for row in withheld:
            cause = ("Latest expected publication is overdue." if row["status"] == "stale"
                     else "No admissible observation from the source.")
            if row["cause"] and row["cause"].isascii() and not row["cause"].startswith("estado "):
                cause = row["cause"]
            row.update(label_en=row.get("label_en") or row["label"] or row["key"], cause_en=row.get("cause_en") or cause)
            by_key[row["block"], row["key"]] = row
        for row in quality["retenidas"]:
            item = by_key.get((row["bloque"], row["clave"]), {})
            row.update(serie_en=item.get("label_en", row["clave"]), capa_en=layers[row["bloque"]],
                       causa_en=item.get("cause_en", "A current input for the layer is unavailable."))
    if ccy == "jpy":
        from .blocks_jpy_t581u import LAYER_EN
        for w in withheld:
            w.setdefault("label_en", w["key"].replace("_", " ").capitalize())
            w["cause_en"] = "The latest expected publication has not arrived." if w["status"] == "stale" else "No admissible observation from the source."
        for r in quality["retenidas"]:
            r.setdefault("serie_en", r["clave"].replace("_", " ").capitalize())
            r["capa_en"] = LAYER_EN[r["bloque"]]
            w = next((w for w in withheld if (w["block"], w["key"]) == (r["bloque"], r["clave"])), None)
            r["causa_en"] = w["cause_en"] if w else "A current input for the layer is unavailable."
    if ccy == "chf" and cfg.get("t569u"):
        for w, r in zip(withheld, quality["retenidas"]):
            if (w["block"], w["key"]) != (r["bloque"], r["clave"]):
                continue
            w["cause_es"] = w["cause"]
            if w["status"] == "stale":
                w["cause_en"] = "The latest expected publication has not arrived."
            elif w["status"] == "incoherent":
                w["cause_en"] = "The published rate spread differs from the SNB operating band."
            else:
                w["cause_en"] = "No admissible observation from the source."
            r.update(causa_es=r["causa"], causa_en=w["cause_en"])

    if pr:
        quality["publish_rule"] = {"allowed": pr.get("allowed_states"), "order": pr.get("order")}
    quality["series"] = {k: v for k, v in (quality.get("series") or {}).items() if k not in gone}
    for k, v in quality["series"].items():
        bn, sk = k.split(".", 1)
        e = (blocks.get(bn) or {}).get("series", {}).get(sk) or {}
        if e.get("status") in ("fresh", "reference"):
            v["freshness"] = e["status"]
