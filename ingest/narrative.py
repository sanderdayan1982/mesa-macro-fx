"""daily_log — the seven deterministic sentences (template 1.0, adjudicated 2026-09-09, round 3) built from the day's JSON.

Every number in the text is produced by fmt() and recorded in `numbers` (token, field path, raw value, precision), every
directional verb is chosen by the sign of the field it describes and recorded in `verbs`, every acronym is expanded on
first use from the currency glossary, and the regime label + streak come from regime.json and the agent ledger.
No HTTP, no interpolation, no invented values: a missing field produces the degraded variant of the sentence, never a guess.

Output: data/<ccy>/agent.json  {header, daily_log[F1..F7], numbers, verbs, glossary_used, degraded, ledger, jefe, gate}
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date
from typing import Dict, List, Optional, Tuple

from . import jefe as J

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCKS = ("central_bank", "fiscal", "rates", "banking")
WINDOWS = {"daily": ("cinco sesiones", "veinte sesiones", 5, 20), "weekly": ("la semana", "cuatro semanas", 1, 4), "ten_day": ("la decena", "tres decenas", 1, 3), "monthly": ("el mes", "tres meses", 1, 3)}
REG_ES = {"INJECTION": "INYECCIÓN", "DRAIN": "DRENAJE", "NEUTRAL": "NEUTRAL", "NO DATA": "SIN DATO", "NO SIGNAL": "SIN SEÑAL"}
GEN_ES = {"LIQUIDITY_INJECTION": "INYECCIÓN DE LIQUIDEZ", "LIQUIDITY_DRAIN": "DRENAJE DE LIQUIDEZ", "NEUTRAL": "NEUTRAL", "FLOOR_FRICTION": "FRICCIÓN DE SUELO", "LIQUIDITY_SCARCITY": "ESCASEZ DE LIQUIDEZ", "NO SIGNAL": "SIN SEÑAL", "NEUTRAL_PARTIAL": "NEUTRAL (PARCIAL)", "NEUTRAL_CONFLICT": "NEUTRAL (CONFLICTO)"}
GEN_ENUM = set(GEN_ES)
BLOCK_ENUM = set(REG_ES)
FRESH_ES = {"fresh": "fresco", "reference": "referencia", "source_current": "AL DÍA CON LA FUENTE", "stale": "stale", "proxy": "proxy", "unavailable": "no disponible", "degraded": "degradado"}

# t528u · diccionario único (opción B): GEN_ES / REG_ES no cambian de texto;
# se amplían aquí los niveles de funding y del resto de series.
LEVEL_ES_FUNDING = {"SAFE": "NORMAL", "WATCH": "FRICCIÓN", "STRESS": "ESTRÉS", "CRISIS": "CRISIS", "NO DATA": "SIN DATO", "NODATA": "SIN DATO"}
LEVEL_ES_SERIES = {"SAFE": "NORMAL", "WATCH": "VIGILANCIA", "STRESS": "ESTRÉS", "CRISIS": "CRISIS", "NO DATA": "SIN DATO", "NODATA": "SIN DATO"}
# t531u/t532u · fases del balance en español (QE, QT, REPOSICIÓN, ESTABLE, NORMALIZACIÓN; STEADY → ESTABLE); un código que no esté aquí sale tal cual y un test falla.
PHASE_ES = {"QE": "QE", "QT": "QT", "REPOSICION": "REPOSICIÓN", "ESTABLE": "ESTABLE", "NORMALIZATION": "NORMALIZACIÓN", "STEADY": "ESTABLE"}
CHF_PHASE_ES = {"FX_EXPANSION": "EXPANSIÓN POR COMPRAS", "FX_CONTRACTION": "CONTRACCIÓN POR VENTAS",
            "ABSORBING": "DRENAJE POR ABSORCIÓN", "SUPPLYING": "APORTACIÓN DE LIQUIDEZ"}
# t536u · orden de Sander 6-dic-2026 (AUD = opción B del CAD): las traducciones que necesita el AUD viven aquí, junto a GEN_ES,
# en tablas aparte para no ampliar GEN_ENUM (enumeración del régimen general que leen gate.py y agent.json del CAD).
TRANSMISSION_ES = {"GREEN": "RELAJA", "RED": "ENDURECE", "YELLOW": "ESTABLE", "NO SIGNAL": "SIN SEÑAL"}
ROLE_ES = {"context": "CONTEXTO", "vote": "VOTA"}
SIGNAL_ES = {"BAND_LOW": "BANDA BAJA", "BAND_HIGH": "BANDA ALTA", "BAND_MID": "BANDA MEDIA", "NEUTRAL": "NEUTRAL", **TRANSMISSION_ES}  # t677u: NEUTRAL (net_liquidity_wow_pct del AUD)
# t541u: dependencia del repo (AUD) — mismo texto en central_bank.json (REPO_DEPENDENCE_ELEVATED + price_confirmation) y en regime.json (HEALTHY/STRESS)
REPO_DEPENDENCE_ES = {"REPO_DEPENDENCE_HEALTHY": "DEPENDENCIA DEL REPO ELEVADA (sana: sin tensión de precio)",
                      "REPO_DEPENDENCE_STRESS": "DEPENDENCIA DEL REPO ELEVADA (con tensión de precio)"}

# t547u · orden expresa de Sander 6-dic-2026: el panel se ve en inglés. GEN_EN es el diccionario único del inglés, con las MISMAS claves que
# GEN_ES (test de paridad); cada tabla compañera *_ES tiene su *_EN con las mismas claves. Los códigos y los *_es no cambian: el inglés va
# en campos *_en nuevos, y solo para el CAD y el AUD. Un código sin traducción sale tal cual y queda en la lista de faltantes (el test falla).
WINDOWS_EN = {"daily": ("five sessions", "twenty sessions", 5, 20), "weekly": ("the week", "four weeks", 1, 4), "ten_day": ("the ten-day period", "three ten-day periods", 1, 3), "monthly": ("the month", "three months", 1, 3)}
REG_EN = {"INJECTION": "INJECTION", "DRAIN": "DRAIN", "NEUTRAL": "NEUTRAL", "NO DATA": "NO DATA", "NO SIGNAL": "NO SIGNAL"}
GEN_EN = {"LIQUIDITY_INJECTION": "LIQUIDITY INJECTION", "LIQUIDITY_DRAIN": "LIQUIDITY DRAIN", "NEUTRAL": "NEUTRAL", "FLOOR_FRICTION": "FLOOR FRICTION", "LIQUIDITY_SCARCITY": "LIQUIDITY SCARCITY", "NO SIGNAL": "NO SIGNAL", "NEUTRAL_PARTIAL": "NEUTRAL (PARTIAL)", "NEUTRAL_CONFLICT": "NEUTRAL (CONFLICT)"}
FRESH_EN = {"fresh": "fresh", "reference": "reference", "source_current": "CURRENT WITH THE SOURCE", "stale": "stale", "proxy": "proxy", "unavailable": "unavailable", "degraded": "degraded"}
LEVEL_EN_FUNDING = {"SAFE": "NORMAL", "WATCH": "FRICTION", "STRESS": "STRESS", "CRISIS": "CRISIS", "NO DATA": "NO DATA", "NODATA": "NO DATA"}
LEVEL_EN_SERIES = {"SAFE": "NORMAL", "WATCH": "WATCH", "STRESS": "STRESS", "CRISIS": "CRISIS", "NO DATA": "NO DATA", "NODATA": "NO DATA"}
PHASE_EN = {"QE": "QE", "QT": "QT", "REPOSICION": "REPLENISHMENT", "ESTABLE": "STEADY", "NORMALIZATION": "NORMALIZATION", "STEADY": "STEADY"}
CHF_PHASE_EN = {"FX_EXPANSION": "EXPANSION THROUGH PURCHASES", "FX_CONTRACTION": "CONTRACTION THROUGH SALES",
            "ABSORBING": "DRAIN THROUGH ABSORPTION", "SUPPLYING": "LIQUIDITY PROVISION"}
TRANSMISSION_EN = {"GREEN": "EASING", "RED": "TIGHTENING", "YELLOW": "STABLE", "NO SIGNAL": "NO SIGNAL"}
ROLE_EN = {"context": "CONTEXT", "vote": "VOTES"}
SIGNAL_EN = {"BAND_LOW": "LOW BAND", "BAND_HIGH": "HIGH BAND", "BAND_MID": "MID BAND", "NEUTRAL": "NEUTRAL", **TRANSMISSION_EN}  # t677u
REPO_DEPENDENCE_EN = {"REPO_DEPENDENCE_HEALTHY": "REPO DEPENDENCE ELEVATED (healthy: no price stress)",
                      "REPO_DEPENDENCE_STRESS": "REPO DEPENDENCE ELEVATED (with price stress)"}
# pares *_ES ↔ *_EN (mismas claves): sirven para el test de paridad y para pasar al inglés una etiqueta que el motor ya escribió en español
# t550u (orden de Sander): textos de la gráfica por tarjeta; tabla compañera de GEN_EN (no entra en GEN_ES/GEN_ENUM, que dan regime_enum)
CHART_ES = {"CHART_GAINING": "GANANDO", "CHART_FADING": "PERDIENDO FUERZA", "CHART_TURNING": "GIRANDO", "CHART_FLAT": "PLANO", "CHART_TREND_LABEL": "tendencia si nada cambia — no es una previsión", "CHART_MOMENTUM_TITLE": "momentum de las 5 últimas lecturas (regla en config charts.momentum)", "CHART_NO_DATA": "sin datos suficientes", "CHART_NO_DATES": "sin fechas programadas en la ventana"}
CHART_EN = {"CHART_GAINING": "GAINING", "CHART_FADING": "FADING", "CHART_TURNING": "TURNING", "CHART_FLAT": "FLAT", "CHART_TREND_LABEL": "trend if unchanged — not a forecast", "CHART_MOMENTUM_TITLE": "momentum of the last 5 readings (rule in config charts.momentum)", "CHART_NO_DATA": "insufficient data", "CHART_NO_DATES": "no scheduled dates in the window"}
PAIRS_ES_EN = (("GEN", GEN_ES, GEN_EN), ("CHART", CHART_ES, CHART_EN), ("REG", REG_ES, REG_EN), ("FRESH", FRESH_ES, FRESH_EN), ("LEVEL_FUNDING", LEVEL_ES_FUNDING, LEVEL_EN_FUNDING),
               ("LEVEL_SERIES", LEVEL_ES_SERIES, LEVEL_EN_SERIES), ("PHASE", PHASE_ES, PHASE_EN), ("TRANSMISSION", TRANSMISSION_ES, TRANSMISSION_EN),
               ("ROLE", ROLE_ES, ROLE_EN), ("SIGNAL", SIGNAL_ES, SIGNAL_EN), ("REPO_DEPENDENCE", REPO_DEPENDENCE_ES, REPO_DEPENDENCE_EN))
NOTE_ES_WORDS = [(r"\bSAFE\b", "NORMAL"), (r"\bWATCH\b", "VIGILANCIA"), (r"\bSTRESS\b", "ESTRÉS"), (r"\bBAND_HIGH\b", "banda alta"), (r"\bBAND_LOW\b", "banda baja"),
                 (r"\bNEUTRAL\b", "neutral"), (r"\babove demand range\b", "por encima del rango de demanda"), (r"\binside demand range\b", "dentro del rango de demanda"),
                 (r"\bbelow demand range\b", "por debajo del rango de demanda"), (r"\bBS liq\b", "liquidez del balance"), (r"(?<!saldos )\bES\b(?= NORMAL| VIGILANCIA| ESTRÉS)", "saldos ES")]
# Unión para régimen / bloque (mismo texto que ya usaban narrative y notify).
REGIME_ES = {**REG_ES, **GEN_ES, "SIN DATO NUEVO": "SIN DATO NUEVO"}
for _k, _v in list(REGIME_ES.items()):
    _alt = _k.replace("_", " ")
    if _alt not in REGIME_ES:
        REGIME_ES[_alt] = _v
REGIME_EN = {**REG_EN, **GEN_EN, "SIN DATO NUEVO": "NO NEW DATA"}  # t547u
for _k, _v in list(REGIME_EN.items()):
    _alt = _k.replace("_", " ")
    if _alt not in REGIME_EN:
        REGIME_EN[_alt] = _v

# t613u · etiquetas de la señal de financiación del CAD (ingest/funding_cad.py LABEL: SAFE → NORMAL, STRESS → FUNDING STRESS, CRISIS → FUNDING CRISIS).
# Solo estaba traducida «FLOOR FRICTION» (vía GEN_ES): cuando la media a 5 días de CORRA − objetivo bajó de la banda de fricción (3,8 → 2,0 pb, dato del
# 8-dic) la señal pasó a «NORMAL», sin traducción: no se escribía rates.json.signals.label_es y la barrera t563u/t548u §3 bloqueó el refresco.
# Alcance: SOLO el CAD (annotate_cad_data_dir → annotate_cad_funding_label). Las claves llevan el prefijo «CAD_SIGNAL:» para que NO las encuentre
# la búsqueda genérica de etiquetas de annotate_obj (el AUD publica también una señal «NORMAL» sin label_es y su salida no cambia: tests_t548u_identity);
# sus valores sí están en REGIME_ES porque ese es el vocabulario que exige tests_t548u_en §3. GEN_ES / GEN_ENUM (gate.py, agent.json) no se amplían.
CAD_FUNDING_SIGNAL_ES = {"NORMAL": "NORMAL", "FUNDING STRESS": "ESTRÉS DE FINANCIACIÓN", "FUNDING CRISIS": "CRISIS DE FINANCIACIÓN"}
for _k, _v in CAD_FUNDING_SIGNAL_ES.items():
    REGIME_ES["CAD_SIGNAL:" + _k] = _v


def annotate_cad_funding_label(obj, missing):
    """t613u: escribe signals.label_es de la señal de financiación del CAD (NORMAL / FUNDING STRESS / FUNDING CRISIS). Las demás etiquetas las traduce annotate_obj."""
    sig = obj.get("signals") if isinstance(obj, dict) else None
    if isinstance(sig, dict) and isinstance(sig.get("label"), str) and sig["label"] in CAD_FUNDING_SIGNAL_ES:
        sig["label_es"] = CAD_FUNDING_SIGNAL_ES[sig["label"]]
    return missing


# t536u: valor que ya es la salida en español de estas tablas (p. ej. «etiqueta» del AUD): se copia, no es un código sin traducir.
_ES_VALUES = set().union(*(set(t.values()) for t in (REGIME_ES, LEVEL_ES_FUNDING, LEVEL_ES_SERIES, PHASE_ES, TRANSMISSION_ES, ROLE_ES, SIGNAL_ES)))
# t547u: etiqueta española ya escrita por el motor → su inglés (por la misma clave de la tabla compañera); p. ej. etiqueta «CONTEXTO» → «CONTEXT»
ES_TO_EN = {}
for _n, _tes, _ten in PAIRS_ES_EN[::-1]:
    for _k, _v in _tes.items():
        if _k in _ten:
            ES_TO_EN[_v] = _ten[_k]
# t686u: estados de una serie mantenida por la regla t611u/t614u (publish_clean) con su gemelo inglés
ES_TO_EN.update({"MANTENIDA (SERIE NO LLEGÓ)": "HELD (SERIES DID NOT ARRIVE)", "MANTENIDA (FUENTE RETROCEDIÓ)": "HELD (SOURCE REGRESSED)"})
_EN_VALUES = set().union(*(set(t.values()) for t in (REGIME_EN, LEVEL_EN_FUNDING, LEVEL_EN_SERIES, PHASE_EN, TRANSMISSION_EN, ROLE_EN, SIGNAL_EN)))

_FUNDING_KEYS = {"funding_stress_5d"}
_SKIP_NEST = {
    "history", "history_daily", "sparkline", "signal_log", "weeks",
    "numbers", "verbs", "ledger", "calendar", "daily_log", "glossary_used",
    # t547u: gemelas inglesas de agent.json (texto, no códigos)
    "numbers_en", "verbs_en", "daily_log_en", "glossary_used_en", "glossary_en", "gate_en", "jefe_en", "liquidity_bulletin_en",
}
_LEVEL_KEYS = {"SAFE", "WATCH", "STRESS", "CRISIS", "NO DATA", "NODATA"}
_ALREADY_ES = ("FRICCIÓN", "ESTRÉS", "VIGILANCIA", "INYECCIÓN", "DRENAJE", "ESCASEZ", "NORMAL", "SIN DATO", "SIN SEÑAL")
_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_ ]{1,40}$")


def _lookup(code, table):
    """Traduce un código. Si no está, devuelve el código tal cual y missing=True."""
    if code is None:
        return None, False
    s = str(code)
    if s in table:
        return table[s], False
    alt = s.replace(" ", "_")
    if alt in table:
        return table[alt], False
    return s, True


def _is_code(s):
    return isinstance(s, str) and bool(_CODE_RE.fullmatch(s))


def _already_spanish(s):
    if not isinstance(s, str) or not s:
        return False
    u = s.upper()
    return any(w in u for w in _ALREADY_ES)


def translate_level(code, funding=False, lang="es"):
    if lang == "en":
        return _lookup(code, LEVEL_EN_FUNDING if funding else LEVEL_EN_SERIES)
    return _lookup(code, LEVEL_ES_FUNDING if funding else LEVEL_ES_SERIES)


def translate_regime(code, lang="es"):
    return _lookup(code, REGIME_EN if lang == "en" else REGIME_ES)


def _message_es(msg, funding=False):
    if not isinstance(msg, str) or not msg:
        return msg
    table = LEVEL_ES_FUNDING if funding else LEVEL_ES_SERIES

    def repl(m):
        w = m.group(0)
        return table[w] if w in table else w

    return re.sub(r"\b(SAFE|WATCH|STRESS|CRISIS)\b", repl, msg)


_ES_LEVEL_WORDS_RX = re.compile(r"(?<![\wÁÉÍÓÚÑáéíóúñ])(FRICCIÓN|VIGILANCIA|ESTRÉS|SIN DATO)(?![\wÁÉÍÓÚÑáéíóúñ])")


def _message_en(msg, funding=False):
    """t547u: gemelo inglés de _message_es: los códigos de nivel salen con su nombre inglés (SAFE → NORMAL; WATCH → FRICTION en la medida de
    financiación) y una palabra de nivel ya escrita en español (p. ej. «≥ FRICCIÓN» en las reglas) pasa a su inglés por la misma clave."""
    if not isinstance(msg, str) or not msg:
        return msg
    table = LEVEL_EN_FUNDING if funding else LEVEL_EN_SERIES

    def repl(m):
        w = m.group(0)
        return table[w] if w in table else w

    out = re.sub(r"\b(SAFE|WATCH|STRESS|CRISIS)\b", repl, msg)
    return _ES_LEVEL_WORDS_RX.sub(lambda m: ES_TO_EN.get(m.group(1), m.group(1)), out)


def _twin(k, obj):
    """Campo traducido (*_es / *_en) junto a su código: no se recorre. «omo_share_of_es» (ES = exchange settlement) no es un campo traducido."""
    return (k.endswith("_es") or k.endswith("_en")) and k[:-3] in obj


def annotate_obj(obj, path="", missing=None, funding=False, lang="es"):
    """Escribe campos *_es (o *_en con lang="en", t547u) junto a los códigos, sin tocar los códigos. Acumula códigos sin traducción en missing."""
    if missing is None:
        missing = []
    if lang != "es":
        return _annotate_obj_en(obj, path, missing, funding)
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            annotate_obj(x, "%s[]" % path, missing, funding)
        return missing
    if not isinstance(obj, dict):
        return missing
    name = path.rsplit(".", 1)[-1] if path else ""
    is_fund = funding or name in _FUNDING_KEYS or str(obj.get("metric") or "").split(".")[-1] in _FUNDING_KEYS
    if "level" in obj and not isinstance(obj.get("level"), (dict, list)) and "source_regressions" not in path:  # t686u: «level» de una incidencia t611u (series/file) no es un nivel
        es, miss = translate_level(obj["level"], is_fund)
        obj["level_es"] = es
        if miss and obj["level"] not in (None, ""):
            missing.append("%s.level=%s" % (path or name, obj["level"]))
    ath = obj.get("threshold")
    if isinstance(ath, dict) and "metric" in obj:  # t531u: umbrales de las tablas «Layer alerts»
        tes = {}
        for k, v in ath.items():
            if k in _LEVEL_KEYS:
                es, miss = translate_level(k, is_fund)
                tes[es] = v
                if miss:
                    missing.append("%s.threshold.%s" % (path, k))
            else:
                tes[k] = v
                if _is_code(k) and not _already_spanish(k):
                    missing.append("%s.threshold.%s" % (path, k))
        obj["threshold_es"] = tes
    thr = obj.get("thresholds")
    if isinstance(thr, dict) and isinstance(thr.get("levels"), dict):
        les = {}
        for k in thr["levels"]:
            if k in ("range_low", "range_high"):
                continue
            if k in (LEVEL_ES_FUNDING if is_fund else LEVEL_ES_SERIES) or k in _LEVEL_KEYS:
                es, miss = translate_level(k, is_fund)
                les[k] = es
                if miss:
                    missing.append("%s.thresholds.levels.%s" % (path, k))
            elif _already_spanish(k):
                les[k] = k
            else:
                les[k] = k
                if _is_code(k):
                    missing.append("%s.thresholds.levels.%s" % (path, k))
        if les:
            thr["levels_es"] = les
    for src, dst, fund in (
        ("regime", "regime_es", False),
        ("confirmed", "confirmed_es", False),
        ("raw_regime", "raw_regime_es", False),
        ("etiqueta", "etiqueta_es", False),
        ("spread_level", "spread_level_es", True),
        ("reserves_level", "reserves_level_es", False),
        ("old", "old_es", False),
        ("new", "new_es", False),
        ("current", "current_es", False),
    ):
        if src in obj and isinstance(obj[src], str) and obj[src] and _is_code(obj[src]):
            table_fund = fund or is_fund
            if src in ("spread_level",) or table_fund and src in ("level",):
                es, miss = translate_level(obj[src], True)
            elif src in ("reserves_level",):
                es, miss = translate_level(obj[src], False)
            else:
                es, miss = translate_regime(obj[src])
                # old/new de changelog o etiqueta de funding: si no está en régimen, prueba niveles
                if miss:
                    es2, miss2 = translate_level(obj[src], is_fund)
                    if not miss2:
                        es, miss = es2, miss2
                if miss and src == "etiqueta" and obj[src] in _ES_VALUES:  # t536u
                    es, miss = obj[src], False
            obj[dst] = es
            if miss:
                missing.append("%s.%s=%s" % (path, src, obj[src]))
        elif src == "etiqueta" and isinstance(obj.get(src), str) and obj[src] in _ES_VALUES and dst not in obj:
            # t677u: la etiqueta ya está en español y con tilde (INYECCIÓN) → no pasa por _is_code y etiqueta_es desaparecía de signals;
            # el gemelo es el mismo texto (mismo criterio que la rama t536u de arriba). Sin tilde se sigue por la rama de arriba.
            obj[dst] = obj[src]
    lab = obj.get("label")
    if isinstance(lab, str) and lab and (_is_code(lab) or lab in REGIME_ES or lab.replace(" ", "_") in REGIME_ES or lab.replace("_", " ") in REGIME_ES):
        if lab in REGIME_ES or lab.replace(" ", "_") in REGIME_ES or lab.replace("_", " ") in REGIME_ES:
            es, miss = translate_regime(lab)
            obj["label_es"] = es
            if miss:
                missing.append("%s.label=%s" % (path, lab))
    if "phase" in obj and isinstance(obj.get("phase"), str) and obj["phase"]:
        es, miss = translate_phase(obj["phase"])
        obj["phase_es"] = es
        if miss and obj["phase"] not in ("NO DATA", "NODATA"):
            missing.append("%s.phase=%s" % (path or name, obj["phase"]))
    if isinstance(obj.get("message"), str) and ("level" in obj or re.search(r"\b(SAFE|WATCH|STRESS)\b", obj["message"])):
        met = str(obj.get("metric") or path)
        fund_msg = "funding_stress" in met
        obj["message_es"] = _message_es(obj["message"], fund_msg)
    st = obj.get("state")
    if isinstance(st, dict):
        for sk, dk in (("raw", "raw_es"), ("candidate", "candidate_es")):
            if isinstance(st.get(sk), str) and _is_code(st[sk]):
                es, miss = translate_regime(st[sk])
                st[dk] = es
                if miss:
                    missing.append("%s.state.%s=%s" % (path, sk, st[sk]))
    for k, v in list(obj.items()):
        if k in _SKIP_NEST or _twin(k, obj):  # t536u: «omo_share_of_es» (ES = exchange settlement) no es un campo traducido
            continue
        if isinstance(v, (dict, list)):
            child_fund = is_fund or k in _FUNDING_KEYS
            annotate_obj(v, "%s.%s" % (path, k) if path else k, missing, child_fund)
    return missing


def _annotate_obj_en(obj, path, missing, funding):
    """t547u · gemelo inglés de annotate_obj: los mismos códigos, las mismas reglas, las tablas *_EN; escribe *_en y nunca toca códigos ni *_es."""
    if isinstance(obj, list):
        for x in obj:
            _annotate_obj_en(x, "%s[]" % path, missing, funding)
        return missing
    if not isinstance(obj, dict):
        return missing
    name = path.rsplit(".", 1)[-1] if path else ""
    is_fund = funding or name in _FUNDING_KEYS or str(obj.get("metric") or "").split(".")[-1] in _FUNDING_KEYS
    if "level" in obj and not isinstance(obj.get("level"), (dict, list)) and "source_regressions" not in path:  # t686u
        en, miss = translate_level(obj["level"], is_fund, "en")
        obj["level_en"] = en
        if miss and obj["level"] not in (None, ""):
            missing.append("%s.level=%s" % (path or name, obj["level"]))
    ath = obj.get("threshold")
    if isinstance(ath, dict) and "metric" in obj:
        ten = {}
        for k, v in ath.items():
            if k in _LEVEL_KEYS:
                en, miss = translate_level(k, is_fund, "en")
                ten[en] = v
                if miss:
                    missing.append("%s.threshold.%s" % (path, k))
            elif k in ES_TO_EN:
                ten[ES_TO_EN[k]] = v
            else:
                from . import texts_en as TE
                en, ok = TE.to_en(k)
                ten[en] = v
                if (_is_code(k) and k not in _EN_VALUES and en == k) or not ok:
                    missing.append("%s.threshold.%s" % (path, k))
        obj["threshold_en"] = ten
    thr = obj.get("thresholds")
    if isinstance(thr, dict) and isinstance(thr.get("levels"), dict):
        len_ = {}
        for k in thr["levels"]:
            if k in ("range_low", "range_high"):
                continue
            if k in (LEVEL_EN_FUNDING if is_fund else LEVEL_EN_SERIES) or k in _LEVEL_KEYS:
                en, miss = translate_level(k, is_fund, "en")
                len_[k] = en
                if miss:
                    missing.append("%s.thresholds.levels.%s" % (path, k))
            elif k in ES_TO_EN:
                len_[k] = ES_TO_EN[k]
            else:
                from . import texts_en as TE
                en, ok = TE.to_en(k)
                len_[k] = en
                if (_is_code(k) and k not in _EN_VALUES and en == k) or not ok:
                    missing.append("%s.thresholds.levels.%s" % (path, k))
        if len_:
            thr["levels_en"] = len_
    for src, dst, fund in (
        ("regime", "regime_en", False),
        ("confirmed", "confirmed_en", False),
        ("raw_regime", "raw_regime_en", False),
        ("etiqueta", "etiqueta_en", False),
        ("spread_level", "spread_level_en", True),
        ("reserves_level", "reserves_level_en", False),
        ("old", "old_en", False),
        ("new", "new_en", False),
        ("current", "current_en", False),
    ):
        if src in obj and isinstance(obj[src], str) and obj[src] and _is_code(obj[src]):
            if src == "spread_level":
                en, miss = translate_level(obj[src], True, "en")
            elif src == "reserves_level":
                en, miss = translate_level(obj[src], False, "en")
            else:
                en, miss = translate_regime(obj[src], "en")
                if miss:
                    en2, miss2 = translate_level(obj[src], is_fund, "en")
                    if not miss2:
                        en, miss = en2, miss2
                if miss and obj[src] in ES_TO_EN:  # etiqueta ya escrita en español por el motor (p. ej. «CONTEXTO»)
                    en, miss = ES_TO_EN[obj[src]], False
            obj[dst] = en
            if miss:
                missing.append("%s.%s=%s" % (path, src, obj[src]))
    lab = obj.get("label")
    if isinstance(lab, str) and lab and (lab in REGIME_EN or lab.replace(" ", "_") in REGIME_EN or lab.replace("_", " ") in REGIME_EN):
        en, miss = translate_regime(lab, "en")
        obj["label_en"] = en
        if miss:
            missing.append("%s.label=%s" % (path, lab))
    if "phase" in obj and isinstance(obj.get("phase"), str) and obj["phase"]:
        en, miss = translate_phase(obj["phase"], "en")
        obj["phase_en"] = en
        if miss and obj["phase"] not in ("NO DATA", "NODATA"):
            missing.append("%s.phase=%s" % (path or name, obj["phase"]))
    if isinstance(obj.get("message"), str) and ("level" in obj or re.search(r"\b(SAFE|WATCH|STRESS)\b", obj["message"])):
        met = str(obj.get("metric") or path)
        obj["message_en"] = _message_en(obj["message"], "funding_stress" in met)
    st = obj.get("state")
    if isinstance(st, dict):
        for sk, dk in (("raw", "raw_en"), ("candidate", "candidate_en")):
            if isinstance(st.get(sk), str) and _is_code(st[sk]):
                en, miss = translate_regime(st[sk], "en")
                st[dk] = en
                if miss:
                    missing.append("%s.state.%s=%s" % (path, sk, st[sk]))
    for k, v in list(obj.items()):
        if k in _SKIP_NEST or _twin(k, obj):
            continue
        if isinstance(v, (dict, list)):
            _annotate_obj_en(v, "%s.%s" % (path, k) if path else k, missing, is_fund or k in _FUNDING_KEYS)
    return missing


def translate_phase(code, lang="es"):
    phase, missing = _lookup(code, PHASE_EN if lang == "en" else PHASE_ES)
    return _lookup(code, CHF_PHASE_EN if lang == "en" else CHF_PHASE_ES) if missing else (phase, missing)


_NOTE_PHASE = re.compile(r"phase (\S+)")


def detail_es_from_note(note, missing=None, where="signal_log"):
    """Entrada antigua sin componentes: se traducen solo las palabras de nivel (GEN_ES) y la fase; el resto del texto no se toca."""
    if not isinstance(note, str):
        return note
    out = _message_es(note, False)

    def ph(m):
        es, miss = translate_phase(m.group(1))
        if miss and missing is not None:
            missing.append("%s.phase=%s" % (where, m.group(1)))
        return "phase " + es

    return _NOTE_PHASE.sub(ph, out)


def detail_en_from_note(note, missing=None, where="signal_log"):
    """t547u: gemelo inglés de detail_es_from_note (mismas palabras de nivel y fase, tablas *_EN)."""
    if not isinstance(note, str):
        return note
    from . import texts_en as TE
    en, ok = TE.to_en(note)
    if ok and en != note:
        return en
    out = _message_en(note, False)
    if TE.looks_spanish(out) and missing is not None:
        missing.append("%s.note=%s" % (where, note))

    def ph(m):
        en, miss = translate_phase(m.group(1), "en")
        if miss and missing is not None:
            missing.append("%s.phase=%s" % (where, m.group(1)))
        return "phase " + en

    return _NOTE_PHASE.sub(ph, out)


def detail_en_from_components(sig, lvl, in_range, phase, missing=None, where="signal_log"):
    """t547u: gemelo inglés de detail_es_from_components."""
    lv, miss1 = translate_level(lvl, False, "en")
    ph, miss2 = translate_phase(phase, "en")
    if missing is not None:
        if miss1:
            missing.append("%s.reserves_level=%s" % (where, lvl))
        if miss2:
            missing.append("%s.phase=%s" % (where, phase))
    return "NetLiq %s · reserves %s (%s) · phase %s" % (sig, lv, "in range" if in_range else "out of range", ph)


def detail_es_from_components(sig, lvl, in_range, phase, missing=None, where="signal_log"):
    """Entrada de hoy: se genera desde los componentes (señal de Net Liquidity, nivel de reservas, rango, fase)."""
    lv, miss1 = translate_level(lvl, False)
    ph, miss2 = translate_phase(phase)
    if missing is not None:
        if miss1:
            missing.append("%s.reserves_level=%s" % (where, lvl))
        if miss2:
            missing.append("%s.phase=%s" % (where, phase))
    return "NetLiq %s · reserves %s (%s) · phase %s" % (sig, lv, "in range" if in_range else "out of range", ph)


# t537u · orden expresa de Sander 6-dic-2026: palabras que el fallo de t526u (traducir otra vez un texto ya traducido) dejó repetidas
# («saldos saldos saldos ES»). Única clase (a) encontrada en data/aud y data/cad; el resto de repeticiones, si las hubiera, no se tocan.
REPAIR_REPEATS = ("saldos",)
_REPAIR_RX = re.compile(r"\b(%s)(\s+\1\b)+" % "|".join(REPAIR_REPEATS))


def repair_repeats(text):
    """Junta en una sola las repeticiones seguidas de clase (a): «saldos saldos saldos ES» → «saldos ES». Determinista e idempotente."""
    return _REPAIR_RX.sub(lambda m: m.group(1), text) if isinstance(text, str) else text


def annotate_signal_log(blk, missing, stats=None, components=True, lang="es"):
    """t531u: detail_es (t547u: o detail_en) para cada entrada del Signal log que tenga note; la note original no se toca."""
    if lang == "en":
        f_comp, f_note, dst = detail_en_from_components, detail_en_from_note, "detail_en"
    else:
        f_comp, f_note, dst = detail_es_from_components, detail_es_from_note, "detail_es"
    log = ((blk.get("history") or {}).get("signal_log")) or []
    cur = ((blk.get("signals") or {}).get("detail"))
    D = blk.get("derived") or {}
    S = blk.get("series") or {}
    for en in log:
        if not isinstance(en, dict) or not isinstance(en.get("note"), str):
            continue
        if components and en["note"] == cur and (D.get("net_liquidity_wow_pct") or {}).get("signal") and (S.get("reserves") or {}).get("level") and (D.get("balance_sheet_phase") or {}).get("phase"):
            en[dst] = f_comp(D["net_liquidity_wow_pct"]["signal"], S["reserves"]["level"], S["reserves"].get("in_range"), D["balance_sheet_phase"]["phase"], missing, "history.signal_log[%s]" % en.get("date"))
            if stats is not None:
                stats["componentes"] = stats.get("componentes", 0) + 1
        else:
            en[dst] = f_note(en["note"], missing, "history.signal_log[%s]" % en.get("date"))
            if stats is not None:
                stats["palabras_de_nivel"] = stats.get("palabras_de_nivel", 0) + 1


def annotate_rules(reg, missing, lang="es"):
    """t531u: rules_es (una regla_es por regla, misma clave); rules no cambia. t547u: rules_en con lang="en"."""
    rules = reg.get("rules")
    if isinstance(rules, dict):
        if lang == "en":
            from . import texts_en as TE
            out = {}
            for k, v in rules.items():
                en, ok = TE.to_en(v)
                if not ok or en == v:
                    en = _message_en(v, "funding_stress" in str(v))
                if TE.looks_spanish(en):
                    missing.append("regime.rules.%s=%s" % (k, v))
                out[k] = en
            reg["rules_en"] = out
        else:
            reg["rules_es"] = {k: _message_es(v, "funding_stress" in str(v)) for k, v in rules.items()}


def annotate_flags(reg, missing, lang="es"):
    """t532u: flags_es para las marcas PHASE_* (p. ej. «fase REPOSICIÓN»); flags no cambia. t547u: flags_en («phase REPLENISHMENT»)."""
    flags = reg.get("flags")
    if not isinstance(flags, list):
        return
    out = []
    for f in flags:
        if isinstance(f, str) and f.startswith("PHASE_"):
            tr, miss = translate_phase(f[6:], lang)
            if miss:
                missing.append("regime.flags.%s" % f)
            out.append(("phase " if lang == "en" else "fase ") + tr)
        elif lang == "en" and isinstance(f, str):
            from . import texts_en as TE
            en, ok = TE.to_en(f)
            if not ok:
                missing.append("regime.flags.%s" % f)
            out.append(en)
        else:
            out.append(f)
    reg["flags_en" if lang == "en" else "flags_es"] = out


def annotate_cad_data_dir(data_dir, components=True, lang="es"):
    """Recorre los JSON publicados del CAD y escribe los *_es (t547u: o los *_en con lang="en"). Devuelve la lista de códigos sin traducción."""
    missing = []
    if not os.path.isdir(data_dir):
        return missing
    for fn in sorted(os.listdir(data_dir)):
        if not fn.endswith(".json"):
            continue
        if fn in ("news.json", "oplog.json", "notify_state.json", "revisions.json"):
            continue
        path = os.path.join(data_dir, fn)
        try:
            obj = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        local = []
        annotate_obj(obj, fn, local, False, lang)
        if lang == "es" and fn == "rates.json" and components:
            annotate_cad_funding_label(obj, local)  # t613u: solo el CAD (components=True); el AUD entra con components=False y su salida no cambia
        if fn == "regime.json":
            annotate_rules(obj, local, lang)
            annotate_flags(obj, local, lang)
        if fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json"):
            annotate_signal_log(obj, local, components=components, lang=lang)
        # NEUTRAL_PARTIAL / NEUTRAL_CONFLICT del replay v0.3 no tienen español en GEN_ES;
        # se escriben tal cual en el changelog y no se inventan. No entran en la lista
        # que publica quality.json (los 7 JSON de los bots + alertas).
        if fn not in ("regime_changelog.json", "regime_history.json"):
            missing.extend(local)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write("\n")
    return missing


def annotate_data_dir(data_dir, lang="es"):
    """t536u (AUD): el mismo anotador que el CAD. El Signal log del AUD no tiene los componentes del CAD (NetLiq/reserves/phase):
    detail_es sale de la note con las palabras de nivel y la fase; nada se inventa. t547u: lang="en" escribe los gemelos *_en."""
    en = lang == "en"
    t_signal, t_repo, sfx = (SIGNAL_EN, REPO_DEPENDENCE_EN, "_en") if en else (SIGNAL_ES, REPO_DEPENDENCE_ES, "_es")
    missing = annotate_cad_data_dir(data_dir, components=False, lang=lang)
    # señales de banda / semáforo de transmisión (campo «signal»): signal_es desde SIGNAL_ES; sin traducción → código en missing
    for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json"):
        path = os.path.join(data_dir, fn)
        try:
            obj = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        def walk(o, where):
            if isinstance(o, list):
                for x in o:
                    walk(x, where + "[]")
            elif isinstance(o, dict):
                sg = o.get("signal")
                if isinstance(sg, str) and _is_code(sg):
                    es, miss = _lookup(sg, t_signal)
                    o["signal" + sfx] = es
                    if miss:
                        missing.append("%s.signal=%s" % (where, sg))
                for k, v in o.items():
                    if k not in _SKIP_NEST and not _twin(k, o) and isinstance(v, (dict, list)):
                        walk(v, "%s.%s" % (where, k))

        walk(obj, fn)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write("\n")
    for fn in ("regime.json", "central_bank.json"):
        path = os.path.join(data_dir, fn)
        try:
            obj = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if fn == "regime.json":
            flags, labels = obj.get("flags"), obj.get("flags" + sfx)
            if not isinstance(flags, list) or not isinstance(labels, list) or len(flags) != len(labels):
                continue
            obj["flags" + sfx] = [t_repo.get(flag, label) for flag, label in zip(flags, labels)]
        else:
            signals = obj.get("signals") or {}
            flags = signals.get("flags")
            if not isinstance(flags, list):
                continue
            label = flag = "REPO_DEPENDENCE_ELEVATED"
            if flag in flags:
                pc = ((obj.get("derived") or {}).get("omo_share_of_es") or {}).get("price_confirmation")
                if pc is None:
                    missing.append("central_bank.signals.flags.REPO_DEPENDENCE_ELEVATED")
                else:
                    label = t_repo["REPO_DEPENDENCE_STRESS" if pc.get("confirmed") else "REPO_DEPENDENCE_HEALTHY"]
            signals["flags" + sfx] = [label if x == flag else x for x in flags]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write("\n")
    return missing

# ───────────────────────────── t547u · campos *_en para el panel (CAD y AUD) ─────────────────────────────
# Campos de texto que el panel pinta: cada uno recibe su gemelo *_en (inglés fijo de la configuración o del generador; un código inglés se copia).
FREE_KEYS_EN = {
    "label", "note", "nota", "origin", "rule", "calendar_label", "action_hint", "equivalence_note", "equivalence_quality", "badge", "estado",
    "text", "detail", "causa", "cause", "serie", "capa", "name", "title", "role", "description", "market_notice", "omitted", "message", "unit",
    "state", "direction", "etiqueta", "series", "reason", "deviation", "source", "reconciliation", "flag", "decision", "formula", "publish_rule",
    "a_direction", "b_direction", "price_direction", "volume_direction", "weekly_direction", "monthly_direction", "bias", "condition",
    "confidence", "calibration", "mode", "injection", "drain", "engine_today", "vintage", "wat_offset_note", "bono", "fresh", "reference",
    "calendar_kind", "nivel", "flags", "b_confirmation", "sin_dato_nuevo", "states", "details", "errors",
}
# claves que no se recorren en el pase de textos (series largas, números, el propio texto de la narrativa)
_SKIP_FREE = {"history_daily", "sparkline", "weeks", "numbers", "verbs", "ledger", "glossary", "glossary_used", "daily_log", "narrative",
              "header", "narrative_withheld", "prohibitions", "closing_rules", "calendar", "numbers_en", "verbs_en", "daily_log_en", "glossary_en",
              "glossary_used_en", "gate_en", "jefe_en", "liquidity_bulletin_en", "jefe", "liquidity_bulletin", "structural", "structural_en",
              "regime_enum", "block_regime_enum", "blocks_meta", "streaks", "gate"}
_SAFE_RX = re.compile(r"\bSAFE\b")


def config_texts_en(cfg) -> dict:
    """Pares (texto, texto_en) de la configuración: cada campo X con su X_en al lado."""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and isinstance(o.get(k + "_en"), str):
                    out[v] = o[k + "_en"]
                elif isinstance(v, list) and isinstance(o.get(k + "_en"), list) and len(v) == len(o[k + "_en"]):
                    for a, b in zip(v, o[k + "_en"]):
                        if isinstance(a, str) and isinstance(b, str):
                            out[a] = b
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(cfg or {})
    return out


def free_text_en(v, texts):
    """Inglés de un texto libre (o de una etiqueta española del motor). Devuelve (en, ok)."""
    from . import texts_en as TE
    if not isinstance(v, str):
        return v, True
    if v in ES_TO_EN:
        return ES_TO_EN[v], True
    en, ok = TE.to_en(v, texts)
    if ok:
        en = _SAFE_RX.sub("NORMAL", en)  # SAFE desaparece del panel: es NORMAL
    return en, ok


def annotate_free_en(obj, texts, missing, path=""):
    """Escribe X_en para cada campo de texto de FREE_KEYS_EN que aún no lo tenga (los códigos ya los escribió _annotate_obj_en)."""
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            annotate_free_en(x, texts, missing, "%s[%d]" % (path, i))
        return missing
    if not isinstance(obj, dict):
        return missing
    for k in list(obj.keys()):
        v = obj[k]
        if k in _SKIP_FREE or _twin(k, obj) or k.endswith("_en"):
            continue
        if k in FREE_KEYS_EN and (k + "_en") not in obj:
            if isinstance(v, str) and v:
                en, ok = free_text_en(v, texts)
                if ok:
                    obj[k + "_en"] = en
                else:
                    missing.append("%s.%s=%s" % (path, k, v))
                continue
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                out, bad = [], False
                for x in v:
                    en, ok = free_text_en(x, texts)
                    if not ok:
                        missing.append("%s.%s[]=%s" % (path, k, x))
                        bad = True
                    out.append(en)
                if not bad:
                    obj[k + "_en"] = out
                continue
        if isinstance(v, (dict, list)):
            annotate_free_en(v, texts, missing, "%s.%s" % (path, k) if path else k)
    return missing


def jefe_en(jefe, texts=None, ccy=None) -> dict:
    """agent.json → jefe_en: inglés de las palabras y textos de data/mesa/jefe.json que pinta el panel (el fichero común no se toca)."""
    from . import texts_en as TE
    words, notes, missing = dict(JEFE_WORDS_EN), {}, []
    j = jefe or {}
    cand = [j.get("label"), (j.get("treasury") or {}).get("label"), j.get("labels_rule"), j.get("reason"), (j.get("treasury") or {}).get("reason")]
    cand += [a.get("note") for a in ((j.get("evidence") or {}).get("activations") or []) if isinstance(a, dict) and (ccy is None or a.get("ccy") == ccy.upper())]
    for x in cand:
        if not isinstance(x, str) or not x or x in notes:
            continue
        if x in JEFE_TEXT_EN:
            notes[x] = JEFE_TEXT_EN[x]
            continue
        en, ok = TE.to_en(x, texts)
        if ok:
            notes[x] = en
        else:
            missing.append("jefe=%s" % x)
    for lab in list((j.get("labels") or {}).values()) + list((j.get("labels_tercile") or {}).values()):
        if isinstance(lab, str) and lab not in words:
            missing.append("jefe.labels=%s" % lab)
    return {"words": words, "notes": notes, "missing": missing}


def annotate_en_data_dir(data_dir, ccy, cfg=None, root=ROOT, jefe=None):
    """t547u · orden expresa de Sander 6-dic-2026 (CAD y AUD): escribe todos los campos *_en que pinta el panel, junto a los códigos y los *_es,
    sin tocarlos: (1) gemelos de los *_es desde GEN_EN y sus tablas compañeras; (2) textos libres desde la configuración (X_en) y los
    generadores (texts_en); (3) agent.json: jefe_en. Devuelve la lista de lo que no tiene inglés (el test exige que esté vacía)."""
    if cfg is None:
        try:
            cfg = json.load(open(os.path.join(root, "config", "%s.json" % ccy), encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cfg = {}
    raw = {}
    for fn in sorted(os.listdir(data_dir)) if os.path.isdir(data_dir) else []:
        if fn.endswith(".json"):
            try:
                raw[fn] = open(os.path.join(data_dir, fn), encoding="utf-8").read()
            except OSError:
                pass
    missing = annotate_cad_data_dir(data_dir, components=True, lang="en") if ccy == "cad" else annotate_data_dir(data_dir, lang="en")
    texts = config_texts_en(cfg)
    for fn in sorted(os.listdir(data_dir)) if os.path.isdir(data_dir) else []:
        if not fn.endswith(".json") or fn in ("news.json", "oplog.json", "notify_state.json"):
            continue
        path = os.path.join(data_dir, fn)
        try:
            obj = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        local = []
        annotate_free_en(obj, texts, local, fn)
        if fn == "agent.json":
            if jefe is None:
                try:
                    jefe = json.load(open(os.path.join(root, "data", "mesa", "jefe.json"), encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    jefe = obj.get("jefe") or {}
            je = jefe_en(jefe, texts, ccy)
            local += je.pop("missing")
            obj["jefe_en"] = je
        missing.extend(local)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write("\n")
    # un fichero sin ningún *_en nuevo queda byte a byte como estaba (no se reescribe solo por el formato)
    for fn, txt in raw.items():
        path = os.path.join(data_dir, fn)
        try:
            if json.loads(open(path, encoding="utf-8").read()) == json.loads(txt):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(txt)
        except (OSError, json.JSONDecodeError):
            pass
    return missing


# ───────────────────────────── per-currency vocabulary (what each slot reads) ─────────────────────────────
# unit: divisor and display label for money amounts; bps/percent/ratio have their own formats.
SPEC: Dict[str, dict] = {
    "usd": {
        "cb": "Fed (Reserva Federal)", "tsy": "Tesoro de EE. UU.",
        "unit": (1000.0, "mm USD", 1), "glossary": {"WRESBAL": "Reserve Balances, saldos de reservas H.4.1", "TGA": "Treasury General Account, cuenta del Tesoro en la Reserva Federal", "MBS": "Mortgage-Backed Securities", "SOFR": "Secured Overnight Financing Rate", "IORB": "Interest on Reserve Balances", "NTF": "Net Treasury Flow, flujo neto del Tesoro con signo MMT", "DTS": "Daily Treasury Statement", "RRP": "Reverse Repo Facility a un día", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "reserves", "las reservas bancarias (WRESBAL)", True),
        "portfolio": [("central_bank", "series", "treasury_securities", "Treasuries en cartera"), ("central_bank", "series", "mbs", "MBS")],
        "ops": [("central_bank", "series", "on_rrp", "RRP a un día", "stock"), ("central_bank", "series", "primary_credit", "crédito primario de la ventanilla", "stock")],
        "govt": ("central_bank", "series", "tga", "la TGA"),
        "fiscal": {"week": ("fiscal", "derived", "net_treasury_flow_7d", "7 sesiones"), "month": ("fiscal", "derived", "net_treasury_flow_mtd", "mes en curso"), "q13": ("fiscal", "derived", "ntf_60d", "60 sesiones"), "label": "flujo fiscal neto NTF"},
        "issuance": {"gross": ("fiscal", "series", "debt_issues"), "redemptions": ("fiscal", "series", "debt_redemptions"), "freq": "daily"},
        "auctions": [],
        "spread": ("rates", "derived", "sofr_minus_iorb_bps", "SOFR − IORB"), "friction": ("rates", "derived", "friction_confirmed"),
    },
    "eur": {
        "cb": "BCE (Banco Central Europeo)", "tsy": "Tesoros del área euro",
        "unit": (1000.0, "mm EUR", 1), "glossary": {"BCE": "Banco Central Europeo", "APP": "Asset Purchase Programme", "PEPP": "Pandemic Emergency Purchase Programme", "€STR": "Euro Short-Term Rate", "DFR": "Deposit Facility Rate, tipo de la facilidad de depósito", "MRO": "Main Refinancing Operations", "LTRO": "Longer-Term Refinancing Operations", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "excess_liquidity", "el exceso de liquidez del Eurosistema", False),
        "portfolio": [("central_bank", "series", "monpol_securities", "valores de política monetaria en cartera")],
        "portfolio_monthly": [("central_bank", "derived", "app_pepp_total", "APP + PEPP"), ("central_bank", "series", "app_pepp_redemptions", "vencimientos APP + PEPP del mes", "flow")],
        "ops": [("central_bank", "series", "mro_weekly", "MRO", "stock"), ("central_bank", "series", "ltro_weekly", "LTRO", "stock")],
        "govt": ("fiscal", "series", "govt_deposits", "los depósitos de las administraciones en el Eurosistema"),
        "fiscal": {"week": ("fiscal", "derived", "govt_deposits_wow", "−Δ depósitos"), "month": ("fiscal", "derived", "fiscal_impulse_4w", "4 semanas"), "q13": ("fiscal", "derived", "fiscal_impulse_13w", "13 semanas"), "label": "impulso fiscal (−Δ depósitos públicos)", "week_sign": -1},
        "issuance": {"gross": ("fiscal", "derived", "issued_gross"), "redemptions": ("fiscal", "derived", "redeemed_gross"), "freq": "daily"},
        "auctions": [("fiscal", "series", "de_auction_bid_to_cover", "Bund/Schatz: cobertura"), ("fiscal", "series", "de_auction_avg_yield", "rendimiento medio"), ("fiscal", "series", "de_auction_retention", "retención")],
        "spread": ("rates", "derived", "estr_minus_dfr_bps", "€STR − DFR"), "friction": ("rates", "derived", "friction_confirmed"),
    },
    "gbp": {
        "cb": "BoE (Bank of England)", "tsy": "HM Treasury / DMO (Debt Management Office)",
        "unit": (1000.0, "mm GBP", 1), "glossary": {"BoE": "Bank of England", "APF": "Asset Purchase Facility", "STR": "Short-Term Repo", "ILTR": "Indexed Long-Term Repo", "SONIA": "Sterling Overnight Index Average", "CGNCR": "Central Government Net Cash Requirement", "DMO": "Debt Management Office", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "reserves", "las reservas bancarias en el BoE", True),
        "portfolio": [("central_bank", "series", "apf_loan", "préstamo al APF (cartera de gilts)")],
        "ops": [("central_bank", "series", "str_lending", "STR", "stock"), ("central_bank", "series", "ltr_lending", "ILTR", "stock")],
        "govt": ("central_bank", "series", "government_account", "el residuo semanal del Exchequer en el BoE"),
        "fiscal": {"week": ("fiscal", "derived", "exchequer_residual_weekly", "residuo semanal del Exchequer"), "month": ("fiscal", "derived", "net_spending", "mes"), "q13": ("fiscal", "derived", "fiscal_flow_3m_cum", "3 meses"), "label": "gasto neto del gobierno central (CGNCR)", "monthly_only": False},
        "issuance": {"gross": ("fiscal", "derived", "tbill_issued"), "redemptions": ("fiscal", "derived", "tbill_matured"), "freq": "daily"},
        "auctions": [("fiscal", "derived", "tbill_cover", "tender de letras: cobertura"), ("central_bank", "derived", "iltr_cover", "ILTR: cobertura")],
        "spread": ("rates", "derived", "overnight_minus_policy_bps", "SONIA − Bank Rate"), "friction": ("rates", "derived", "overnight_minus_policy_bps", "friction_confirmed"),
    },
    "jpy": {
        "cb": "BoJ (Banco de Japón)", "tsy": "MoF (Ministerio de Finanzas)",
        "unit": (10000.0, "tn JPY", 2), "unit_small": (10.0, "bn JPY", 1), "glossary": {"BoJ": "Banco de Japón", "MoF": "Ministerio de Finanzas", "CAB": "Current Account Balances, saldos en cuenta corriente en el Banco de Japón", "JGB": "Japanese Government Bond", "TONA": "Tokyo Overnight Average Rate", "IOER": "Interest on Excess Reserves", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "cab_daily", "los saldos CAB en el BoJ", True),
        "portfolio": [("central_bank", "series", "jgb_holdings", "cartera de JGB")],
        "ops": [("central_bank", "series", "jgb_purchases_daily", "compras de JGB del día", "flow"), ("central_bank", "series", "slf_daily", "facilidad de préstamo de valores (SLF) del día", "flow")],
        "govt": ("fiscal", "series", "government_account", "los depósitos del gobierno en el BoJ"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_5d_cum", "5 sesiones"), "month": ("fiscal", "derived", "fiscal_flow_20d_cum", "20 sesiones"), "q13": None, "label": "flujo de fondos del Tesoro (treasury funds, signo MMT)"},
        "issuance": {"gross": ("fiscal", "derived", "mof_issued_gross"), "redemptions": ("fiscal", "derived", "mof_redeemed_net"), "freq": "daily",
                     "gross_label": "emisión del MoF por fecha de emisión (JGB + letras) y reembolsos netos de la cartera del BoJ"},
        "auctions": [("fiscal", "derived", "bid_to_cover_superlong", "superlargo: cobertura"), ("fiscal", "derived", "auction_tail_superlong_bp", "tail")],
        "spread": ("rates", "derived", "tona_minus_ioer_bps", "TONA − IOER"), "friction": ("rates", "derived", "friction_confirmed"),
    },
    "chf": {
        "cb": "SNB (Banco Nacional Suizo)", "tsy": "Confederación (Tesorería federal)",
        "unit": (1000.0, "mm CHF", 1), "glossary": {"SNB": "Banco Nacional Suizo", "SARON": "Swiss Average Rate Overnight", "MMDRC": "Money Market Debt Register Claims, letras de la Confederación", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "sight_deposits_domestic_weekly", "los depósitos a la vista de bancos domésticos en el SNB", True),
        "portfolio": [],
        "portfolio_monthly": [("central_bank", "series", "fx_investments", "inversiones en divisas"), ("central_bank", "series", "snb_bills", "SNB Bills"), ("central_bank", "series", "absorbing_repos", "repos de absorción")],
        "ops": [("central_bank", "derived", "bills_maturing_week", "SNB Bills que vencen en la semana", "flow")],
        "govt": ("fiscal", "series", "amounts_due_to_confederation", "los saldos de la Confederación en el SNB"),
        "fiscal": {"week": ("fiscal", "derived", "net_issuance_private_5d", "cinco sesiones, emisión neta"), "month": ("fiscal", "derived", "confed_cash_mom", "−Δ saldo"), "q13": None, "label": "flujo fiscal (−Δ saldos de la Confederación)", "monthly_only": False, "month_sign": -1},
        "issuance": {"gross": ("fiscal", "derived", "confed_issued_gross"), "redemptions": ("fiscal", "derived", "confed_redeemed_gross"), "freq": "daily", "net": ("fiscal", "derived", "net_issuance_month")},
        "auctions": [("fiscal", "derived", "mmdrc_bid_to_cover", "MMDRC: cobertura"), ("fiscal", "derived", "mmdrc_yield_minus_saron_bps", "rendimiento − SARON"), ("fiscal", "derived", "bond_bid_to_cover", "bono: cobertura")],
        "spread": ("rates", "derived", "saron_minus_policy_bps", "SARON − tipo SNB"), "friction": ("rates", "derived", "friction_confirmed"),
    },
    "cad": {
        "cb": "BoC (Banco de Canadá)", "tsy": "Gobierno de Canadá (Receptor General)",
        "unit": (1000.0, "mm CAD", 1), "glossary": {"BoC": "Banco de Canadá", "CORRA": "Canadian Overnight Repo Rate Average", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "reserves", "los saldos de liquidación en el BoC", True),
        "portfolio": [("central_bank", "series", "sovereign_bonds", "bonos del Gobierno de Canadá en cartera"), ("central_bank", "series", "bills", "letras en cartera")],
        "ops": [("central_bank", "series", "liquidity_repos", "repos de liquidez a plazo", "stock")],
        "govt": ("central_bank", "series", "government_account", "la cuenta del Receptor General en el BoC"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_weekly_valet", "semana"), "month": ("fiscal", "derived", "fiscal_flow_weekly_4w", "4 semanas"),
                   "q13": ("fiscal", "derived", "fiscal_flow_weekly_13w", "13 semanas"), "q13_name": "trimestre", "label": "lectura fiscal semanal (−Δ caja del Gobierno en el BoC)"},
        # t515u: F1 opens with the freshest print (daily TOTAL_SETTLEMENT_BALANCES); weekly V36636 stays as control
        "reserves_daily": ("central_bank", "series_v04", "settlement_total", "los saldos de liquidación totales en el BoC (Lynx + RTR, diario)", True),
        "reserves_control": "semanal",
        "issuance": {"gross": ("fiscal", "derived", "issued_private"), "redemptions": ("fiscal", "derived", "matured_private"), "freq": "daily",
                     # t595u: principal and coupons apart (coupons = interest = public spending), desk sign as fiscal.json; v1 leaves F4
                     "principal": ("fiscal", "derived", "net_issuance_principal_5d"), "coupons": ("fiscal", "derived", "bond_coupons_net_5d")},
        "auctions": [("fiscal", "derived", "rg_am_coverage", "subasta matinal del Receptor General: cobertura")],
        "spread": ("rates", "derived", "funding_stress_5d", "CORRA − tipo objetivo (media de 5 días)"), "friction": ("rates", "derived", "funding_stress_5d", "friction_confirmed"),
    },
    "aud": {
        "cb": "RBA (Reserve Bank of Australia)", "tsy": "Tesoro australiano / AOFM (Australian Office of Financial Management)",
        "unit": (1000.0, "mm AUD", 1), "glossary": {"RBA": "Reserve Bank of Australia", "ES": "Exchange Settlement, saldos de liquidación", "OMO": "operaciones de mercado abierto", "AOFM": "Australian Office of Financial Management", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "es_balances_daily", "los saldos ES en el RBA", True),
        "portfolio": [("central_bank", "series", "aud_investments", "inversiones en AUD en cartera")],
        "ops": [("central_bank", "derived", "omo_outstanding", "OMO vivas", "stock")],
        "govt": ("central_bank", "series", "government_account", "la caja del Commonwealth en el RBA"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_weekly", "semana"), "month": ("fiscal", "derived", "fiscal_flow_4w_cum", "4 semanas"),
                   "q13": ("fiscal", "derived", "fiscal_flow_13w_cum", "13 semanas"), "q13_name": "trimestre", "label": "lectura fiscal semanal (−Δ caja del Commonwealth en el RBA)"},
        "issuance": {"gross": ("fiscal", "derived", "aofm_issued_gross"), "redemptions": ("fiscal", "derived", "aofm_redeemed_gross"), "freq": "daily"},
        "auctions": [("fiscal", "derived", "tender_coverage", "tenders de la AOFM: cobertura"), ("fiscal", "derived", "tb_tail_bp", "tail del bono")],
        # t526u: funding level = AONIA − objetivo, media 5 d (método del CAD); F6 uses its Spanish «nivel»
        "spread": ("rates", "derived", "funding_stress_5d", "AONIA − tipo objetivo (media de 5 días)"), "friction": ("rates", "derived", "funding_stress_5d", "friction_confirmed"),
    },
    "nzd": {
        "cb": "RBNZ (Reserve Bank of New Zealand)", "tsy": "Tesoro neozelandés / NZDM (New Zealand Debt Management)",
        "unit": (1000.0, "mm NZD", 1), "glossary": {"RBNZ": "Reserve Bank of New Zealand", "OCR": "Official Cash Rate", "OMO": "operaciones de mercado abierto", "LSAP": "Large Scale Asset Purchases", "NZDM": "New Zealand Debt Management", "MMT": "Modern Monetary Theory", "BC": "banco central"},
        "reserves": ("central_bank", "series", "settlement_cash_daily", "el settlement cash en el RBNZ", False),
        "portfolio": [],
        "portfolio_monthly": [("central_bank", "series", "lsap_holdings", "cartera LSAP"), ("central_bank", "series", "lsap_sales_month", "ventas LSAP del mes", "flow")],
        "ops": [("central_bank", "series", "omo_outstanding", "OMO vivas", "stock")],
        "govt": ("fiscal", "series", "crown_settlement_account", "la cuenta de la Corona en el RBNZ"),
        "fiscal": {"week": ("central_bank", "derived", "residual_flow_5d_cum", "5 sesiones, proxy residual"), "month": ("central_bank", "derived", "residual_flow_20d_cum", "20 sesiones, proxy residual"), "q13": ("fiscal", "derived", "govt_cash_influence", "mes, influencia de caja del gobierno"), "label": "flujo fiscal (proxy residual del settlement cash)"},
        "issuance": {"gross": ("fiscal", "derived", "tender_settled"), "redemptions": ("fiscal", "derived", "bill_matured"), "freq": "daily"},
        "auctions": [("fiscal", "derived", "bond_bid_to_cover", "bono: cobertura"), ("fiscal", "derived", "bond_tail_bp", "tail"), ("fiscal", "derived", "tbill_bid_to_cover", "letra: cobertura"), ("fiscal", "derived", "tbill_yield_minus_ocr_bps", "rendimiento − OCR")],
        "spread": ("rates", "derived", "overnight_interbank_minus_ocr_bps", "interbancario a un día − OCR"), "friction": ("rates", "derived", "friction_confirmed"),
    },
}

CHF_T569U_SPEC = {
        "cb": "SNB (Banco Nacional Suizo)", "tsy": "Tesorería Federal",
        "unit": (1000.0, "mm CHF", 1),
        "glossary": {"SNB": "Banco Nacional Suizo", "SARON": "Swiss Average Rate Overnight", "MMDRC": "Money Market Debt Register Claims"},
        "reserves": ("central_bank", "series", "sight_deposits_domestic_weekly", "depósitos a la vista de bancos nacionales", True),
        "portfolio": [], "portfolio_monthly": [("central_bank", "series", "fx_investments", "inversiones en divisas")],
        "ops": [], "govt": ("fiscal", "series", "amounts_due_to_confederation", "saldos de la Confederación en el SNB"),
        "fiscal": {"week": ("fiscal", "derived", "net_issuance_private_5d", "cinco sesiones"), "month": None, "q13": None, "label": "emisión neta al sector privado"},
        # t578u: net with the desk sign of F3 (net issuance to the private sector, − = drain)
        "issuance": {"gross": ("fiscal", "derived", "confed_issued_gross"), "redemptions": ("fiscal", "derived", "confed_redeemed_gross"), "freq": "daily",
                     "net_sign": -1, "net_effect": True},
        "auctions": [("fiscal", "derived", "mmdrc_bid_to_cover", "MMDRC: demanda de letras")],
        "spread": ("rates", "derived", "saron_minus_policy_bps", "SARON − tipo oficial"),
        "friction": ("rates", "derived", "funding_stress", "friction_confirmed"),
    }

# t547u · vocabulario inglés de las ranuras (solo CAD y AUD, los dos paneles en inglés): mismas claves y mismas rutas que SPEC; solo cambian
# los textos y la unidad «mm» → «bn» (mismo divisor: las mismas cifras).
SPEC_EN: Dict[str, dict] = {
    "jpy": {
        "cb": "Bank of Japan (BoJ)", "tsy": "Ministry of Finance (MoF)",
        "unit": (10000.0, "tn JPY", 2), "unit_small": (10.0, "billion JPY", 1),
        "glossary": {"BoJ": "Bank of Japan", "MoF": "Ministry of Finance", "CAB": "current account balances",
                     "JGB": "Japanese government bond", "TONA": "Tokyo Overnight Average Rate"},
        "reserves": ("central_bank", "series", "cab_daily", "current accounts at the BoJ", True),
        "portfolio": [("central_bank", "series", "jgb_holdings", "JGB holdings")],
        "ops": [("central_bank", "series", "jgb_purchases_daily", "settled JGB purchases", "flow")],
        "govt": ("fiscal", "series", "government_account", "government deposits at the BoJ"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_5d_cum", "five sessions"),
                   "month": None, "q13": None, "label": "Treasury and others: effect on reserves"},
        "issuance": {"gross": ("fiscal", "derived", "mof_issued_gross"), "redemptions": ("fiscal", "derived", "mof_redeemed_net"),
                     "freq": "daily", "reserve_signed": True},
        "auctions": [("fiscal", "derived", "bid_to_cover_superlong", "super-long bond demand"),
                     ("fiscal", "derived", "auction_tail_superlong_bp", "super-long auction tail")],
        "spread": ("rates", "derived", "tona_minus_policy_bps", "TONA minus policy rate"),
        "friction": ("rates", "derived", "friction_confirmed"),
    },
    "chf": {
        "cb": "SNB (Swiss National Bank)", "tsy": "Federal Treasury", "unit": (1000.0, "bn CHF", 1),
        "glossary": {"SNB": "Swiss National Bank", "SARON": "Swiss Average Rate Overnight", "MMDRC": "Money Market Debt Register Claims"},
        "reserves": ("central_bank", "series", "sight_deposits_domestic_weekly", "domestic banks’ sight deposits", True),
        "portfolio_monthly": [("central_bank", "series", "fx_investments", "foreign currency investments")],
        "govt": ("fiscal", "series", "amounts_due_to_confederation", "Confederation balances at the SNB"),
        "fiscal": {"week": ("fiscal", "derived", "net_issuance_private_5d", "five sessions"), "month": None, "q13": None, "label": "net issuance to the private sector"},
        "auctions": [("fiscal", "derived", "mmdrc_bid_to_cover", "MMDRC: Treasury bill demand")],
        "spread": ("rates", "derived", "saron_minus_policy_bps", "SARON − policy rate"),
    },
    "cad": {
        "cb": "BoC (Bank of Canada)", "tsy": "Government of Canada (Receiver General)",
        "unit": (1000.0, "bn CAD", 1), "glossary": {"BoC": "Bank of Canada", "CORRA": "Canadian Overnight Repo Rate Average", "MMT": "Modern Monetary Theory", "CB": "central bank"},
        "reserves": ("central_bank", "series", "reserves", "the settlement balances at the BoC", True),
        "portfolio": [("central_bank", "series", "sovereign_bonds", "Government of Canada bonds held"), ("central_bank", "series", "bills", "bills held")],
        "ops": [("central_bank", "series", "liquidity_repos", "term liquidity repos", "stock")],
        "govt": ("central_bank", "series", "government_account", "the Receiver General account at the BoC"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_weekly_valet", "week"), "month": ("fiscal", "derived", "fiscal_flow_weekly_4w", "4 weeks"),
                   "q13": ("fiscal", "derived", "fiscal_flow_weekly_13w", "13 weeks"), "q13_name": "quarter", "label": "weekly fiscal reading (−Δ Government cash at the BoC)"},
        "reserves_daily": ("central_bank", "series_v04", "settlement_total", "the total settlement balances at the BoC (Lynx + RTR, daily)", True),
        "reserves_control": "weekly",
        "auctions": [("fiscal", "derived", "rg_am_coverage", "Receiver General morning auction: coverage")],
        "spread": ("rates", "derived", "funding_stress_5d", "CORRA − target rate (5-day mean)"),
    },
    "aud": {
        "cb": "RBA (Reserve Bank of Australia)", "tsy": "Australian Treasury / AOFM (Australian Office of Financial Management)",
        "unit": (1000.0, "bn AUD", 1), "glossary": {"RBA": "Reserve Bank of Australia", "ES": "Exchange Settlement", "OMO": "open market operations", "AOFM": "Australian Office of Financial Management", "MMT": "Modern Monetary Theory", "CB": "central bank"},
        "reserves": ("central_bank", "series", "es_balances_daily", "the ES balances at the RBA", True),
        "portfolio": [("central_bank", "series", "aud_investments", "AUD investments held")],
        "ops": [("central_bank", "derived", "omo_outstanding", "OMO stock", "stock")],
        "govt": ("central_bank", "series", "government_account", "the Commonwealth cash at the RBA"),
        "fiscal": {"week": ("fiscal", "derived", "fiscal_flow_weekly", "week"), "month": ("fiscal", "derived", "fiscal_flow_4w_cum", "4 weeks"),
                   "q13": ("fiscal", "derived", "fiscal_flow_13w_cum", "13 weeks"), "q13_name": "quarter", "label": "weekly fiscal reading (−Δ Commonwealth cash at the RBA)"},
        "auctions": [("fiscal", "derived", "tender_coverage", "AOFM tenders: coverage"), ("fiscal", "derived", "tb_tail_bp", "bond tail")],
        "spread": ("rates", "derived", "funding_stress_5d", "AONIA − target rate (5-day mean)"),
    },
}


# ───────────────────────────── formatting (every number goes through here) ─────────────────────────────
class Ledger:
    """Records every numeric token and every directional verb emitted, for the anti-invention gate."""

    def __init__(self):
        self.numbers: List[dict] = []
        self.verbs: List[dict] = []
        self.glossary: List[str] = []
        self.degraded: List[str] = []
        self.structural: List[str] = []  # digit-bearing labels that are names, not measurements (engine tag, component name)

    def num(self, value: float, field: str, kind: str, unit: str = "", decimals: Optional[int] = None) -> str:
        tok = _fmt(value, kind, decimals)
        self.numbers.append({"token": tok, "field": field, "value": value, "kind": kind, "unit": unit})
        return tok

    def verb(self, sign: float, pos: str, neg: str, zero: str, field: str) -> str:
        w = pos if sign > 0 else neg if sign < 0 else zero
        self.verbs.append({"verb": w, "sign": 1 if sign > 0 else -1 if sign < 0 else 0, "field": field})
        return w


def _es(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


# ───────────────────────────── t547u · idioma de la narrativa ─────────────────────────────
# Orden expresa de Sander 6-dic-2026: la narrativa del panel (F1–F7 y log) sale en inglés con las MISMAS plantillas que la española: cada frase
# española tiene su gemela inglesa en _t(es, en), con las mismas cifras (las del ledger) y la misma estructura. El español es el idioma por
# defecto: con lang="es" la salida es byte a byte la de main (test ingest/tests_t548u_identity.py).
_LANG = ["es"]


def _t(es: str, en: str) -> str:
    return en if _LANG[0] == "en" else es


def _win(fq: str) -> tuple:
    return (WINDOWS_EN if _LANG[0] == "en" else WINDOWS)[fq]


def _reg_txt(code) -> str:
    t = REG_EN if _LANG[0] == "en" else REG_ES
    return t.get(code, code)


def _gen_txt(code) -> str:
    t = GEN_EN if _LANG[0] == "en" else GEN_ES
    return t.get(code, code)


def _fmt(v: float, kind: str, decimals: Optional[int] = None) -> str:
    """Spanish number format; the decimals grow until a non-zero value does not round to zero (no rounding across zero)."""
    d = decimals if decimals is not None else {"money": 1, "bps": 1, "pct": 2, "ratio": 2, "rate": 3, "int": 0}.get(kind, 2)
    while d < 4 and v != 0 and round(v, d) == 0:
        d += 1
    s = ("{:,.%df}" % d).format(v)
    if _LANG[0] != "en":
        s = _es(s)
    if v < 0:
        s = "−" + s.lstrip("-")
    return s


def _get(blocks: dict, path: Optional[tuple]) -> Optional[dict]:
    if not path:
        return None
    b, sec, key = path[0], path[1], path[2]
    e = (blocks.get(b) or {}).get(sec, {}).get(key)
    return e if isinstance(e, dict) else None


def _delta(e: dict, n: int) -> Optional[float]:
    sp = e.get("sparkline") or []
    if len(sp) > n and sp[-1] is not None and sp[-1 - n] is not None:
        return float(sp[-1]) - float(sp[-1 - n])
    return None


def _money(L: Ledger, v: float, spec: dict, field: str, signed: bool = True) -> str:
    div, unit, dec = spec["unit"]
    if v != 0 and abs(v / div) < 0.05:  # below the display resolution: print a smaller unit instead of adding decimals
        small = spec.get("unit_small", "mn " + unit.split(" ")[-1])
        # unit_small may be a (divisor, label, decimals) tuple; a bare label means the source unit (divisor 1, no decimals).
        # The label must carry no digits: "×100 mn JPY" left an untraced '100' in the text and the gate withheld the daily_log (JPY 2026-09-11)
        sdiv, unit, sdec = small if isinstance(small, (tuple, list)) else (1.0, small, 0)
        tok = L.num(v / sdiv, field, "money", unit, sdec)
        if signed and v > 0:
            tok = "+" + tok
        return "%s %s" % (tok, unit)
    tok = L.num(v / div, field, "money", unit, dec)
    if signed and v > 0:
        tok = "+" + tok
    return "%s %s" % (tok, unit)


def _freq(e: dict) -> str:
    f = (e or {}).get("frequency") or "weekly"
    return f if f in WINDOWS else "weekly"


def _ord_suffix(n: int) -> str:
    """t547u: sufijo ordinal inglés (1st, 2nd, 3rd, 4th, 11th, 21st…)."""
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def _ordinal(n: int, L: Optional["Ledger"] = None, field: str = "streak") -> str:
    if _LANG[0] == "en":
        return (L.num(n, field, "int") if L is not None else "%d" % n) + _ord_suffix(n)
    if L is not None:
        return L.num(n, field, "int") + ".ª"
    return "%d.ª" % n


_CADENCE_ORDER = ["daily", "weekly", "ten_day", "monthly", "quarterly"]  # regular cadences, fastest first; "event" series never set a cadence


def _cadence(blk: dict) -> Optional[str]:
    """Cadence of the block's as-of: the fastest regular frequency among the series dated on the block's as_of (the series
    that set the as-of); if only event series sit on the as-of, the fastest regular frequency of the block. Published in
    blocks_meta so the UI reads LAG against the cadence (daily 3 d, weekly 10 d, monthly 25 d) instead of one number for all."""
    ser = [v for v in (blk.get("series") or {}).values() if isinstance(v, dict) and v.get("frequency") in _CADENCE_ORDER]
    on_asof = [v["frequency"] for v in ser if v.get("date") == blk.get("as_of")]
    pool = on_asof or [v["frequency"] for v in ser]
    return next((f for f in _CADENCE_ORDER if f in pool), None)


# ───────────────────────────── the seven sentences ─────────────────────────────
def header(blocks: dict) -> Tuple[str, dict]:
    parts, meta = [], {}
    names = {"central_bank": "CB", "fiscal": "Treasury", "rates": "rates", "banking": "banking"} if _LANG[0] == "en" else {"central_bank": "BC", "fiscal": "Tesoro", "rates": "tipos", "banking": "banca"}
    for b in BLOCKS:
        blk = blocks.get(b)
        if not blk:
            continue
        st = (blk.get("source_health") or {}).get("status", "unavailable")
        sh = blk.get("source_health") or {}
        ser = [v for v in (blk.get("series") or {}).values() if isinstance(v, dict)]
        meta[b] = {"as_of": blk.get("as_of"), "status": st, "cadence": _cadence(blk),
                   # why a block is not fresh (audit 2026-09-12: "NZD Tesoro stale at 2 days" was one missing monthly series, not age)
                   "series_loaded": sh.get("series_loaded"), "series_expected": sh.get("series_expected"),
                   "series_stale": sorted(k for k, v in (blk.get("series") or {}).items() if isinstance(v, dict) and v.get("status") == "stale"),
                   "series_missing": sorted(k for k, v in (blk.get("series") or {}).items() if isinstance(v, dict) and v.get("status") == "unavailable")}
        parts.append("%s: as-of %s, %s" % (names[b], blk.get("as_of"), (FRESH_EN if _LANG[0] == "en" else FRESH_ES).get(st, st)))
    latest = max([m["as_of"] for m in meta.values() if m.get("as_of")] or ["—"])
    return _t("Datos hasta %s (%s).", "Data through %s (%s).") % (latest, "; ".join(parts)), meta


def _engine_tag(regime: dict, block: str, L: Ledger) -> str:
    """' (motor v0.4, componente <name>)' for a block read by engine v0.4; the tag and the component name are structural labels for the gate."""
    r = (regime.get("regimes", {}).get(block) or {})
    if r.get("engine") != "0.4":
        return ""
    name = (r.get("component") or {}).get("name") or "—"
    L.structural += ["v0.4", name]
    return _t(" (motor v0.4, componente %s)", " (engine v0.4, component %s)") % name


def f1_reserves(ccy: str, blocks: dict, regime: dict, streak: int, L: Ledger, spec: dict) -> str:
    e = _get(blocks, spec["reserves"])
    label = spec["reserves"][3]
    fld = ".".join(spec["reserves"][:3])
    reg = (regime.get("regimes", {}).get("central_bank") or {}).get("regime", "NO DATA")
    if not e or e.get("value") is None:
        L.degraded.append("F1: reserves unavailable")
        return _t("F1. %s: sin dato publicado en el JSON de hoy; régimen del BC %s (%s lectura consecutiva)%s.", "F1. %s: no datum published in today's JSON; CB regime %s (%s consecutive reading)%s.") % (label.capitalize(), _reg_txt(reg), _ordinal(streak, L, "streaks.central_bank"), _engine_tag(regime, "central_bank", L))
    fq = _freq(e)
    w1, w2, n1, n2 = _win(fq)
    d1, d2 = _delta(e, n1), _delta(e, n2)
    div, unit, dec = spec["unit"]
    ed = _get(blocks, spec["reserves_daily"]) if spec.get("reserves_daily") else None
    if ed and ed.get("value") is not None:
        # t515u (CAD): the freshest print opens F1 — daily total (value, date, 5- and 20-session change; the series starts at the RTR
        # break, so no window crosses it); the weekly series is the control. The BC regime engine is not touched here.
        dfld = ".".join(spec["reserves_daily"][:3])
        dlabel = spec["reserves_daily"][3]
        dw1, dw2, dn1, dn2 = _win("daily")
        dd1, dd2 = _delta(ed, dn1), _delta(ed, dn2)
        s = "F1. %s" % dlabel[0].upper() + dlabel[1:]
        dlvl = L.num(ed["value"] / div, dfld + ".value", "money", unit, dec)
        if dd1 is None:
            s += _t(" están en %s %s (%s)", " stand at %s %s (%s)") % (dlvl, unit, ed.get("date"))
        else:
            v = L.verb(dd1, _t("subieron", "rose"), _t("cayeron", "fell"), _t("no variaron", "were unchanged"), dfld + ".delta_%d" % dn1)
            s += _t(" %s %s en %s", " %s %s over %s") % (v, _money(L, dd1, spec, dfld + ".delta_%d" % dn1), dw1)
            if dd2 is not None:
                s += _t(" y %s en %s", " and %s over %s") % (_money(L, dd2, spec, dfld + ".delta_%d" % dn2), dw2)
            s += _t(", hasta %s %s (%s)", ", to %s %s (%s)") % (dlvl, unit, ed.get("date"))
        ctl = _t("; %s al %s (control): %s %s", "; %s at %s (control): %s %s") % (spec.get("reserves_control", _t("semanal", "weekly")), e.get("date"), L.num(e["value"] / div, fld + ".value", "money", unit, dec), unit)
        if d1 is not None:
            ctl += _t(", %s en %s", ", %s over %s") % (_money(L, d1, spec, fld + ".delta_%d" % n1), w1)
        s += ctl
    else:
        s = None
    if s is not None:
        pass  # daily opening already written (CAD)
    elif d1 is None:
        lvl = L.num(e["value"] / div, fld + ".value", "money", unit, dec)
        s = "F1. %s" % label[0].upper() + label[1:]
        L.degraded.append("F1: short history (%s)" % fq)
        s += _t(" están en %s %s (%s); variación no calculable con la historia publicada", " stand at %s %s (%s); change not computable with the published history") % (lvl, unit, e.get("date"))
    else:
        lvl = L.num(e["value"] / div, fld + ".value", "money", unit, dec)
        s = "F1. %s" % label[0].upper() + label[1:]
        plural = spec["reserves"][4]
        v = L.verb(d1, _t("subieron" if plural else "subió", "rose"), _t("cayeron" if plural else "cayó", "fell"), _t("no variaron" if plural else "no varió", "were unchanged" if plural else "was unchanged"), fld + ".delta_%d" % n1)
        s += _t(" %s %s en %s", " %s %s over %s") % (v, _money(L, d1, spec, fld + ".delta_%d" % n1), w1)
        if d2 is not None:
            s += _t(" y %s en %s", " and %s over %s") % (_money(L, d2, spec, fld + ".delta_%d" % n2), w2)
        s += _t(", hasta %s %s (%s)", ", to %s %s (%s)") % (lvl, unit, e.get("date"))
    st = (regime.get("regimes", {}).get("central_bank") or {}).get("state") or {}
    # round 2, idea F (CURSOR F-CLOCK): the change above is the window of the series; the regime reads another clock — say which
    clock = _t("cinco sesiones en % del stock", "five sessions in % of the stock") if (regime.get("regimes", {}).get("central_bank") or {}).get("engine") == "0.4" else _t("media de siete días del score de era", "seven-day mean of the era score")
    s += _t("; régimen del BC (reloj: %s, no la variación anterior): %s, %s lectura consecutiva%s", "; CB regime (clock: %s, not the change above): %s, %s consecutive reading%s") % (clock, _reg_txt(reg), _ordinal(streak, L, "streaks.central_bank"), _engine_tag(regime, "central_bank", L))
    if st.get("candidate") and st.get("candidate") != reg:
        s += _t(" (candidato %s desde %s, pendiente %s días)", " (candidate %s since %s, pending %s days)") % (_reg_txt(st["candidate"]), st.get("candidate_since"), L.num(st.get("pending_days") or 0, "regime.central_bank.state.pending_days", "int"))
    return s + "."


def f2_portfolio(ccy: str, blocks: dict, L: Ledger, spec: dict) -> str:
    parts = []
    for b, sec, key, label in spec.get("portfolio", []):
        e = _get(blocks, (b, sec, key))
        if not e or e.get("value") is None:
            continue
        fq = _freq(e)
        d = _delta(e, WINDOWS[fq][2])
        fld = "%s.%s.%s" % (b, sec, key)
        if d is None:
            parts.append(_t("%s: stock %s (%s), variación no calculable", "%s: stock %s (%s), change not computable") % (label, _money(L, e["value"], spec, fld + ".value", signed=False), e.get("date")))
            continue
        v = L.verb(d, _t("creció", "grew"), _t("cayó", "fell"), _t("no varió", "was unchanged"), fld + ".delta")
        parts.append(_t("%s %s %s en %s (%s)", "%s %s %s over %s (%s)") % (label, v, _money(L, d, spec, fld + ".delta"), _win(fq)[0], e.get("date")))
    for item in spec.get("portfolio_monthly", []):
        b, sec, key, label = item[:4]
        e = _get(blocks, (b, sec, key))
        if not e or e.get("value") is None:
            continue
        fld = "%s.%s.%s" % (b, sec, key)
        if len(item) > 4 and item[4] == "flow":
            # t516u (regla de Sander, todas las divisas): only-monthly datum → the monthly with its real date, as reference; no filler phrase
            parts.append(_t("%s: %s (referencia mensual, %s)", "%s: %s (monthly reference, %s)") % (label, _money(L, e["value"], spec, fld + ".value", signed=False), e.get("date")))
            if not spec.get("portfolio"):
                L.degraded.append("F2: monthly flow only (%s)" % key)
            continue
        d = _delta(e, 1)
        txt = _t("%s (referencia mensual): stock de %s %s", "%s (monthly reference): stock at %s %s") % (label, e.get("date"), _money(L, e["value"], spec, fld + ".value", signed=False))
        if d is not None:
            txt += _t(", %s en el mes", ", %s in the month") % _money(L, d, spec, fld + ".delta_1")
        parts.append(txt)
        if not spec.get("portfolio"):
            L.degraded.append("F2: monthly stock only (%s)" % key)
    ops = []
    for b, sec, key, label, kind in spec.get("ops", []):
        e = _get(blocks, (b, sec, key))
        if not e or e.get("value") is None:
            continue
        fld = "%s.%s.%s" % (b, sec, key)
        if kind == "flow":
            ops.append("%s: %s (%s)" % (label, _money(L, e["value"], spec, fld + ".value"), e.get("date")))
        else:
            d = _delta(e, WINDOWS[_freq(e)][2])
            txt = _t("%s: %s vivos", "%s: %s outstanding") % (label, _money(L, e["value"], spec, fld + ".value", signed=False))
            if d is not None:
                txt += _t(" (%s en %s)", " (%s over %s)") % (_money(L, d, spec, fld + ".delta"), _win(_freq(e))[0])
            ops.append(txt)
    parts = ops + parts if spec.get("jpy_settlement") else parts + ops
    if not parts:
        L.degraded.append("F2: no portfolio/operations fields")
        return _t("F2. Cartera y operaciones del BC: la fuente no publica flujo ni stock en el JSON de hoy.", "F2. CB holdings and operations: the source publishes neither flow nor stock in today's JSON.")
    return _t("F2. Cartera y operaciones del %s — %s.", "F2. %s holdings and operations — %s.") % (spec["cb"], "; ".join(parts))


def f3_treasury(ccy: str, blocks: dict, regime: dict, streak: int, L: Ledger, spec: dict) -> str:
    fi = spec["fiscal"]
    reg = (regime.get("regimes", {}).get("fiscal") or {}).get("regime", "NO DATA")
    parts = []
    if spec.get("jpy_settlement"):
        source = ("fiscal", "series", "treasury_funds_daily")
        daily = _get(blocks, source)
        if daily and daily.get("status") == "fresh" and daily.get("value") is not None:
            label = _t("Tesoro y otros: efecto en reservas", "Treasury and others: effect on reserves")
            parts.append("%s %s (%s)" % (label, _money(L, daily["value"], spec, ".".join(source) + ".value"), daily["date"]))
    g = _get(blocks, spec["govt"]) if spec.get("govt") else None
    if g and g.get("value") is not None:
        fld = ".".join(spec["govt"][:3])
        fq = _freq(g)
        d = _delta(g, WINDOWS[fq][2])
        if spec.get("govt_control"):
            parts.append(_t("%s, referencia: %s (%s)", "%s, reference: %s (%s)") %
                         (spec["govt"][3], _money(L, g["value"], spec, fld + ".value", signed=False), g.get("date")))
        elif d is not None:
            v = L.verb(d, _t("subió", "rose"), _t("bajó", "fell"), _t("no varió", "was unchanged"), fld + ".delta")
            eff = L.verb(-d, _t("alimenta", "feeds"), _t("drena", "drains"), _t("no mueve", "does not move"), fld + ".reserve_effect")
            parts.append(_t("%s %s %s en %s, hasta %s (%s): este flujo %s las reservas del sistema", "%s %s %s over %s, to %s (%s): this flow %s system reserves") % (spec["govt"][3][0].upper() + spec["govt"][3][1:], v, _money(L, d, spec, fld + ".delta"), _win(fq)[0], _money(L, g["value"], spec, fld + ".value", signed=False), g.get("date"), eff))
        else:
            parts.append(_t("%s: %s (%s), variación no calculable", "%s: %s (%s), change not computable") % (spec["govt"][3], _money(L, g["value"], spec, fld + ".value", signed=False), g.get("date")))
    else:
        L.degraded.append("F3: government account not in JSON")
        parts.append(_t("cuenta del gobierno en el BC: no publicada en el JSON de hoy", "government account at the CB: not published in today's JSON"))
    fl = []
    q13_name = fi.get("q13_name", _t("trimestre móvil", "rolling quarter"))
    for k, name in (("week", _t("semana", "week")), ("month", _t("mes", "month")), ("q13", q13_name)):
        path = fi.get(k)
        e = _get(blocks, path) if path else None
        if e and e.get("value") is not None:
            sign = fi.get(k + "_sign", 1)
            fld = ".".join(path[:3])
            win = "" if path[3] in (name, _t("mes en curso", "month to date")) and k != "q13" else " (%s)" % path[3]
            fl.append("%s%s %s" % (name, win, _money(L, sign * e["value"], spec, fld + ".value" + (".neg" if sign < 0 else ""))))
        # t515u (regla de Sander para todas las divisas): a datum that does not exist is omitted (never a «not published by the source» filler)
    if fi.get("monthly_only"):
        L.degraded.append("F3: monthly fiscal series only")
    if fl:
        parts.append("%s: %s" % (fi["label"], ", ".join(fl)))
    parts.append(_t("régimen del Tesoro: %s, %s lectura consecutiva%s", "Treasury regime: %s, %s consecutive reading%s") % (_reg_txt(reg), _ordinal(streak, L, "streaks.fiscal"), _engine_tag(regime, "fiscal", L)))
    fr = regime.get("regimes", {}).get("fiscal") or {}
    if fr.get("composite_relative"):  # lote 1: the band of the score is not the sign of the flow
        parts.append(_t(fr["composite_relative"]["label_es"].lower(), fr["composite_relative"]["label"].lower()))
    if fr.get("coverage_note"):
        parts.append(_t(fr["coverage_note_es"], fr["coverage_note"]).rstrip("."))
    return "F3. %s — %s." % (spec["tsy"], "; ".join(parts))


def f4_issuance(ccy: str, blocks: dict, L: Ledger, spec: dict) -> str:
    iss = spec["issuance"]
    parts = []
    gross = _get(blocks, iss.get("gross")) if iss.get("gross") else None
    red = _get(blocks, iss.get("redemptions")) if iss.get("redemptions") else None
    pe = _get(blocks, iss["principal"]) if iss.get("principal") else None
    if pe and pe.get("value") is not None:
        # t595u (CAD): net issuance of principal and coupons on separate lines, one sign (− = drain) as fiscal.json
        def _eff(v):
            return _t(" (drena)", " (drain)") if v < 0 else _t(" (inyecta)", " (injection)") if v > 0 else ""
        txt = _t("emisión neta de principal en cinco sesiones %s%s", "five-session net issuance of principal %s%s") % (
            _money(L, pe["value"], spec, ".".join(iss["principal"][:3]) + ".value"), _eff(pe["value"]))
        ce = _get(blocks, iss["coupons"]) if iss.get("coupons") else None
        if ce and ce.get("value") is not None:
            txt += _t("; cupones (intereses del Estado = gasto público) en cinco sesiones %s%s", "; coupons (government interest = public spending) over five sessions %s%s") % (
                _money(L, ce["value"], spec, ".".join(iss["coupons"][:3]) + ".value"), _eff(ce["value"]))
        parts.append("%s (%s)" % (txt, pe.get("date")))
        gross = None
        iss = dict(iss, net=None, _split=True)
    if iss.get("net"):
        n = _get(blocks, iss["net"])
        if n and n.get("value") is not None:
            parts.append(_t("emisión neta del mes %s (%s)", "net issuance in the month %s (%s)") % (_money(L, n["value"], spec, ".".join(iss["net"][:3]) + ".value"), n.get("date")))
    if gross and gross.get("value") is not None:
        gs = iss.get("gross_sign", 1)
        fq = iss.get("freq", "daily")
        gf = ".".join(iss["gross"][:3])
        if fq == "daily":
            sp_g, sp_r = gross.get("sparkline") or [], (red or {}).get("sparkline") or []
            if len(sp_g) >= 5 and red and len(sp_r) >= 5 and None not in sp_g[-5:] + sp_r[-5:]:
                g5, r5 = sum(sp_g[-5:]), sum(sp_r[-5:])
                if iss.get("net_sign") or iss.get("reserve_signed"):
                    # t578u (CHF): one sign convention for the fiscal net in the whole panel — net to the private sector, − = drain (as F3)
                    net5 = g5 + r5 if iss.get("reserve_signed") else iss["net_sign"] * (g5 - r5)
                    eff = _t(" (drena)", " (drain)") if net5 < 0 else _t(" (inyecta)", " (injection)") if net5 > 0 else ""
                    parts.append(_t("emisión bruta de cinco sesiones %s, vencimientos %s, neta %s%s (%s)", "five-session gross issuance %s, maturities %s, net %s%s (%s)") % (_money(L, g5, spec, gf + ".sum5", signed=False), _money(L, r5, spec, ".".join(iss["redemptions"][:3]) + ".sum5", signed=False), _money(L, net5, spec, gf + ".net5"), eff, gross.get("date")))
                else:
                    parts.append(_t("emisión bruta de cinco sesiones %s, vencimientos %s, neta %s (%s)", "five-session gross issuance %s, maturities %s, net %s (%s)") % (_money(L, g5, spec, gf + ".sum5", signed=False), _money(L, r5, spec, ".".join(iss["redemptions"][:3]) + ".sum5", signed=False), _money(L, g5 - r5, spec, gf + ".net5"), gross.get("date")))
            else:
                parts.append(_t("emisión bruta del día %s (%s)", "gross issuance on the day %s (%s)") % (_money(L, gross["value"], spec, gf + ".value", signed=False), gross.get("date")))
        elif red and red.get("value") is not None:
            gv, rv = gs * gross["value"], abs(red["value"])
            parts.append(_t("emisión bruta %s %s, vencimientos %s, neta %s", "gross issuance %s %s, maturities %s, net %s") % (iss.get("gross_label", _t("del mes", "in the month")), _money(L, gv, spec, gf + ".value", signed=False), _money(L, rv, spec, ".".join(iss["redemptions"][:3]) + ".value", signed=False), _money(L, gv - rv, spec, gf + ".net")))
        else:
            # t516u: missing redemptions are omitted (no filler phrase)
            parts.append("%s %s (%s)" % (iss.get("gross_label", _t("emisión bruta", "gross issuance")), _money(L, gs * gross["value"], spec, gf + ".value", signed=False), gross.get("date")))
            L.degraded.append("F4: no redemptions")
    elif not iss.get("net") and not iss.get("_split"):
        parts.append(_t("emisión y vencimientos: no publicados en el JSON de hoy; emisión neta no calculable", "issuance and maturities: not published in today's JSON; net issuance not computable"))
        L.degraded.append("F4: no issuance fields")
    au = []
    for b, sec, key, label in spec.get("auctions", []):
        e = _get(blocks, (b, sec, key))
        if not e or e.get("value") is None:
            continue
        fld = "%s.%s.%s" % (b, sec, key)
        u = (e.get("unit") or "").lower()
        if "million" in u and "retention" in key:  # EUR: de_auction_retention is € m, not a share → money token
            au.append("%s %s (%s)" % (label, _money(L, e["value"], spec, fld + ".value", signed=False), e.get("date")))
            continue
        kind = ("ratio" if any(t in key for t in ("bid_to_cover", "coverage", "btc")) else "bps" if ("bp" in key or "bp" in u) else "pct" if "retention" in key else
                "rate" if "yield" in key else "ratio" if u in ("x", "ratio") else "pct" if "%" in u else "rate")
        tok = L.num(e["value"], fld + ".value", kind, u)
        suffix = {"bps": _t(" pb", " bp"), "ratio": "×", "pct": " %", "rate": " %"}[kind]
        lvl = e.get("level")
        au.append("%s %s%s (%s%s)" % (label, tok, suffix, e.get("date"), ", %s" % lvl if lvl in ("WATCH", "STRESS", "CRISIS") else _t(", sin señal", ", no signal")))
    if au:
        parts.append(_t("subastas: ", "auctions: ") + ", ".join(au))
    else:
        parts.append(_t("subastas: sin resultado en el JSON de hoy", "auctions: no result in today's JSON"))
    return _t("F4. Emisión y subastas — %s.", "F4. Issuance and auctions — %s.") % "; ".join(parts)


MECHANISM = {
    ("DRAIN", "INJECTION"): "el Tesoro inyecta y el BC drena: el BC compensa el impulso fiscal",
    ("INJECTION", "DRAIN"): "el Tesoro drena y el BC no compensa hacia abajo: el BC inyecta contra el drenaje fiscal",
    ("DRAIN", "DRAIN"): "el Tesoro drena y el BC drena: los dos brazos retiran reservas",
    ("INJECTION", "INJECTION"): "el Tesoro inyecta y el BC inyecta: los dos brazos añaden reservas",
    ("DRAIN", "NEUTRAL"): "el Tesoro está neutro y el BC drena: el drenaje viene del BC",
    ("INJECTION", "NEUTRAL"): "el Tesoro está neutro y el BC inyecta: la inyección viene del BC",
    ("NEUTRAL", "DRAIN"): "el Tesoro drena y el BC no compensa: el drenaje viene del Tesoro",
    ("NEUTRAL", "INJECTION"): "el Tesoro inyecta y el BC no compensa: la inyección viene del Tesoro",
    ("NEUTRAL", "NEUTRAL"): "ni el Tesoro ni el BC mueven las reservas fuera de su banda de era",
}
MECHANISM_EN = {  # t547u: gemela inglesa de MECHANISM (mismas claves)
    ("DRAIN", "INJECTION"): "the Treasury injects and the CB drains: the CB offsets the fiscal impulse",
    ("INJECTION", "DRAIN"): "the Treasury drains and the CB does not offset downward: the CB injects against the fiscal drain",
    ("DRAIN", "DRAIN"): "the Treasury drains and the CB drains: both arms withdraw reserves",
    ("INJECTION", "INJECTION"): "the Treasury injects and the CB injects: both arms add reserves",
    ("DRAIN", "NEUTRAL"): "the Treasury is neutral and the CB drains: the drain comes from the CB",
    ("INJECTION", "NEUTRAL"): "the Treasury is neutral and the CB injects: the injection comes from the CB",
    ("NEUTRAL", "DRAIN"): "the Treasury drains and the CB does not offset: the drain comes from the Treasury",
    ("NEUTRAL", "INJECTION"): "the Treasury injects and the CB does not offset: the injection comes from the Treasury",
    ("NEUTRAL", "NEUTRAL"): "neither the Treasury nor the CB moves reserves outside its era band",
}


def _issuance_5d(blocks: Optional[dict]) -> Optional[dict]:
    fi = (blocks or {}).get("fiscal") or {}
    derived = fi.get("derived") or {}
    for key in ("net_issuance_private_5d", "net_issuance_5d", "net_issuance_principal_5d"):
        entry = derived.get(key)
        if isinstance(entry, dict) and isinstance(entry.get("value"), (int, float)):
            return entry
    return None


def _omo_5d(blocks: Optional[dict]) -> Optional[float]:
    cb = (blocks or {}).get("central_bank") or {}
    entry = (cb.get("derived") or {}).get("omo_net_5d")
    if isinstance(entry, dict) and isinstance(entry.get("value"), (int, float)):
        return float(entry["value"])
    return None


def _fiscal_lags_reserves(regime: dict, blocks: Optional[dict]) -> bool:
    R = regime.get("regimes") or {}
    fi_asof = (R.get("fiscal") or {}).get("as_of") or ((blocks or {}).get("fiscal") or {}).get("as_of")
    cb_asof = (R.get("central_bank") or {}).get("as_of") or ((blocks or {}).get("central_bank") or {}).get("as_of")
    reserves = (((blocks or {}).get("central_bank") or {}).get("series") or {})
    for key in ("es_balances_daily", "reserves", "settlement_cash_daily"):
        day = (reserves.get(key) or {}).get("date")
        if day:
            cb_asof = max(x for x in (cb_asof, day) if x)
            break
    return bool(fi_asof and cb_asof and fi_asof < cb_asof)


def _issuance_dominates(blocks: Optional[dict]) -> bool:
    iss = _issuance_5d(blocks)
    if not iss:
        return False
    omo = _omo_5d(blocks)
    if omo is None:
        return False
    return abs(float(iss["value"])) > abs(omo)


def _qualify_neutral_treasury(cb: str, fi: str, regime: dict, blocks: Optional[dict], L: Ledger, spec: dict) -> Optional[str]:
    """Honest F5 when Treasury votes NEUTRAL: do not attribute the reserve move exclusively to the CB."""
    if fi != "NEUTRAL" or cb not in ("INJECTION", "DRAIN"):
        return None
    lag = _fiscal_lags_reserves(regime, blocks)
    dominates = _issuance_dominates(blocks)
    # DRAIN+NEUTRAL keeps the default mechanism unless issuance dominates or the fiscal clock is
    # materially behind reserves. A one-day lag is the ordinary weekly/daily offset and must not
    # rewrite the frozen t548u identity sentences.
    lag_days = 0
    if lag:
        R = regime.get("regimes") or {}
        fi_asof = (R.get("fiscal") or {}).get("as_of") or ((blocks or {}).get("fiscal") or {}).get("as_of")
        cb_asof = (R.get("central_bank") or {}).get("as_of") or ((blocks or {}).get("central_bank") or {}).get("as_of")
        try:
            lag_days = (date.fromisoformat(cb_asof) - date.fromisoformat(fi_asof)).days
        except (TypeError, ValueError):
            lag_days = 0
    if cb == "DRAIN" and not (dominates or lag_days >= 2):
        return None
    R = regime.get("regimes") or {}
    fi_asof = (R.get("fiscal") or {}).get("as_of") or ((blocks or {}).get("fiscal") or {}).get("as_of") or "—"
    cb_vote = _reg_txt(cb)
    fi_vote = _reg_txt(fi)
    parts = [_t("el bloque BC vota %s y el bloque Tesoro vota %s a su as-of %s",
                "the CB block votes %s and the Treasury block votes %s as of %s") % (cb_vote, fi_vote, fi_asof)]
    iss = _issuance_5d(blocks)
    if iss:
        token = _money(L, float(iss["value"]), spec, "fiscal.derived.net_issuance_private_5d.value")
        day = iss.get("date") or "—"
        parts.append(_t("la emisión neta del Tesoro en 5 sesiones (− = drena) registra %s (%s)",
                        "5-session net Treasury issuance (− = drain) prints %s (%s)") % (token, day))
    if lag:
        cb_asof = (R.get("central_bank") or {}).get("as_of") or ((blocks or {}).get("central_bank") or {}).get("as_of")
        parts.append(_t("el as-of fiscal va por detrás de las reservas (%s)",
                        "the fiscal as-of lags reserves (%s)") % (cb_asof or "—"))
    parts.append(_t("la lectura de reservas no se atribuye solo al BC",
                    "the reserve reading is not attributed to the CB alone"))
    return "; ".join(parts)


def f5_regime(ccy: str, regime: dict, streak: int, L: Ledger, spec: dict, blocks: Optional[dict] = None) -> Tuple[str, str]:
    R = regime.get("regimes", {})
    g = R.get("general") or {}
    label = g.get("regime") or regime.get("regime") or "NO SIGNAL"
    cb = (R.get("central_bank") or {}).get("regime", "NO DATA")
    fi = (R.get("fiscal") or {}).get("regime", "NO DATA")
    missing = [n for n, r in ((_t("BC", "CB"), cb), (_t("Tesoro", "Treasury"), fi)) if r in ("NO SIGNAL", "NO DATA")]
    mech = (MECHANISM_EN if _LANG[0] == "en" else MECHANISM).get((cb, fi), (_t("sin lectura de mecanismo: %s sin dato en esta pasada, sin acuerdo posible entre bloques; el régimen general no se mueve por ausencia de datos", "no mechanism reading: %s without data in this pass, no agreement possible between blocks; the general regime does not move for lack of data") % _t(" y ", " and ").join(missing)) if missing else _t("sin lectura de mecanismo: falta el régimen de un bloque", "no mechanism reading: one block's regime is missing"))
    qualified = _qualify_neutral_treasury(cb, fi, regime, blocks, L, spec)
    if qualified:
        mech = qualified
    s = _t("F5. Régimen general del motor: %s (%s lectura consecutiva); %s", "F5. Engine general regime: %s (%s consecutive reading); %s") % (_gen_txt(label), _ordinal(streak, L, "streaks.general"), mech)
    gate = g.get("price_gate")
    if gate:
        s += _t("; puerta de precio activa (reservas amplias y fricción confirmada)", "; price gate active (ample reserves and confirmed friction)")
    else:
        s += _t("; puerta de precio no activa", "; price gate not active")
    era = g.get("era_weeks")
    if era is not None:
        s += _t("; cortes de era de %s semanas", "; era cuts of %s weeks") % L.num(era, "regime.general.era_weeks", "int")
    return s + ".", label


def f6_price(ccy: str, blocks: dict, L: Ledger, spec: dict) -> str:
    e = _get(blocks, spec["spread"])
    if not e or e.get("value") is None:
        L.degraded.append("F6: spread unavailable")
        return _t("F6. Precio del dinero: el spread %s no está publicado en el JSON de hoy.", "F6. Price of money: the spread %s is not published in today's JSON.") % spec["spread"][3]
    fld = ".".join(spec["spread"][:3])
    tok = L.num(e["value"], fld + ".value", "bps", "bps")
    lvl = e.get("nivel") or e.get("level") or "—"  # t521u: la medida CAD funding_stress_5d publica su nivel en español
    if _LANG[0] == "en":  # t547u: el nivel sale con su nombre inglés desde el código (financiación: NORMAL / FRICTION / STRESS / CRISIS)
        lvl = (LEVEL_EN_FUNDING if spec["spread"][2] in _FUNDING_KEYS else LEVEL_EN_SERIES).get(e.get("level"), e.get("level") or "—")
    elif lvl == "SAFE":  # t572u (Sander, 7-dic-2026): el texto español dice NORMAL; el código interno del JSON sigue siendo SAFE
        lvl = "NORMAL"
    fr = None
    if spec.get("friction"):
        p = spec["friction"]
        fe = _get(blocks, p[:3])
        if fe is not None:
            fr = fe.get(p[3]) if len(p) > 3 else fe.get("value")
    fr_txt = _t("fricción confirmada", "friction confirmed") if fr is True else _t("fricción no confirmada", "friction not confirmed") if fr is False else _t("fricción: sin cálculo publicado", "friction: no published calculation")
    if fr is None:
        L.degraded.append("F6: friction flag missing")
    v = L.verb(e["value"], _t("por encima", "above"), _t("por debajo", "below"), _t("al nivel", "at the level of"), fld + ".sign")
    return _t("F6. Precio del dinero: %s %s pb (%s), el mercado paga %s del tipo del BC; %s. Confirma, no determina.", "F6. Price of money: %s %s bp (%s), the market pays %s the CB rate; %s. It confirms, it does not determine.") % (spec["spread"][3], tok, lvl, v, fr_txt)


# t547u · palabras y textos del jefe de mesa (data/mesa/jefe.json, común a las 8 divisas; no se toca): su inglés vive aquí y viaja en
# agent.json → jefe_en solo para el CAD y el AUD. Un texto sin inglés sale tal cual y queda en la lista de faltantes.
JEFE_WORDS_EN = {"abundante": "ample", "escasa": "scarce", "vulnerable": "vulnerable", "sin señal": "no signal", "sin señal (compresión)": "no signal (compression)",
                 "contable": "accounting", "proxy": "proxy", "unilateral": "one-sided", "estable": "stable", "provisional": "provisional"}
JEFE_TEXT_EN = {"mapa de flujo de reservas a un trimestre, 8–13 s (IC pequeño y validado: mapa, no libro)": "quarterly reserve-flow map, 8–13 w (small, validated IC: a map, not a book)",
                "impulso fiscal a un trimestre, 13–26 s (más firme a 26)": "quarterly fiscal impulse, 13–26 w (firmer at 26)",
                "sin panel": "no panel", "impulso fiscal": "fiscal impulse"}


def _jefe_txt(x):
    """Texto del jefe en el idioma de la narrativa (inglés: JEFE_WORDS_EN / JEFE_TEXT_EN / texts_en; si falta, tal cual)."""
    if _LANG[0] != "en" or not isinstance(x, str):
        return x
    if x in JEFE_WORDS_EN:
        return JEFE_WORDS_EN[x]
    if x in JEFE_TEXT_EN:
        return JEFE_TEXT_EN[x]
    from . import texts_en as TE
    en, ok = TE.to_en(x)
    return en if ok else x


def f7_jefe(ccy: str, jefe: dict, L: Ledger, spec: dict) -> str:
    if not jefe or jefe.get("status") != "ok":
        L.degraded.append("F7: jefe unavailable")
        return _t("F7. Jefe de mesa: ranking transversal no calculable hoy (%s).", "F7. Desk chief: cross-sectional ranking not computable today (%s).") % _jefe_txt((jefe or {}).get("reason", "sin panel"))
    me = ccy.upper()
    items = []
    for r in jefe["ranking"]:
        items.append("%s %s %s %% (Z %s)" % (L.num(r["rank"], "jefe.ranking.%s.rank" % r["ccy"], "int"), r["ccy"], L.num(r["d13_pct"], "jefe.ranking.%s.d13_pct" % r["ccy"], "pct", "%", 1), L.num(r["z"], "jefe.ranking.%s.z" % r["ccy"], "pct", "Z", 2)))
    mine = next((r for r in jefe["ranking"] if r["ccy"] == me), None)
    s = _t("F7. Jefe de mesa (viernes %s; Δ13 semanas de reservas del BC en %% del stock, Z transversal; %s): %s", "F7. Desk chief (Friday %s; Δ13 weeks of CB reserves in %% of the stock, cross-sectional Z; %s): %s") % (jefe["as_of_friday"], _jefe_txt(jefe["label"]), "; ".join(items))
    if mine:
        pos = L.num(mine["rank"], "jefe.ranking.%s.rank" % me, "int")
        s += _t(". %s ocupa la posición %s de %s", ". %s ranks %s of %s") % (me, pos, L.num(jefe["n"], "jefe.n", "int"))
        if mine.get("rank_prev_week"):
            s += _t(" (semana anterior %s)", " (previous week %s)") % L.num(mine["rank_prev_week"], "jefe.ranking.%s.rank_prev_week" % me, "int")
    else:
        s += _t(". %s no entra en el ranking de hoy (sin dato de reservas en la rejilla)", ". %s is not in today's ranking (no reserves datum in the grid)") % me
        L.degraded.append("F7: own currency missing")
    pm = jefe.get("pair_max_z_gap")
    if pm:
        s += _t("; par con mayor brecha Z por la pata BC (mapa, no convicción): %s (más reservas) frente a %s (más drenaje), brecha Z %s", "; pair with the widest Z gap on the CB leg (a map, not a conviction): %s (more reserves) versus %s (more drain), Z gap %s") % (pm["reserves_growth"], pm["reserves_drain"], L.num(pm["z_gap"], "jefe.pair_max_z_gap.z_gap", "pct", "Z", 2))
    if jefe.get("low_dispersion"):
        s += _t("; dispersión transversal baja (σ semanal %s < p20 de la era %s)", "; low cross-sectional dispersion (weekly σ %s < era p20 %s)") % (L.num(jefe["sigma_week"], "jefe.sigma_week", "pct", "σ", 3), L.num(jefe["sigma_week_p20_era"], "jefe.sigma_week_p20_era", "pct", "σ", 3))
    if jefe.get("missing"):
        s += _t("; fuera del ranking: %s", "; outside the ranking: %s") % ", ".join(jefe["missing"])
    s += ". " + f7_treasury(me, jefe.get("treasury") or {}, L)
    lab = (jefe.get("labels") or {}).get(me)
    if lab and jefe.get("low_dispersion"):
        s += _t(". Lectura de fontanería: %s (etiqueta retenida por compresión transversal; lectura por terciles %s)", ". Plumbing reading: %s (label withheld due to cross-sectional compression; tercile reading %s)") % (_jefe_txt(lab), _jefe_txt((jefe.get("labels_tercile") or {}).get(me, "—")))
    elif lab:
        s += _t(". Lectura de fontanería: %s, por terciles de BC y Tesoro y puerta de precio", ". Plumbing reading: %s, by CB and Treasury terciles and price gate") % _jefe_txt(lab)
    # single truth (adjudication 2026-09-11, idea A): this is the ranking at the close of this daily_log; the stamp travels in
    # agent.jefe.stamp and ESTADO compares it with the published data/mesa/jefe.json
    return s + _t("; ranking al cierre de este daily_log (sello en jefe.stamp; el vigente, en ESTADO); sin par neto (BC y Tesoro se leen en paralelo).", "; ranking at the close of this daily_log (stamp in jefe.stamp; the current one, in STATUS); no net pair (CB and Treasury are read in parallel).")


def f7_treasury(me: str, T: dict, L: Ledger) -> str:
    """Treasury column of jefe de mesa v2 (T1/T2): ranking of the eight by the Treasury Z, own position, «(proxy)» for GBP/NZD/CHF."""
    if T.get("status") != "ok":
        L.degraded.append("F7: treasury unavailable")
        return _t("Tesoro (%s): ranking no calculable hoy (%s)", "Treasury (%s): ranking not computable today (%s)") % (_jefe_txt(T.get("label", "impulso fiscal")), _jefe_txt(T.get("reason", "sin panel")))
    items = []
    for r in T["ranking"]:
        items.append("%s %s%s Z %s" % (L.num(r["rank"], "jefe.treasury.ranking.%s.rank" % r["ccy"], "int"), r["ccy"], ((_t(" (aproximación)", " (approximation)") if me == "CAD" else " (proxy)") if r.get("proxy") else ""),  # t514u: CAD no muestra «proxy»
                                        L.num(r["z"], "jefe.treasury.ranking.%s.z" % r["ccy"], "pct", "Z", 2)))
    s = _t("Tesoro (viernes %s; %s; media 13 s del score de flujos v0.3 —el objeto validado—, percentil de era → Φ⁻¹, Z transversal; reloj a un trimestre, distinto del régimen fiscal vivo): %s", "Treasury (Friday %s; %s; 13 w mean of the v0.3 flow score —the validated object—, era percentile → Φ⁻¹, cross-sectional Z; quarterly clock, distinct from the live fiscal regime): %s") % (T["as_of_friday"], _jefe_txt(T["label"]), "; ".join(items))
    mine = next((r for r in T["ranking"] if r["ccy"] == me), None)
    if mine:
        s += _t(". %s ocupa la posición %s de %s por el Tesoro", ". %s ranks %s of %s by the Treasury") % (me, L.num(mine["rank"], "jefe.treasury.ranking.%s.rank" % me, "int"), L.num(T["n"], "jefe.treasury.n", "int"))
        if mine.get("rank_prev_week"):
            s += _t(" (semana anterior %s)", " (previous week %s)") % L.num(mine["rank_prev_week"], "jefe.treasury.ranking.%s.rank_prev_week" % me, "int")
        if mine.get("zero_cross"):
            s += _t("; el flujo fiscal medio cruzó cero frente a hace 13 s (descriptivo, T4 no pasa)", "; the mean fiscal flow crossed zero versus 13 w ago (descriptive, T4 does not pass)")
    else:
        s += _t(". %s no entra en el ranking del Tesoro de hoy", ". %s is not in today's Treasury ranking") % me
        L.degraded.append("F7: own currency missing (treasury)")
    if T.get("missing"):
        s += _t("; fuera del ranking del Tesoro: %s", "; outside the Treasury ranking: %s") % ", ".join(T["missing"])
    return s


# ───────────────────────────── glossary expansion (first use per text) ─────────────────────────────
UNIT_GLOSSARY = {"mm": "mil millones", "bn": "mil millones", "tn": "billones, millones de millones"}  # adjudication 2026-09-11 (idea E): «mm» is ambiguous between ES and EN
UNIT_GLOSSARY_EN = {"bn": "billion", "tn": "trillion"}  # t547u: la narrativa inglesa escribe «bn» (no «mm»), expandido en su primer uso igual que en español

def expand_acronyms(text: str, glossary: Dict[str, str], L: Ledger) -> str:
    seen = set()
    for ac in sorted(glossary, key=len, reverse=True):
        pat = re.compile(r"(?<![\w€])" + re.escape(ac) + r"(?![\w])")
        m = pat.search(text)
        if m and ac not in seen:
            # skip if already followed by a parenthesis (the spec's own expansions, e.g. "Fed (Reserva Federal)")
            after = text[m.end(): m.end() + 2]
            if after.startswith(" ("):
                seen.add(ac)
                L.glossary.append(ac)
                continue
            text = text[: m.end()] + " (%s)" % glossary[ac] + text[m.end():]
            seen.add(ac)
            L.glossary.append(ac)
    return text


# ───────────────────────────── streak ledger ─────────────────────────────
def update_ledger(prev: Optional[dict], regime: dict, blocks: dict) -> Tuple[dict, Dict[str, int]]:
    led = dict((prev or {}).get("ledger") or {})
    R = regime.get("regimes", {})
    entries = {"central_bank": ((R.get("central_bank") or {}).get("as_of") or blocks.get("central_bank", {}).get("as_of"), (R.get("central_bank") or {}).get("regime")),
               "fiscal": ((R.get("fiscal") or {}).get("as_of") or blocks.get("fiscal", {}).get("as_of"), (R.get("fiscal") or {}).get("regime")),
               "general": (regime.get("as_of"), (R.get("general") or {}).get("regime") or regime.get("regime"))}
    streaks = {}
    for k, (d, reg) in entries.items():
        seq = [tuple(x) for x in led.get(k, [])]
        if d and reg:
            # as-of regression (engine switch v0.3 → v0.4, source revision): the ledger cannot hold a date the block no longer
            # asserts — JPY 2026-09-11 kept (09-11, DRAIN) from the v0.3 run while v0.4 printed NEUTRAL as-of 09-10 → gate A3 1 vs 2
            while seq and seq[-1][0] > d:
                seq.pop()
            if seq and seq[-1][0] == d:
                seq[-1] = (d, reg)
            elif not seq or seq[-1][0] < d:
                seq.append((d, reg))
        seq = seq[-260:]
        led[k] = [list(x) for x in seq]
        # a block without a print this run (NO SIGNAL / no as-of) freezes: the ledger is not appended and the streak stays the
        # run-length of the last recorded regime, which is exactly what the gate recomputes from the ledger (v0.3.1 hotfix)
        ref = seq[-1][1] if (reg in (None, "NO SIGNAL") or not d) and seq else reg
        n = 0
        for x in reversed(seq):
            if x[1] == ref:
                n += 1
            else:
                break
        streaks[k] = max(n, 1)
    return led, streaks


# ───────────────────────────── build ─────────────────────────────
def build(ccy: str, blocks: dict, regime: dict, prev_agent: Optional[dict], jefe: Optional[dict], calendar: Optional[dict] = None, alerts: Optional[dict] = None, lang: str = "es") -> dict:
    """lang="es" (por defecto): la narrativa de siempre. t547u: lang="en" (solo CAD y AUD) construye la gemela inglesa con las mismas plantillas."""
    spec = CHF_T569U_SPEC if ccy == "chf" and blocks.get("central_bank", {}).get("methodology") == "t569u" else SPEC[ccy]
    live_jpy = ccy == "jpy" and blocks.get("fiscal", {}).get("signals", {}).get("method_tag")
    if live_jpy:
        spec = {**spec, "govt_control": True, "issuance": {**spec["issuance"], "reserve_signed": True}}
    if lang == "en":
        if ccy == "gbp":
            spec = {**spec, "fiscal": {**spec["fiscal"], "week": ("fiscal", "derived", "exchequer_residual_weekly",
                                                                  "weekly Exchequer flow estimate")}}
        else:
            spec = {**spec, **SPEC_EN[ccy]}
    if live_jpy:
        windows = ("completed week", "4 complete weeks", "13 complete weeks") if lang == "en" else (
            "semana completa", "4 semanas completas", "13 semanas completas")
        label = "Net issuance to the private sector" if lang == "en" else "Emisión neta al sector privado"
        spec = {**spec, "jpy_settlement": True, "fiscal": {
            window: ("fiscal", "derived", f"net_issuance_private_{key}", title)
            for window, key, title in zip(("week", "month", "q13"), ("weekly", "4w", "13w"), windows)
        } | {"label": label}}
    if lang == "en":
        prev_lang = _LANG[0]
        _LANG[0] = "en"
        try:
            return _build(ccy, blocks, regime, prev_agent, jefe, calendar, alerts, spec, UNIT_GLOSSARY_EN)
        finally:
            _LANG[0] = prev_lang
    return _build(ccy, blocks, regime, prev_agent, jefe, calendar, alerts, spec, UNIT_GLOSSARY)


def _build(ccy: str, blocks: dict, regime: dict, prev_agent: Optional[dict], jefe: Optional[dict], calendar: Optional[dict], alerts: Optional[dict], spec: dict, unit_glossary: dict) -> dict:
    L = Ledger()
    led, streaks = update_ledger(prev_agent, regime, blocks)
    head, meta = header(blocks)
    F = [f1_reserves(ccy, blocks, regime, streaks["central_bank"], L, spec),
         f2_portfolio(ccy, blocks, L, spec),
         f3_treasury(ccy, blocks, regime, streaks["fiscal"], L, spec),
         f4_issuance(ccy, blocks, L, spec)]
    f5, glabel = f5_regime(ccy, regime, streaks["general"], L, spec, blocks)
    F += [f5, f6_price(ccy, blocks, L, spec), f7_jefe(ccy, jefe, L, spec)]
    if ccy == "gbp" and blocks.get("rates", {}).get("method_tag") == "gbp_t597u_funding":
        from .blocks_gbp_t597u import narrative_slots
        L = Ledger()
        f5, glabel = f5_regime(ccy, regime, streaks["general"], L, spec, blocks)
        head, F = narrative_slots(blocks, regime, streaks, L, f5, head)
    gl = {**spec["glossary"], **unit_glossary}  # units are expanded at first use like any sigla («mm» = mil millones, never millones)
    text = expand_acronyms("\n".join([head] + F), gl, L)
    lines = text.split("\n")
    upcoming = [{"date": x.get("date"), "type": x.get("type"), "title": x.get("title")} for x in (calendar or {}).get("upcoming", [])[:5]]
    for item, event in zip(upcoming, (calendar or {}).get("upcoming", [])):
        if event.get("title_en"):
            item["title_en"] = event["title_en"]
    active = [{"rule_id": a.get("rule_id"), "severity": a.get("severity"), "metric": a.get("metric")} for a in (alerts or {}).get("alerts", []) if a.get("status") == "active"][:10]
    out = {"currency": ccy.upper(), "template": "1.0 (ronda 3, 2026-09-09)", "generated_at": regime.get("generated_at"), "as_of": regime.get("as_of"),
           "regime": glabel, "regime_enum": sorted(GEN_ENUM), "block_regime_enum": sorted(BLOCK_ENUM),
           "header": lines[0], "daily_log": {"F%d" % (i + 1): lines[i + 1] for i in range(7)}, "narrative": "\n".join(lines),
           "streaks": streaks, "ledger": led, "numbers": L.numbers, "verbs": L.verbs, "glossary_used": L.glossary, "glossary": gl,
           "degraded": L.degraded, "blocks_meta": meta, "calendar_next": upcoming, "alerts_active": active,
           "jefe": {k: v for k, v in (jefe or {}).items() if k not in ("ranking", "evidence", "completeness")} | {"ranking": (jefe or {}).get("ranking")} if jefe else None,  # evidence/completeness live in data/mesa/jefe.json only
           "structural": sorted(({p[3] for p in [spec["fiscal"].get(k) for k in ("week", "month", "q13")] if p} | {spec["issuance"].get("gross_label", "")} | set(L.structural)) - {""}),
           "prohibitions": PROHIBITIONS, "closing_rules": CLOSING_RULES}
    out["hash"] = hashlib.sha256(out["narrative"].encode("utf-8")).hexdigest()[:16]
    vc = ((blocks.get("banking") or {}).get("derived") or {}).get("volume_confirmation")
    if ccy == "cad" and vc:  # t510u: block B confirmation of the price transmission (not part of the narrative hash)
        bs = (blocks.get("banking") or {}).get("signals") or {}
        out["banking_volume_confirmation"] = {"state": vc.get("state"), "text": vc.get("text"), "flag": vc.get("flag"), "ref_month": vc.get("ref_month"),
                                              "price_direction": vc.get("price_direction"), "volume_direction": vc.get("volume_direction"),
                                              "banking_confidence": bs.get("confidence"), "states": ["CONFIRMA", "SIN CONTRADICCIÓN", "CONTRADICE", "SIN DATO NUEVO"],
                                              "layer_mix": bs.get("mix")}
        rc = ((blocks.get("fiscal") or {}).get("derived") or {}).get("rg_monthly_confirmation")
        if rc:
            out["fiscal_rg_confirmation"] = {"state": rc.get("state"), "text": rc.get("text"), "weekly_direction": rc.get("weekly_direction"),
                                             "monthly_direction": rc.get("monthly_direction"), "layer_mix": ((blocks.get("fiscal") or {}).get("signals") or {}).get("mix")}
    if ccy == "cad":  # t514u: FRESCA / REFERENCIA only; series without a new print are named, never shown with their old value
        out["sin_dato_nuevo"] = sorted({x for b in blocks.values() if isinstance(b, dict) for x in (b.get("sin_dato_nuevo") or [])})
        out["publish_rule"] = "solo FRESCA o REFERENCIA; lo que no está al día figura en sin_dato_nuevo (detalle y causa en quality.json)"
        out["closing_rules"] = "Cierre del modelo, 2–3 líneas, sin cifras salvo fechas del calendario: qué cambió respecto a ayer (ledger/streaks), qué vigilar mañana (calendar_next), series SIN DATO NUEVO (sin_dato_nuevo)."
    out["operator_takeaway"] = None  # the model's 2–3 closing lines go here (no digits except the calendar); the engine never writes them
    return out


PROHIBITIONS = ["compra/venta o posición", "objetivo de precio", "probabilidad o confianza numérica", "número, fecha, entidad o nombre propio fuera del JSON del día",
                "mecanismo que contradiga el signo del dato", "causalidad de eventos que no estén en el JSON", "predicción de decisiones de política", "proyección de valores futuros",
                "intencionalidad del banco central (busca, pretende)", "adjetivos de magnitud sin percentil o Z (masivo, fuerte)", "vínculos con inflación, empleo o PIB",
                "comparaciones entre divisas fuera de F7", "redondeo que cruce cero o un ancla", "las palabras «señal» y «recomendación» en el cierre"]
# t548u: gemelo inglés de PROHIBITIONS para el panel (mismo orden, misma lista)
PROHIBITIONS_EN = ["buy/sell or position", "price target", "probability or numerical confidence", "number, date, entity or proper name outside the day's JSON",
                   "mechanism contradicting the sign of the datum", "causality of events not in the JSON", "prediction of policy decisions",
                   "projection of future values", "central-bank intent (seeks, aims)", "magnitude adjectives without percentile or Z (massive, strong)",
                   "links to inflation, employment or GDP", "cross-currency comparisons outside F7", "rounding that crosses zero or an anchor",
                   "the words «signal» and «recommendation» in the close"]
CLOSING_RULES = "Cierre del modelo, 2–3 líneas, sin cifras salvo fechas del calendario: qué cambió respecto a ayer (ledger/streaks), qué vigilar mañana (calendar_next), aviso stale/proxy/degradado (blocks_meta, degraded)."


def english_twin(ccy: str, blocks: dict, regime: dict, prev_agent: Optional[dict], jefe: Optional[dict], calendar: Optional[dict] = None, alerts: Optional[dict] = None) -> dict:
    """t547u · orden expresa de Sander 6-dic-2026: narrativa inglesa del panel (F1–F7 y log) con las mismas plantillas, las mismas entradas y el
    mismo ledger que la española. La puerta anti-invención (ingest.gate) se aplica también al inglés: cada cifra es un número del ledger.
    Devuelve solo campos *_en nuevos (header_en, daily_log_en, narrative_en, numbers_en, verbs_en, glossary_en, hash_en, gate_en, published_en)."""
    from .gate import check
    en = build(ccy, blocks, regime, prev_agent, jefe, calendar, alerts, lang="en")
    g = check(en, blocks, regime, lang="en")
    tw = {"header_en": en["header"], "daily_log_en": en["daily_log"], "narrative_en": en["narrative"], "numbers_en": en["numbers"], "verbs_en": en["verbs"],
          "glossary_en": en["glossary"], "glossary_used_en": en["glossary_used"], "structural_en": en["structural"], "hash_en": en["hash"], "gate_en": g, "published_en": bool(g["pass"]),
          "prohibitions_en": list(PROHIBITIONS_EN), "degraded_en": list(en.get("degraded") or [])}
    if not g["pass"]:
        tw["narrative_withheld_en"] = en["narrative"]
        tw["narrative_en"] = "daily_log withheld by the anti-invention gate: " + "; ".join(g["failures"])
    return tw


def load(ccy: str, root: str = ROOT) -> Tuple[dict, dict, Optional[dict], Optional[dict], Optional[dict]]:
    d = os.path.join(root, "data", ccy)

    def rj(name):
        p = os.path.join(d, name + ".json")
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None

    blocks = {b: rj(b) for b in BLOCKS if rj(b)}
    if ccy == "jpy":
        portfolio = rj("portfolio_flows")
        if portfolio:
            blocks["portfolio_flows"] = portfolio
    return blocks, rj("regime") or {}, rj("agent"), rj("calendar"), rj("alerts")


def run(ccy: str, root: str = ROOT, jefe: Optional[dict] = None, write: bool = True, as_of: Optional[str] = None) -> dict:
    blocks, regime, prev, cal, al = load(ccy, root)
    if jefe is None:
        try:
            jefe = J.compute(as_of, root)
        except Exception as e:  # never break ingestion because of the ranking
            jefe = {"status": "unavailable", "reason": "jefe error: %s" % e}
    out = build(ccy, blocks, regime, prev, jefe, cal, al)
    live_gbp = ccy == "gbp" and blocks.get("rates", {}).get("method_tag") == "gbp_t597u_funding"
    try:
        from . import liquidity_reporter as LR
        if ccy != "chf":
            out["liquidity_bulletin"] = LR.build_for_ccy(ccy, root=root, write_agent=False)
    except Exception:
        pass
    if ccy in SPEC_EN and ccy not in ("chf", "jpy"):  # t547u: boletín en inglés para el panel (el español no cambia)
        try:
            from . import liquidity_reporter as LR
            out["liquidity_bulletin_en"] = LR.build_en_for_ccy(ccy, root=root)
        except Exception:
            pass
    from .gate import check
    out["gate"] = check(out, blocks, regime)
    out["published"] = bool(out["gate"]["pass"])
    if not out["published"]:  # deployment condition: a failed gate withholds the text, the failures stay visible
        out["narrative_withheld"] = out["narrative"]
        out["narrative"] = "daily_log retenido por la puerta anti-invención: " + "; ".join(out["gate"]["failures"])
    if ccy in SPEC_EN or live_gbp:  # t547u: gemela inglesa para el panel (campos *_en aparte); la española no cambia
        out.update(english_twin(ccy, blocks, regime, prev, jefe, cal, al))
    if ccy == "chf":
        from .blocks_chf_t569u import annotate_agent
        annotate_agent(out, blocks, regime, cal)
    if ccy == "jpy":
        from .blocks_jpy_t581u import annotate_agent
        annotate_agent(out, blocks, regime)
    if live_gbp:
        from . import liquidity_reporter as LR
        out["liquidity_bulletin_en"] = LR.build_en_for_ccy(ccy, root=root)
        out["reference_confirmation"] = {name: {key: block["signals"].get(key) for key in
                                          ("b_confirmation", "b_confirmation_en", "mix", "confidence", "flags")}
                                         for name, block in blocks.items()}
        out["repo_led"] = blocks.get("central_bank", {}).get("signals", {}).get("repo_led")
    if write:
        p = os.path.join(root, "data", ccy, "agent.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
        if ccy == "jpy" or live_gbp or (ccy == "chf" and os.environ.get("GITHUB_ACTIONS") != "true"):
            return out
        try:
            from . import liquidity_reporter as LR
            LR.generate_report(root=root, write=True)
        except Exception:
            pass
        if jefe and jefe.get("status") == "ok":
            mp = os.path.join(root, "data", "mesa", "jefe.json")
            os.makedirs(os.path.dirname(mp), exist_ok=True)
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(jefe, f, indent=1, ensure_ascii=False)
            try:  # frozen weekly track record (round 2, idea E); never blocks the daily_log
                J.archive_weekly(jefe, root)
            except Exception:
                pass
    return out


def add_en(ccy: str, root: str = ROOT) -> List[str]:
    """t547u: añade a los JSON ya publicados del CAD o del AUD solo los campos *_en (narrativa inglesa con el mismo ledger, boletín inglés,
    gemelos de los *_es y textos libres). No recalcula nada ni toca códigos, *_es ni la narrativa española. Devuelve lo que falta en inglés."""
    blocks, regime, prev, cal, al = load(ccy, root)
    ap = os.path.join(root, "data", ccy, "agent.json")
    agent = json.load(open(ap, encoding="utf-8"))
    agent.update(english_twin(ccy, blocks, regime, prev, (prev or {}).get("jefe"), cal, al))
    try:
        from . import liquidity_reporter as LR
        agent["liquidity_bulletin_en"] = LR.build_en_for_ccy(ccy, root=root)
    except Exception:
        pass
    with open(ap, "w", encoding="utf-8") as f:
        json.dump(agent, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return annotate_en_data_dir(os.path.join(root, "data", ccy), ccy, root=root)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", default="usd")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--en-only", action="store_true", help="t547u: solo añade los campos *_en a los JSON publicados del CAD o del AUD")
    a = ap.parse_args(argv)
    if a.en_only:
        miss = add_en(a.ccy.lower())
        print("%s *_en añadidos · sin inglés: %d" % (a.ccy.upper(), len(miss)))
        for m in miss:
            print("  MISSING", m)
        return 1 if miss else 0
    ccys = list(SPEC) if a.all else [a.ccy.lower()]
    jefe = J.compute(a.as_of)
    rc = 0
    for c in ccys:
        out = run(c, jefe=jefe, write=not a.no_write, as_of=a.as_of)
        g = out["gate"]
        print("== %s  gate=%s  degraded=%s  hash=%s" % (c.upper(), "PASS" if g["pass"] else "FAIL", len(out["degraded"]), out["hash"]))
        print(out["narrative"])
        if not g["pass"]:
            rc = 1
            print("GATE FAILURES:", json.dumps(g["failures"], ensure_ascii=False))
        print()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
