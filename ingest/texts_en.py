"""t547u / t548u · orden expresa de Sander 6-dic-2026: textos libres del panel en inglés (CAD y AUD).

Los textos que nacen en la configuración llevan su inglés fijo al lado, en config/aud.json y config/cad.json (label_en, note_en, origin_en,
rule_en, calendar_label_en…). Los que escriben los generadores del motor (badges, estados, causas, detalles con cifras) tienen aquí su gemelo
inglés fijo: TEXT_EN (frase fija → inglés) y PATTERNS_EN (plantilla con cifras → la misma plantilla en inglés, con las mismas cifras).
Las citas literales de una fuente se quedan en su idioma original. Un texto español sin inglés no se inventa: queda en la lista de
faltantes, el panel muestra el código y el test falla."""
from __future__ import annotations

import re
from typing import Callable, List, Optional, Tuple

# palabras que delatan un texto en español (minúsculas, palabra completa) y letras propias del español
_ES_WORDS = r"suma|flujo|neto|aproximado|aproximada|media|alta|baja|semanas|banco|tesoro|banca|divergente|capa|saldos?|caja|objetivo|vencimientos|liquidez|dato|datos|de|del|la|las|los|el|en|sin|con|por|para|según|desde|hasta|una|y|que|se|al|semana|semanal|mensual|diario|diaria|saldo|saldos|caja|vota|fresca|referencia|dato|datos|contexto|banda|tipo|tipos|cartera|vencimientos|vencimiento|toma|objetivo|fuente|cuenta|también|más|menos|sobre|entre|cuando|sube|baja|bancos|banca|crédito|dinero|emisión|subasta|subastas|nivel|régimen|plazo|operaciones|activo|pasivo|ninguna|ninguno|solo|sólo|no vota|retenida|retenido|publicado|publica|próxima|lectura"
_ES_RX = re.compile(r"[áéíóúñÁÉÍÓÚÑ¿¡]|(?<![\w])(%s)(?![\w])" % _ES_WORDS)


def looks_spanish(s: str) -> bool:
    return isinstance(s, str) and bool(_ES_RX.search(s))


_MONTH_EN = {"enero": "January", "febrero": "February", "marzo": "March", "abril": "April", "mayo": "May", "junio": "June", "julio": "July",
             "agosto": "August", "septiembre": "September", "octubre": "October", "noviembre": "November", "diciembre": "December"}
_LEVEL_EN = {"NORMAL": "NORMAL", "VIGILANCIA": "WATCH", "FRICCIÓN": "FRICTION", "ESTRÉS": "STRESS", "CRISIS": "CRISIS", "SAFE": "NORMAL",
             "WATCH": "WATCH", "STRESS": "STRESS", "FRICTION": "FRICTION"}
_BAND_EN = {"banda baja": "low band", "banda alta": "high band", "neutral": "neutral"}
_RANGE_EN = {"por encima del": "above the", "dentro del": "inside the", "por debajo del": "below the"}
_STATE_EN = {"CONFIRMA": "CONFIRMS", "CONFIRMAN": "CONFIRM", "CONTRADICE": "CONTRADICTS", "CONTRADICEN": "CONTRADICT",
             "SIN CONTRADICCIÓN con": "NO CONTRADICTION with", "SIN DATO NUEVO para": "NO NEW DATA for"}
_TARGET_EN = {"la transmisión por precio": "the price transmission", "la lectura A": "reading A",
              "la lectura semanal de V36628": "the weekly V36628 reading"}
_SUBJ_EN = {"crédito y dinero": "credit and money", "volumen de crédito": "credit volume", "saldos del Receiver General": "Receiver General balances"}
_PRICE_EN = {"RELAJA": "EASES", "ENDURECE": "TIGHTENS", "ESTABLE": "STABLE"}
_CONF_EN = {"alta": "high", "media": "medium", "baja": "low"}
_DIR_EN = {"INYECTA": "INJECTS", "DRENA": "DRAINS", "NEUTRO": "NEUTRAL", "NEUTRAL": "NEUTRAL"}
_ST = "|".join(map(re.escape, sorted(_STATE_EN, key=len, reverse=True)))
_TG = "|".join(map(re.escape, _TARGET_EN))
_STATE_RX = r"(?P<st>%s) (?P<tg>%s)(?P<nc> \(no es confirmación\))?" % (_ST, _TG)


def _state(m) -> str:
    return "%s %s%s" % (_STATE_EN[m["st"]], _TARGET_EN[m["tg"]], " (not a confirmation)" if m["nc"] else "")


def _my(m) -> str:
    return "%s %s" % (_MONTH_EN[m["mo"]], m["y"])


def _dec(x: str) -> str:
    """mismas cifras: solo cambia la coma decimal española por el punto."""
    return x.replace(",", ".")


def _month_ref(m) -> str:
    return "%s (monthly reference for %s): %s" % (_SUBJ_EN[m["subj"]], _my(m), _state(m))


_MONTH_REF_RX = r"(?P<subj>%s) \(referencia mensual de (?P<mo>[a-z]+) de (?P<y>\d{4})\): %s" % ("|".join(map(re.escape, _SUBJ_EN)), _STATE_RX)


def _price_detail(m) -> str:
    rest, ok = to_en(m["rest"])
    if not ok:
        raise KeyError(m["rest"])
    return "price %s (%s valid%s) · %s · confidence %s" % (_PRICE_EN[m["p"]], m["n"], " rates" if m["t"] else "", rest, _CONF_EN[m["c"]])


# ───────────── frases fijas de los generadores (español → inglés) ─────────────
TEXT_EN = {
    "Flujo fiscal neto aproximado, suma 4 semanas": "Approximate net fiscal flow, 4-week sum",
    "Flujo fiscal neto aproximado, suma 13 semanas": "Approximate net fiscal flow, 13-week sum",
    "FISCAL_DIVERGENTE": "FISCAL_DIVERGENT",
    "TRANSMISION_DIVERGENTE": "TRANSMISSION_DIVERGENT",
    "media": "medium", "alta": "high", "baja": "low",
    "1 · Banco central": "1 · Central bank",
    "2 · Tesoro / fiscal": "2 · Treasury / fiscal",
    "3 · Banca": "3 · Banking",
    "4 · Tipos": "4 · Rates",
    "ESTRÉS (> p97 + persistencia)": "STRESS (> p97 + persistence)",
    "FRICCIÓN (> p80 y > 0 pb)": "FRICTION (> p80 and > 0 bp)",
    "FRICCIÓN (> p80)": "FRICTION (> p80)",
    "reserves within/above boc_target_range AND rates.funding_stress_5d >= WATCH (FRICCIÓN: CORRA − objetivo media 5 d > p80 de la era; t520u)":
        "reserves within/above boc_target_range AND rates.funding_stress_5d >= FRICTION (FRICTION: CORRA − target 5-d mean > era p80; t520u)",
    "mensual · referencia": "monthly · reference",
    "terciles (techo de n/3) de las Z de BC y Tesoro + puerta de precio (regimes.general.price_gate); vulnerable sólo con puerta activa": "terciles (ceiling of n/3) of the CB and Treasury Z + price gate (regimes.general.price_gate); vulnerable only with the gate active",
    "RBA mensual (A3.1, A4, D1, D3) · el mes M se publica dentro del mes M+1 (A3.1 el 1.er día hábil, A4 hacia el 19, D1/D3 el último día hábil)": "RBA monthly (A3.1, A4, D1, D3) · month M is published within month M+1 (A3.1 on the 1st business day, A4 around the 19th, D1/D3 on the last business day)",
    "Transmisión por precio (bloque A)": "Price transmission (block A)",
    "Confirmación de volumen (bloque B, mensual · referencia)": "Volume confirmation (block B, monthly · reference)",
    "RBA diario (A3 saldos ES, F1) · dato T publicado el día hábil T+1 (visto en el repo cada día hábil hacia las 02:30 UTC)": "RBA daily (A3 ES balances, F1) · datum T published on business day T+1 (seen in the repo every business day around 02:30 UTC)",
    "RBA semanal (A1 balance; fichero F2) · miércoles W publicado dos días hábiles después (viernes) a las 16:30 de Sídney": "RBA weekly (A1 balance sheet; F2 file) · Wednesday W published two business days later (Friday) at 16:30 Sydney time",
    "RBA OMO semanal · operación del miércoles W publicada el mismo día": "RBA OMO weekly · Wednesday W operation published the same day",
    "Fase del balance del RBA (por el activo que crece)": "RBA balance-sheet phase (by the growing asset)",
    "Base monetaria aproximada (billetes ARBALNOIW + saldos ES ARBALESBW, semanal)": "Approximate monetary base (banknotes ARBALNOIW + ES balances ARBALESBW, weekly)",
    "Base monetaria aproximada Δ% semanal": "Approximate monetary base weekly Δ%",
    "Calendario de vencimientos de la cartera del RBA (A3.1 por bono)": "RBA holdings maturity calendar (A3.1 by bond)",
    "Compras en firme del RBA después del fin del programa (alarma)": "RBA outright purchases after the end of the programme (alarm)",
    "RBA A2 · tipos administrados: cambian solo en fechas de decisión; vigentes hasta el próximo cambio": "RBA A2 · administered rates: change only on decision dates; in force until the next change",
    "Contexto estructural: vencimientos del QE sin reinversión": "Structural context: QE maturities without reinvestment",
    "contexto": "context",
    "Confirmación B (mensual · referencia)": "B confirmation (monthly · reference)",
    "SIN CONTRADICCIÓN": "NO CONTRADICTION",
    "CONFIRMA": "CONFIRMS",
    "CONTRADICE": "CONTRADICTS",
    "SIN DATO NUEVO": "NO NEW DATA",
    "CONFIRMAN": "CONFIRM",
    "CONTRADICEN": "CONTRADICT",
    "INYECTA": "INJECTS",
    "DRENA": "DRAINS",
    "RELAJA": "EASES",
    "ENDURECE": "TIGHTENS",
    "VOTA": "VOTES",
    "AOFM · eventos (licitaciones, vencimientos, recompras): el último evento vale con su fecha real; no caduca por antigüedad": "AOFM · events (tenders, maturities, buybacks): the last event stands with its real date; it does not expire with age",
    "Department of Finance, Monthly Financial Statements · el mes M se publica dentro del mes M+1": "Department of Finance, Monthly Financial Statements · month M is published within month M+1",
    "Caja del Commonwealth en el RBA: −Δ semanal (flujo fiscal)": "Commonwealth cash at the RBA: weekly −Δ (fiscal flow)",
    "Caja del Commonwealth en el RBA: −Δ acumulado 13 semanas": "Commonwealth cash at the RBA: 13-week cumulative −Δ",
    "−ΔARBALDOGIAGW + emisión neta AOFM por fecha de liquidación de la semana (TB, TN, indexados; cupones y amortizaciones netos de tb_coupons_net_daily / tb_redemptions_net_daily) · contexto, no vota: la caja del Commonwealth ya incluye el efectivo de la emisión; en el régimen cada movimiento de caja cuenta una sola vez (vía −ΔARBALDOGIAGW)": "−ΔARBALDOGIAGW + AOFM net issuance by settlement date in the week (TB, TN, indexed; coupons and redemptions net of tb_coupons_net_daily / tb_redemptions_net_daily) · context, does not vote: the Commonwealth cash already includes the issuance proceeds; in the regime each cash movement counts only once (via −ΔARBALDOGIAGW)",
    "contexto (no vota: anti doble conteo)": "context (does not vote: no double counting)",
    "AONIA − objetivo (pb, diario; contexto)": "AONIA − target (bp, daily; context)",
    "contexto (t526u: el nivel de financiación es rates.funding_stress_5d)": "context (t526u: the funding level is rates.funding_stress_5d)",
    "percentiles de la era sobre la media de 5 días, sin mirar adelante (t519u/t520u)": "era percentiles on the 5-day mean, no look-ahead (t519u/t520u)",
    "inactivo (sin dato diario verificable)": "inactive (no verifiable daily datum)",
    "AONIA − objetivo, media 5 d: > p80 fricción · > p97 + suelo + dato del día + intervención = estrés": "AONIA − target, 5-d mean: > p80 friction · > p97 + floor + day's datum + intervention = stress",
    "percentile primary; > 45 bp absolute = ESTRÉS": "percentile primary; > 45 bp absolute = STRESS",
    "replay v0.3 (calibration/aud_v03/v03_regimes.csv): rejilla semanal dentro de la era, cortes e histéresis vivos, regla de acuerdo para el general": "replay v0.3 (calibration/aud_v03/v03_regimes.csv): weekly grid within the era, live cuts and hysteresis, agreement rule for the general regime",
    "replay v0.3 (calibration/cad_v03/v03_regimes.csv): rejilla semanal dentro de la era, cortes e histéresis vivos, regla de acuerdo para el general": "replay v0.3 (calibration/cad_v03/v03_regimes.csv): weekly grid within the era, live cuts and hysteresis, agreement rule for the general regime",
    "el motor vivo lee la media de 7 días con reloj diario: el día exacto de un cambio puede diferir del viernes del replay; los bloques en v0.4 se reconstruyen con su sombra v0.3 (el replay v0.4 no guarda estados semanales)": "the live engine reads the 7-day mean on a daily clock: the exact day of a change may differ from the replay's Friday; v0.4 blocks are rebuilt from their v0.3 shadow (the v0.4 replay does not store weekly states)",
    "solo FRESCA o REFERENCIA; lo que no está al día figura en sin_dato_nuevo (detalle y causa en quality.json)": "FRESH or REFERENCE only; whatever is not current is listed in sin_dato_nuevo (detail and cause in quality.json)",
    "sólo una variante evaluable · saldos de liquidación diarios sin histórico en fixtures (tabla HTML de 6 días) → fuera del replay hasta que el archivo diario madure": "only one variant can be evaluated · daily settlement balances have no history in fixtures (6-day HTML table) → out of the replay until the daily archive matures",
    "BoC tipos publicados por la banca (miércoles W) · publicado el jueves W+1 hacia las 14:30 ET": "BoC rates published by the banks (Wednesday W) · published Thursday W+1 around 14:30 ET",
    "Total deposits held by general public (C2) Δ% m/m (mensual · referencia)": "Total deposits held by general public (C2) Δ% m/m (monthly · reference)",
    "Personal loans, total (C1, chartered banks) Δ% m/m (mensual · referencia)": "Personal loans, total (C1, chartered banks) Δ% m/m (monthly · reference)",
    "Total business credit (StatCan) Δ% m/m (mensual · referencia)": "Total business credit (StatCan) Δ% m/m (monthly · reference)",
    "Total household credit (StatCan) Δ% m/m (mensual · referencia)": "Total household credit (StatCan) Δ% m/m (monthly · reference)",
    "aprobada por Sander (t511u, 5-dic-2026)": "approved by Sander (t511u, 5-Dec-2026)",
    "regla de 4 estados (t511u, 5-dic-2026)": "4-state rule (t511u, 5-Dec-2026)",
    "|Z|≥2 extraordinary monthly change (referencia)": "|Z|≥2 extraordinary monthly change (reference)",
    "BoC semanal (miércoles W) · publicado el viernes W+9 hacia las 14:30 ET": "BoC weekly (Wednesday W) · published Friday W+9 around 14:30 ET",
    "t519u/t520u: fase por el activo que crece y las fechas de los anuncios del Banco (config central_bank.derived.balance_sheet_phase)": "t519u/t520u: phase by the growing asset and the dates of the Bank's announcements (config central_bank.derived.balance_sheet_phase)",
    "evento (operación OR/ORR), no por días": "event (OR/ORR operation), not by days",
    "BoC saldos de liquidación · preliminar el mismo día hábil, definitivo la mañana hábil siguiente": "BoC settlement balances · preliminary on the same business day, final the next business morning",
    "Overnight repos (OR) — diario": "Overnight repos (OR) — daily",
    "Overnight reverse repos (ORR) — diario": "Overnight reverse repos (ORR) — daily",
    "BoC GOCCADDEPAP (miércoles W) · publicado el viernes W+2": "BoC GOCCADDEPAP (Wednesday W) · published Friday W+2",
    "Lectura fiscal mes (4 semanas): suma de −Δ caja del Gobierno en el BoC (V36628)": "Monthly fiscal reading (4 weeks): sum of −Δ Government cash at the BoC (V36628)",
    "Lectura fiscal trimestre (13 semanas): suma de −Δ caja del Gobierno en el BoC (V36628)": "Quarterly fiscal reading (13 weeks): sum of −Δ Government cash at the BoC (V36628)",
    "Saldos RG (mensual · referencia) frente a V36628 semanal": "RG balances (monthly · reference) versus weekly V36628",
    "Variación neta diaria = colocado − vencido (subastas RG, diario)": "Daily net change = placed − matured (RG auctions, daily)",
    "Repos RG vivos (stock reconstruido de las subastas RG)": "Outstanding RG repos (stock rebuilt from the RG auctions)",
    "−Δ semanal de la caja del Gobierno en el BoC: z ≥ 0,5 inyecta, ≤ −0,5 drena": "weekly −Δ of the Government cash at the BoC: z ≥ 0.5 injects, ≤ −0.5 drains",
    "BoC Valet diario · dato T publicado el día hábil T+1 (CORRA 09:00 ET; letras y bonos al cierre)": "BoC Valet daily · datum T published on business day T+1 (CORRA 09:00 ET; bills and bonds at the close)",
    "BoC Valet diario · dato T publicado el mismo día hábil T (índice compuesto CORRA, 09:00 ET)": "BoC Valet daily · datum T published on the same business day T (CORRA compounded index, 09:00 ET)",
    "BoC Valet diario · dato T visible en Valet el día hábil T+2 (observado 2026-12-05: el viernes 4-dic el último era el 2-dic)": "BoC Valet daily · datum T visible in Valet on business day T+2 (observed 2026-12-05: on Friday 4-Dec the latest was 2-Dec)",
    "BoC banda operativa · cambia solo en fechas de decisión; vigente hasta el próximo cambio": "BoC operating band · changes only on decision dates; in force until the next change",
    "contexto (t520u: el nivel de funding es rates.funding_stress_5d)": "context (t520u: the funding level is rates.funding_stress_5d)",
    "CORRA − objetivo, media 5 d: > p80 fricción · > p97 + intervención = estrés": "CORRA − target, 5-d mean: > p80 friction · > p97 + intervention = stress",
}

# ───────────── plantillas con cifras: (regex sobre el texto español, plantilla inglesa con los mismos grupos) ─────────────
PATTERNS_EN: List[Tuple[re.Pattern, Callable[[re.Match], str]]] = [
    (re.compile(r"sin evidencia B significativa en ninguna variante → manda la verdad contable: v0\.4 base por liquidación \(cobertura (?P<c>[\d.]+), corte estable\)"),
     lambda m: "no significant B evidence in any variant → the accounting truth rules: v0.4 settlement base (coverage %s, stable cut)" % m["c"]),
    (re.compile(_MONTH_REF_RX), _month_ref),
    (re.compile(r"precio (?P<p>RELAJA|ENDURECE|ESTABLE) \((?P<n>\d+/\d+) (?P<t>tipos )?válidos\) · (?P<rest>.+) · confianza (?P<c>alta|media|baja)"), _price_detail),
    (re.compile(r"aproximada: sustituye a la serie mensual de base monetaria retirada \(CSV en history/aud/_retiradas/\)\. Componentes: billetes (?P<a>\S+) · saldos ES (?P<b>\S+)"),
     lambda m: "approximate: replaces the retired monthly monetary base series (CSV in history/aud/_retiradas/). Components: banknotes %s · ES balances %s" % (m["a"], m["b"])),
    (re.compile(r"transacciones de divisas del RBA \(A4, (?P<mo>[a-z]+) de (?P<y>\d{4})\): " + _STATE_RX),
     lambda m: "RBA foreign-exchange transactions (A4, %s): %s" % (_my(m), _state(m))),
    (re.compile(r"saldo de caja headline del Commonwealth \(Finance MFS, (?P<mo>[a-z]+) de (?P<y>\d{4})\): " + _STATE_RX),
     lambda m: "Commonwealth headline cash balance (Finance MFS, %s): %s" % (_my(m), _state(m))),
    (re.compile(r"flow (?P<f>\S+) \(Z (?P<z>\S+)\) · 4w cum (?P<c>\S+) \((?P<b>banda baja|banda alta|neutral)\) · gov deposits (?P<g>\S+)"),
     lambda m: "flow %s (Z %s) · 4w cum %s (%s) · gov deposits %s" % (m["f"], m["z"], m["c"], _BAND_EN[m["b"]], m["g"])),
    (re.compile(r"t541u: (?P<f>\S+) publica la columna (?P<col>\w+) con su nombre, pero la celda está vacía desde el día siguiente a (?P<d>\S+) \(último dato (?P<d2>\S+) = (?P<v>\S+) \$m\) y el RBA no publica 0 → sin dato, no 0 \(fuera del voto\)"),
     lambda m: "t541u: %s publishes column %s under its name, but the cell has been empty since the day after %s (last datum %s = %s $m) and the RBA does not publish 0 → no datum, not 0 (out of the vote)" % (m["f"], m["col"], m["d"], m["d2"], m["v"])),
    (re.compile(r"AONIA − objetivo media 5 d (?P<a>\S+) pb \((?P<l>[A-ZÁÉÍÓÚ]+)\) · diario (?P<d>\S+) pb · banda (?P<b>\S+) · BBSW − objetivo (?P<s>\S+) pb · 10A − 2A (?P<c>\S+)"),
     lambda m: "AONIA − target 5-d mean %s bp (%s) · daily %s bp · band %s · BBSW − target %s bp · 10Y − 2Y %s" % (m["a"], _LEVEL_EN[m["l"]], m["d"], m["b"], m["s"], m["c"])),
    (re.compile(r"CORRA − objetivo media 5 d (?P<a>\S+) pb \((?P<l>[A-ZÁÉÍÓÚ]+)\) · diario (?P<d>\S+) pb · band (?P<b>\S+) · curve (?P<c>\S+)"),
     lambda m: "CORRA − target 5-d mean %s bp (%s) · daily %s bp · band %s · curve %s" % (m["a"], _LEVEL_EN[m["l"]], m["d"], m["b"], m["c"])),
    (re.compile(r"saldos ES (?P<l>[A-ZÁÉÍÓÚ]+) \((?P<r>por encima del|dentro del|por debajo del) rango de demanda\) · ΔES d/d (?P<d>\S+) · liquidez del balance (?P<b>banda baja|banda alta|neutral) · OMO/ES (?P<o>\S+) · SF\+25 (?P<s>\S+)"),
     lambda m: "ES balances %s (%s demand range) · ΔES d/d %s · balance-sheet liquidity %s · OMO/ES %s · SF+25 %s" % (_LEVEL_EN[m["l"]], _RANGE_EN[m["r"]], m["d"], _BAND_EN[m["b"]], m["o"], m["s"])),
    (re.compile(r"sin operaciones OR/ORR desde (?P<d>\S+): 0 en cada día hábil, comprobado contra la lista OR_RESULTS/ORR y los indicadores SPRA_OUT/SRA_OUT = 0"),
     lambda m: "no OR/ORR operations since %s: 0 on every business day, checked against the OR_RESULTS/ORR list and the SPRA_OUT/SRA_OUT indicators = 0" % m["d"]),
    (re.compile(r"desde (?P<d>\S+) el total incluye RTR; antes = solo Lynx \(no se empalma\)"),
     lambda m: "since %s the total includes RTR; before = Lynx only (not spliced)" % m["d"]),
    (re.compile(r"V36628 semanal z (?P<z>\S+) \((?P<a>INYECTA|DRENA|NEUTRO|NEUTRAL), dato (?P<d>\S+)\) · RG mensual (?P<b>INYECTA|DRENA|NEUTRO|NEUTRAL) · (?P<s>CONFIRMA|CONTRADICE|SIN DATO NUEVO)"),
     lambda m: "V36628 weekly z %s (%s, datum %s) · RG monthly %s · %s" % (m["z"], _DIR_EN[m["a"]], m["d"], _DIR_EN[m["b"]], {"CONFIRMA": "CONFIRMS", "CONTRADICE": "CONTRADICTS", "SIN DATO NUEVO": "NO NEW DATA"}[m["s"]])),
    (re.compile(r"la fuente publica un valor incoherente con el objetivo \((?P<a>[\d,.]+) con objetivo (?P<b>[\d,.]+)\)"),
     lambda m: "the source publishes a value inconsistent with the target (%s with target %s)" % (_dec(m["a"]), _dec(m["b"]))),
    (re.compile(r"LO (?P<a>\S+) vs depósito (?P<b>\S+) · HI (?P<c>\S+) vs Bank Rate (?P<d>\S+)"),
     lambda m: "LO %s vs deposit rate %s · HI %s vs Bank Rate %s" % (m["a"], m["b"], m["c"], m["d"])),
]


def to_en(s: str, extra: Optional[dict] = None) -> Tuple[str, bool]:
    """Inglés de un texto libre: frase fija (configuración o TEXT_EN) → plantilla con cifras → tal cual si no es español. ok=False si falta."""
    if not isinstance(s, str):
        return s, True
    if extra and s in extra:
        return extra[s], True
    if s in TEXT_EN:
        return TEXT_EN[s], True
    for rx, fn in PATTERNS_EN:
        m = rx.fullmatch(s)
        if m:
            try:
                return fn(m), True
            except KeyError:
                return s, False
    if not looks_spanish(s):
        return s, True
    return s, False
