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
_PRICE_EN = {"RELAJA": "EASES", "ENDURECE": "TIGHTENS", "ESTABLE": "STABLE", "NO SIGNAL": "NO SIGNAL", "SIN DATO": "NO DATA"}
_CONF_EN = {"alta": "high", "media": "medium", "baja": "low"}
_DIR_EN = {"INYECTA": "INJECTS", "DRENA": "DRAINS", "NEUTRO": "NEUTRAL", "NEUTRAL": "NEUTRAL",
           "ESTABLE": "STABLE"}  # t590u: dirección ESTABLE de blocks.fiscal (|z| < FISCAL_DIR_Z)
_ST = "|".join(map(re.escape, sorted(_STATE_EN, key=len, reverse=True)))
_TG = "|".join(map(re.escape, _TARGET_EN))
_STATE_RX = r"(?:(?P<st>%s) (?P<tg>%s)(?P<nc> \(no es confirmación\))?|(?P<nodata>SIN DATO NUEVO))" % (_ST, _TG)


def _state(m) -> str:
    if m.groupdict().get("nodata"):
        return "NO NEW DATA"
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
    "Flujo fiscal sin financiación, suma 4 semanas": "Fiscal flow ex financing, 4-week sum",
    "Flujo fiscal sin financiación, suma 13 semanas": "Fiscal flow ex financing, 13-week sum",
    "FISCAL_DIVERGENTE": "FISCAL_DIVERGENT",
    "TRANSMISION_DIVERGENTE": "TRANSMISSION_DIVERGENT",
    "media": "medium", "alta": "high", "baja": "low",
    # t589u: notes of the CAD preliminary→final revision log (ops_cad.py); untranslated they fail the t563u gate and revert the refresh
    "confirmado sin cambio": "confirmed unchanged", "revisado": "revised",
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
    # t590u: nota de la cosecha preliminar del total de saldos de liquidación (blocks_cad_v04, t510u)
    "PRELIMINAR (se sustituye por el definitivo la mañana hábil siguiente)": "PRELIMINARY (replaced by the final figure the next business morning)",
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
    "−ΔARBALDOGIAGW − emisión neta AOFM v2 por fecha de liquidación de la semana (TB, TN, indexados; cupones y amortizaciones netos de la cartera del RBA) · contexto, sin voto (votes: false); el voto fiscal (fiscal_flow_z) sigue con −ΔARBALDOGIAGW (decisión de Sander, t592u). Es el saldo fiscal puro: −Δcaja = saldo fiscal puro + gestión de deuda (emisión neta), y cada pieza cuenta una sola vez. Antes de t592u esta serie sumaba la emisión neta y la contaba dos veces. Conciliación de la semana al 2-dic-2026 en el acta t592u.": "−ΔARBALDOGIAGW − AOFM v2 net issuance by settlement date in the week (TB, TN, indexed; coupons and redemptions net of RBA holdings) · context, no vote (votes: false); the fiscal vote (fiscal_flow_z) stays with −ΔARBALDOGIAGW (Sander's decision, t592u). This is the pure fiscal balance: −Δcash = pure fiscal balance + debt management (net issuance), and each piece counts once. Before t592u this series added net issuance and counted it twice. Reconciliation of the week to 2-Dec-2026 in the t592u record.",
    "contexto (no vota: anti doble conteo)": "context (does not vote: no double counting)",
    "contexto (no vota)": "context (does not vote)",
    "Desglose semanal: −Δcaja = saldo fiscal puro + gestión de deuda": "Weekly breakdown: −Δcash = pure fiscal balance + debt management",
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
    # t694u: gemela en inglés de la etiqueta ecb_step (#76, t689u)
    "BCE tipos oficiales (DFR, MRO, MLF) · cambian solo en fechas de decisión del Consejo de Gobierno; vigentes hasta el próximo cambio": "ECB key rates (DFR, MRO, MLF) · change only on Governing Council decision dates; in force until the next change",
    "contexto (t520u: el nivel de funding es rates.funding_stress_5d)": "context (t520u: the funding level is rates.funding_stress_5d)",
    "CORRA − objetivo, media 5 d: > p80 fricción · > p97 + intervención = estrés": "CORRA − target, 5-d mean: > p80 friction · > p97 + intervention = stress",
}

# ───────────── plantillas con cifras: (regex sobre el texto español, plantilla inglesa con los mismos grupos) ─────────────
PATTERNS_EN: List[Tuple[re.Pattern, Callable[[re.Match], str]]] = [
    (re.compile(r"sin evidencia B significativa en ninguna variante → manda la verdad contable: v0\.4 base por liquidación \(cobertura (?P<c>[\d.]+), corte estable\)"),
     lambda m: "no significant B evidence in any variant → the accounting truth rules: v0.4 settlement base (coverage %s, stable cut)" % m["c"]),
    (re.compile(_MONTH_REF_RX), _month_ref),
    (re.compile(r"precio (?P<p>RELAJA|ENDURECE|ESTABLE|NO SIGNAL|SIN DATO) \((?P<n>\d+/\d+) (?P<t>tipos )?válidos\) · (?P<rest>.+) · confianza (?P<c>alta|media|baja)"), _price_detail),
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
    (re.compile(r"V36628 semanal z (?P<z>\S+) \((?P<a>INYECTA|DRENA|NEUTRO|NEUTRAL|ESTABLE), dato (?P<d>\S+)\) · RG mensual (?P<b>INYECTA|DRENA|NEUTRO|NEUTRAL|ESTABLE) · (?P<s>CONFIRMA|CONTRADICE|SIN CONTRADICCIÓN|SIN DATO NUEVO)"),
     lambda m: "V36628 weekly z %s (%s, datum %s) · RG monthly %s · %s" % (m["z"], _DIR_EN[m["a"]], m["d"], _DIR_EN[m["b"]], {"CONFIRMA": "CONFIRMS", "CONTRADICE": "CONTRADICTS", "SIN CONTRADICCIÓN": "NO CONTRADICTION", "SIN DATO NUEVO": "NO NEW DATA"}[m["s"]])),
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


# ───────────── t557u (orden de Sander, 6-dic-2026): textos del NZD (proxies diarios/semanales y referencias B) ─────────────
_SUBJ_EN["crédito, dinero y depósitos"] = "credit, money and deposits"
_MONTH_REF_RX_NZD = r"(?P<subj>%s) \(referencia mensual de (?P<mo>[a-z]+) de (?P<y>\d{4})\): %s" % ("|".join(map(re.escape, _SUBJ_EN)), _STATE_RX)
_VOL_EN = {"CONFIRMA": "CONFIRMS", "CONTRADICE": "CONTRADICTS", "SIN CONTRADICCIÓN": "NO CONTRADICTION", "SIN DATO NUEVO": "NO NEW DATA"}
TEXT_EN.update({
    "Actividad de swaps de divisas del RBNZ (bruto, D12 «Total FX Swaps»)": "RBNZ FX swap activity (gross, D12 «Total FX Swaps»)",
    "Base monetaria diaria · aproximación": "Daily monetary base · approximation",
    "Contribución neta de las letras a las reservas (vencimientos − emisión), diaria": "Net T-bill contribution to reserves (maturities − issuance), daily",
    "Contribución neta de las letras a las reservas, semanal": "Net T-bill contribution to reserves, weekly",
    "Crédito al sector privado (C50 «D. Private sector credit», MCA.MDC.PSC)": "Private sector credit (C50 «D. Private sector credit», MCA.MDC.PSC)",
    "Efecto neto de los repos de OMO, suma 5 sesiones": "Net effect of OMO repos, 5-session sum",
    "Efecto neto diario de los repos de OMO (Δ libro; + inyecta)": "Daily net effect of OMO repos (Δ book; + injects)",
    "Emisión de bonos semanal (subastas + sindicaciones, por liquidación) · aproximación": "Weekly bond issuance (tenders + syndications, by settlement) · approximation",
    "Emisión de letras semanal (efectivo de liquidación, T+1) · aproximación": "Weekly T-bill issuance (settlement cash, T+1) · approximation",
    "FRICCIÓN: m5 > p80 y > 0 (salida ≤ p70) · ESTRÉS: m5 > p97 + persistencia (intervención en la ventana y dato > 0) + m5 ≥ +10 pb + dato > p80, nunca con era_thin (salida si m5 ≤ p90 o dato ≤ p80)":
        "FRICTION: m5 > p80 and > 0 (exit ≤ p70) · STRESS: m5 > p97 + persistence (intervention in the window and datum > 0) + m5 ≥ +10 bp + datum > p80, never with era_thin (exit if m5 ≤ p90 or datum ≤ p80)",
    "Fase del balance del RBNZ (por el activo que crece)": "RBNZ balance-sheet phase (by the growing asset)",
    "Flujo fiscal implícito semanal (+ inyecta / − drena) · aproximación": "Implied weekly fiscal flow (+ injects / − drains) · approximation",
    "Flujo fiscal implícito, suma 13 semanas · aproximación": "Implied fiscal flow, 13-week sum · approximation",
    "Flujo fiscal implícito, suma 4 semanas · aproximación": "Implied fiscal flow, 4-week sum · approximation",
    "Hipoteca especial 2 años diaria (swap 2A + margen B21) · aproximación": "Daily 2-year special mortgage rate (2Y swap + B21 margin) · approximation",
    "LSAP: anuncio del MPC del 23-mar-2020; compras detenidas el 23-jul-2021 (https://www.rbnz.govt.nz/news-and-events/news/2021/07/monetary-stimulus-reduced)":
        "LSAP: MPC announcement of 23-Mar-2020; purchases halted on 23-Jul-2021 (https://www.rbnz.govt.nz/news-and-events/news/2021/07/monetary-stimulus-reduced)",
    "Libro de repos inversos de OMO (adjudicado vivo, D3 por operación)": "OMO reverse repo book (allotted and outstanding, D3 by operation)",
    "NZDM · eventos (subastas, sindicaciones, vencimientos, recompras): el último evento vale con su fecha real; no caduca por antigüedad":
        "NZDM · events (tenders, syndications, maturities, repurchases): the latest event stands with its real date; it does not expire with age",
    "NZGB nominales en circulación, semanal · aproximación": "Nominal NZGBs outstanding, weekly · approximation",
    "Nominal LSAP reconstruido (no valor razonable) · aproximación": "Reconstructed LSAP nominal (not fair value) · approximation",
    "OMO semanal de adjudicación plena para inyectar liquidez desde el 2-abr-2026 (https://www.rbnz.govt.nz/financial-markets/domestic-markets/domestic-markets-media-releases-listing-page/2026/04/changes-to-rbnz-open-market-operations-to-come-into-effect-from-today). Activa si el libro OMO crece en 4 semanas":
        "Weekly full-allotment OMO to inject liquidity since 2-Apr-2026 (https://www.rbnz.govt.nz/financial-markets/domestic-markets/domestic-markets-media-releases-listing-page/2026/04/changes-to-rbnz-open-market-operations-to-come-into-effect-from-today). Active if the OMO book grows over 4 weeks",
    "RBNZ / NZDM mensual (R1 y R3 hacia el día 13–14; D10, C5, C50 el último día hábil; D30 hacia el 18; L1, L2, S40, B21, D35) · el mes M se publica dentro del mes M+1":
        "RBNZ / NZDM monthly (R1 and R3 around day 13–14; D10, C5, C50 on the last business day; D30 around the 18th; L1, L2, S40, B21, D35) · month M is published within month M+1",
    "RBNZ B2 overnight interbancario · serie dispersa (no se publica todos los días): vale dentro de la ventana de 10 días hábiles (t559u)":
        "RBNZ B2 overnight interbank · sparse series (not published every day): valid within the 10-business-day window (t559u)",
    "RBNZ D9 semanal (semana a viernes) · publicado el lunes": "RBNZ D9 weekly (week to Friday) · published on Monday",
    "RBNZ OMO semanal (jueves 11:30–11:45 NZ) · resultado en D3 el mismo día": "RBNZ weekly OMO (Thursday 11:30–11:45 NZ) · result in D3 the same day",
    "RBNZ diario (D12, D3, B2) · dato T publicado el día hábil T+1 desde las 15:00 de NZ (≈03:00 WAT en verano de NZ)":
        "RBNZ daily (D12, D3, B2) · datum T published on business day T+1 from 15:00 NZ (≈03:00 WAT in the NZ summer)",
    "REPOSICIÓN": "REPLENISHMENT",
    "BANCO_CENTRAL_DIVERGENTE": "CENTRAL_BANK_DIVERGENT",
    "BANCA_DIVERGENTE": "BANKING_DIVERGENT",
    "Residual cash del núcleo de la Corona (mes; Treasury, estados financieros mensuales)": "Core Crown residual cash (month; Treasury, monthly financial statements)",
    "Settlement cash level (ESAS balances) — daily (pata diaria)": "Settlement cash level (ESAS balances) — daily (daily leg)",
    "Subastas anunciadas (oferta prevista, no adjudicación)": "Announced tenders (planned offer, not allotment)",
    "The Treasury · estados financieros mensuales de la Corona (interim) · el mes M se publica unas 5–6 semanas después (dentro de M+2)":
        "The Treasury · monthly Crown financial statements (interim) · month M is published about 5–6 weeks later (within M+2)",
    "Vencimientos de bonos de mercado (sin la parte del RBNZ)": "Market bond maturities (excluding the RBNZ share)",
    "Vencimientos de letras (calendario exacto, todas las reaperturas)": "T-bill maturities (exact calendar, all reopenings)",
    "Ventas LSAP del RBNZ a la NZDM (por liquidación) · QT a NZDM: no drena reservas ESAS": "RBNZ LSAP sales to NZDM (by settlement) · QT to NZDM: does not drain ESAS reserves",
    "Ventas de bonos LGFA del RBNZ (por liquidación) · drenan ESAS": "RBNZ LGFA bond sales (by settlement) · drain ESAS",
    "actividad bruta: no es el libro de swaps de D10 ni su efecto neto (orden t557u 2.7); no sustituye a d10_net_fx_swaps":
        "gross activity: not the D10 swap book nor its net effect (order t557u 2.7); does not replace d10_net_fx_swaps",
    "banda_por_diseño": "band by design",
    "bloque A por precio: hipoteca especial 2 años aproximada y BKBM 90 d − OCR, cambio a 28 días, mayoría (blocks.price_direction, mínimo 2 válidas)":
        "price-based A block: approximate 2-year special mortgage and BKBM 90d − OCR, 28-day change, majority (blocks.price_direction, minimum 2 valid)",
    "bonos: 11:30 NZ del primer día hábil de la semana; letras: 11:30 NZ del día hábil anterior a la subasta": "bonds: 11:30 NZ on the first business day of the week; bills: 11:30 NZ on the business day before the tender",
    "cambio a 28 días, mayoría de 2": "28-day change, majority of 2",
    "flujo fiscal implícito (aproximación), suma 4 semanas": "implied fiscal flow (approximation), 4-week sum",
    "flujo fiscal implícito · aproximación": "implied fiscal flow · approximation",
    "la venta va del RBNZ a la oficina de deuda: no se suma como drenaje en ninguna capa (línea LSAP de D10 ≈ 0)": "the sale goes from the RBNZ to the debt office: it is not added as a drain in any layer (D10 LSAP line ≈ 0)",
    "ninguna de las anteriores": "none of the above",
    "no es el «reverse repo» de R1 (perímetro mayor: en oct-2026 15.409 frente a 11.134)": "not the R1 «reverse repo» (wider perimeter: in Oct-2026 15,409 versus 11,134)",
    "overnight − OCR, media de 5 observaciones en ≤ 10 días hábiles: > p80 y > 0 fricción · ESTRÉS con p97 + persistencia + ≥ +10 pb (nunca con era_thin)":
        "overnight − OCR, mean of 5 observations within ≤ 10 business days: > p80 and > 0 friction · STRESS with p97 + persistence + ≥ +10 bp (never with era_thin)",
    "por el activo que crece, con fechas de anuncio del RBNZ: QE en su ventana; REPOSICIÓN si desde el 2-abr-2026 el libro OMO (2.2) sube en 4 semanas; si no, QT si desde jul-2022 la cartera LSAP baja (ventas a la NZDM o vencimientos en las 4 semanas); si no, ESTABLE. Los vencimientos pagados por el Gobierno al RBNZ no drenan ESAS":
        "by the growing asset, with RBNZ announcement dates: QE in its window; REPLENISHMENT if since 2-Apr-2026 the OMO book (2.2) rises over 4 weeks; otherwise QT if since Jul-2022 the LSAP portfolio falls (sales to NZDM or maturities in the 4 weeks); otherwise STABLE. Maturities paid by the Government to the RBNZ do not drain ESAS",
    "por línea no vencida: compras liquidadas − ventas liquidadas (nominal, no valor razonable)": "per unmatured line: settled purchases − settled sales (nominal, not fair value)",
    "ESTRÉS (> p97 + persistencia)": "STRESS (> p97 + persistence)",
    "ESTRÉS además exige m5 ≥ +10 pb y dato del día > p80, y nunca con era_thin": "STRESS also requires m5 ≥ +10 bp and the day's datum > p80, and never with era_thin",
    "referencia B: TRANSMISION_DIVERGENTE si CONTRADICE": "B reference: TRANSMISSION_DIVERGENT if it CONTRADICTS",
    "replay v0.3 (calibration/nzd_v03/v03_regimes.csv): rejilla semanal dentro de la era, cortes e histéresis vivos, regla de acuerdo para el general":
        "v0.3 replay (calibration/nzd_v03/v03_regimes.csv): weekly grid within the era, live cuts and hysteresis, agreement rule for the general regime",
    "se queda v0.3: ONE_SIDED por economía (sin pata del gasto; el Tesoro NZ no publica cuenta diaria/semanal)": "stays v0.3: ONE_SIDED by economics (no spending leg; the NZ Treasury publishes no daily/weekly account)",
    "settlement cash de D12 del día + efectivo en circulación del último R3 publicado (2.3)": "D12 settlement cash of the day + currency in circulation from the latest published R3 (2.3)",
    "subastas aceptadas (nominales + indexados, T+3) + sindicaciones, por fecha de liquidación; sin emisión fuera de mercado (t559u 5)":
        "accepted tenders (nominal + inflation-indexed, T+3) + syndications, by settlement date; no non-market issuance (t559u 5)",
    "suma de 13 semanas de la serie semanal 3.1": "13-week sum of the weekly 3.1 series",
    "suma de 4 semanas de la serie semanal 3.1": "4-week sum of the weekly 3.1 series",
    "swap 2A del día (B2 INM.DS02.NZZC) + media de (B21 2A − media mensual del swap 2A) de los 12 meses anteriores; margen recalculado con cada B21":
        "the day's 2Y swap (B2 INM.DS02.NZZC) + mean of (B21 2Y − monthly mean of the 2Y swap) over the previous 12 months; margin recomputed with each B21",
    "sólo una variante evaluable": "only one variant can be evaluated",
    "t559u punto 1 (Sander, 6-dic-2026): se restan las tenencias LSAP del RBNZ; la parte del RBNZ no inyecta (el pago va de la cuenta del Gobierno al RBNZ, no toca las ESAS). Misma regla que el AUD (solo lo que está en manos privadas). Alimenta 3.1 y 3.6":
        "t559u point 1 (Sander, 6-Dec-2026): RBNZ LSAP holdings are subtracted; the RBNZ share does not inject (the payment goes from the Government account to the RBNZ, it does not touch ESAS). Same rule as AUD (only privately held). Feeds 3.1 and 3.6",
    "t559u punto 2: no se activa; sobre 70 meses es peor que la referencia porque R1 va a valor de mercado. Queda como referencia B (0,15), solo para confirmar o contradecir":
        "t559u point 2: not activated; over 70 months it is worse than the reference because R1 is at market value. It stays as B reference (0.15), only to confirm or contradict",
    "t559u punto 3: las ventas de bonos LGFA del RBNZ (D3 «LSAP bond sales - LGFAs») SÍ drenan ESAS: quien compra paga desde un banco comercial (mismo caso que los semis en Australia). Serie separada de las ventas a la NZDM; la etiqueta «QT a la NZDM: no drena reservas ESAS» solo vale para las ventas a la NZDM":
        "t559u point 3: RBNZ LGFA bond sales (D3 «LSAP bond sales - LGFAs») DO drain ESAS: the buyer pays from a commercial bank (same case as semis in Australia). Separate series from the sales to NZDM; the label «QT to NZDM: does not drain ESAS reserves» applies only to the sales to NZDM",
    "transmisión por precio (hipoteca 2A aprox + BKBM90 − OCR)": "price transmission (approx 2Y mortgage + BKBM90 − OCR)",
    "último fin de mes del fichero on-issue (nominales) + emisión 3.2 − vencimientos − recompras": "latest month-end of the on-issue file (nominal) + 3.2 issuance − maturities − repurchases",
    "ΔESAS − Δlibro OMO − (− emisión de bonos + vencimientos de bonos de mercado − emisión de letras + vencimientos de letras) − ventas LGFA del RBNZ, por fecha de liquidación; las ventas LSAP a la NZDM no entran":
        "ΔESAS − ΔOMO book − (− bond issuance + market bond maturities − bill issuance + bill maturities) − RBNZ LGFA sales, by settlement date; LSAP sales to NZDM are excluded",
    "Σ nominal adjudicado ÷ (1 + rendimiento medio/100 × días/365), días = vencimiento − liquidación": "Σ allotted nominal ÷ (1 + average yield/100 × days/365), days = maturity − settlement",
})
PATTERNS_EN.insert(0, (re.compile(_MONTH_REF_RX_NZD), _month_ref))
# t613u: «confirm_text» deja el estado como «SIN DATO NUEVO» a secas cuando no hay lectura de precio o la referencia B pasó su calendario;
# la plantilla de arriba solo conocía «SIN DATO NUEVO para …», así que ese texto salía sin gemelo inglés y la barrera de publicación lo retenía.
_MONTH_REF_NODATA_RX = r"(?P<subj>%s) \(referencia mensual de (?P<mo>[a-z]+) de (?P<y>\d{4})\): SIN DATO NUEVO" % "|".join(map(re.escape, _SUBJ_EN))
PATTERNS_EN.insert(1, (re.compile(_MONTH_REF_NODATA_RX),
                       lambda m: "%s (monthly reference for %s): NO NEW DATA" % (_SUBJ_EN[m["subj"]], _my(m))))
PATTERNS_EN += [
    (re.compile(r"balance y flujos mensuales del RBNZ \(R1/R3/D10, (?P<mo>[a-z]+) de (?P<y>\d{4})\): " + _STATE_RX),
     lambda m: "RBNZ monthly balance sheet and flows (R1/R3/D10, %s): %s" % (_my(m), _state(m))),
    (re.compile(r"referencias fiscales mensuales \(D10, R3, D30, Treasury, (?P<mo>[a-z]+) de (?P<y>\d{4})\): " + _STATE_RX),
     lambda m: "monthly fiscal references (D10, R3, D30, Treasury, %s): %s" % (_my(m), _state(m))),
    (re.compile(r"flujo fiscal implícito 4 semanas (?P<a>\S+) m \(umbral ±(?P<t>\S+)\) · semana (?P<w>\S+) m"),
     lambda m: "implied fiscal flow 4 weeks %s m (threshold ±%s) · week %s m" % (m["a"], m["t"], m["w"])),
    (re.compile(r"hipoteca 2A aprox (?P<h>\S+) % · BKBM90 − OCR (?P<b>\S+) pb · (?P<p>RELAJA|ENDURECE|ESTABLE|SIN DATO) · volumen (?P<v>CONFIRMA|CONTRADICE|SIN CONTRADICCIÓN|SIN DATO NUEVO)"),
     lambda m: "approx 2Y mortgage %s %% · BKBM90 − OCR %s bp · %s · volume %s" % (m["h"], m["b"], _PRICE_EN.get(m["p"], "NO DATA"), _VOL_EN[m["v"]])),
]

# t561u (orden de Sander, 6-dic-2026)
TEXT_EN.update({
    "t561u punto 2 (Sander, 6-dic-2026): 3.6 NZGB en circulación (semanal) se queda ACTIVO. Es peor que la referencia (corr de cambios 0,9533 frente a 0,988) solo porque ahora se restan las tenencias LSAP del RBNZ en los vencimientos (corrección conceptual aprobada en t559u punto 1); la dirección se mantiene en 69/69 y el MAE es del 0,28 %":
        "t561u point 2 (Sander, 6-Dec-2026): 3.6 NZGBs outstanding (weekly) stays ACTIVE. It is worse than the reference (change correlation 0.9533 versus 0.988) only because RBNZ LSAP holdings are now subtracted from maturities (conceptual correction approved in t559u point 1); direction stays at 69/69 and MAE is 0.28 %",
    "Exportaciones de bienes a China, suma de 3 meses: variación interanual (Stats NZ, provisional) · mensual · contexto":
        "Goods exports to China, 3-month sum: year-on-year change (Stats NZ, provisional) · monthly · context",
    "Stats NZ «Overseas merchandise trade», Table 3 (Exports by destination), fila CN; suma de los 3 meses terminados en el mes frente a los mismos 3 meses del año anterior":
        "Stats NZ «Overseas merchandise trade», Table 3 (Exports by destination), row CN; sum of the 3 months ended in the month versus the same 3 months a year earlier",
    "Stats NZ mensual «Overseas merchandise trade» · el mes M se publica en el mes M+1 a las 10:45 de NZ; la fecha de la PRÓXIMA publicación es la del calendario oficial de Stats NZ (bloque «Next release» de la publicación, https://www.stats.govt.nz/release-calendar/), no una regla de fin de mes (t562u)":
        "Stats NZ monthly «Overseas merchandise trade» · month M is published in month M+1 at 10:45 NZ; the date of the NEXT release is the one in the official Stats NZ release calendar (the «Next release» block of the publication, https://www.stats.govt.nz/release-calendar/), not an end-of-month rule (t562u)",
    "contexto: no vota (hueco 2, demanda china; t561u)": "context: does not vote (gap 2, China demand; t561u)",
})
PATTERNS_EN += [
    (re.compile(r"t561u: umbral ±(?P<t>\S+) m = 0,5 σ expansiva de la suma 4 semanas \(n = (?P<n>\d+)\)"),
     lambda m: "t561u: threshold ±%s m = 0.5 σ expanding of the 4-week sum (n = %s)" % (m["t"], m["n"])),
]

TEXT_EN.update({
    "Cambio del peso de la OMO": "Change in OMO reliance share",
    "NZD · flujo fiscal semanal completo (D12, D3, NZDM)": "NZD · completed weekly fiscal flow (D12, D3, NZDM)",
})

# t563u (orden de Sander, 6-dic-2026): etiquetas de series que el código puede emitir y que no tenían inglés (prueba estática
# ingest/tests_t563u_labels_en_static.py). Las que ya están en inglés se registran tal cual para que el panel no pinte «label_en missing».
TEXT_EN.update({
    "M3 y/y % (D3)": "M3 y/y % (D3)",
    "Domestic loans — y/y %": "Domestic loans — y/y %",
    "Domestic mortgages — y/y %": "Domestic mortgages — y/y %",
    "Customer deposits — y/y %": "Customer deposits — y/y %",
    "Credit impulse (z of 3m change in loans y/y) — housing/collateral signal, not in the score":
        "Credit impulse (z of 3m change in loans y/y) — housing/collateral signal, not in the score",
    "M3 — y/y %": "M3 — y/y %",
    "M4Lex growth y/y %": "M4Lex growth y/y %",
    "Loans y/y % (calculated, all surveyed banks)": "Loans y/y % (calculated, all surveyed banks)",
    "Deposits + CDs y/y %": "Deposits + CDs y/y %",
    "M2 y/y %": "M2 y/y %",
    "M1 y/y %": "M1 y/y %",
    "Credit impulse = Z of Δ(loans y/y)": "Credit impulse = Z of Δ(loans y/y)",
    "Housing lending y/y %": "Housing lending y/y %",
    "Business + agriculture lending y/y % (productive credit)": "Business + agriculture lending y/y % (productive credit)",
    "Broad money y/y %": "Broad money y/y %",
    "Private sector credit y/y %": "Private sector credit y/y %",
    "Credit impulse (Δ3m of housing y/y, pp) — display": "Credit impulse (Δ3m of housing y/y, pp) — display",
    "Nominal LSAP reconstruido (D3 compras − ventas por línea)": "Reconstructed LSAP nominal (D3 purchases − sales by line)",
    "Net Liquidity Δ% w/w (≥ +2% NL UP · ≤ −2% NL DOWN; heurística heredada, sin dirección)":
        "Net Liquidity Δ% w/w (≥ +2% NL UP · ≤ −2% NL DOWN; inherited heuristic, no direction)",
    "Ratio de desajuste a 1 semana (%) · L1": "1-week mismatch ratio (%) · L1",
    "Depósitos bancarios totales (bruto) · S40": "Total bank deposits (gross) · S40",
    "Hipoteca especial nueva a 2 años (media fin de mes) · B21": "New 2-year special mortgage rate (month-end average) · B21",
})

# t566u: reasons emitted by publish_clean and the source-specific withholding checks.
TEXT_EN.update({
    "sin dato de la fuente en esta ejecución": "no data from the source in this run",
    "fallo en la fuente (serie degradada)": "source failure (degraded series)",
    "la fuente publica un valor incoherente con el objetivo": "the source publishes a value inconsistent with the target",
    "aproximación no aprobada / no vota: no se publica": "unapproved proxy, excluded from voting and publication",
    "DMO D1A · cupones de gilts en las fechas de pago de cada línea (dividend dates); el último pago vale con su fecha real hasta el siguiente; no caduca por antigüedad (t705u)":
        "DMO D1A · gilt coupons on each line's payment dates (dividend dates); the latest payment stands with its real date until the next one; it does not expire by age (t705u)",
})
PATTERNS_EN += [
    (re.compile(r"la fuente no ha publicado según su calendario real \(último dato (?P<last>[^,)]+)(?:, próxima publicación esperada (?P<next>[^)]+))?\)"),
     lambda m: "the source has not published according to its schedule (latest observation %s%s)" %
               (m["last"], ", next release expected " + m["next"] if m["next"] else "")),
    (re.compile(r"estado (?P<status>.+)"),
     lambda m: "status " + m["status"]),
    (re.compile(r"t541u: la columna (?P<col>\w+) no llegó en (?P<file>\S+) en esta ejecución \(columna renombrada, movida o eliminada, o la tabla falló\) → sin dato, nunca 0"),
     lambda m: "t541u: column %s was missing from %s in this run (renamed, moved, or removed column, or table failure) → no data, never zero" % (m["col"], m["file"])),
    (re.compile(r"t541u: (?P<file>\S+) publica la columna (?P<col>\w+) vacía en toda la ventana y el RBA no publica 0 → sin dato, no 0"),
     lambda m: "t541u: column %s in %s is blank throughout the window and the RBA does not report zero → no data" % (m["col"], m["file"])),
    (re.compile(r"menos de (?P<count>\d+) observaciones del overnight en los últimos (?P<days>\d+) días hábiles: sin dato hoy \(no vota\)"),
     lambda m: "fewer than %s overnight observations in the last %s business days: no data today (excluded from voting)" % (m["count"], m["days"])),
    (re.compile(r"vote gate t514u: (?P<keys>.+) sin dato nuevo"),
     lambda m: "vote gate t514u: %s no new data" % m["keys"]),
]



# t781u (31-dic-2026): textos de festivos que bloqueaban la barrera t563u en AUD y NZD
TEXT_EN.update({
    "Flujo fiscal implícito, suma de 4 semanas completas · aproximación": "Implied fiscal flow, 4 complete weeks · approximation",
    "Flujo fiscal implícito, suma de 13 semanas completas · aproximación": "Implied fiscal flow, 13 complete weeks · approximation",
})
# t781u / t785u: una sola lista para los ocho avisos de nzd_b2_pipeline.py, con prefijo opcional.
_NZD_PFX = r"(?:nzd_b2_pipeline: )?"
_NZD_EIGHT = [
    (re.compile(_NZD_PFX + r"(?P<file>\S+): último dato (?P<last>\S+) anterior al mínimo por calendario (?P<floor>\S+) \(hoy en Auckland (?P<today>\S+)\)"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: latest observation %s is earlier than calendar minimum %s (today in Auckland %s)" %
                (m["file"], m["last"], m["floor"], m["today"]))),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): no está en g8-macro-pipeline"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: missing from g8-macro-pipeline" % m["file"])),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): sin filas"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: no rows" % m["file"])),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): HTTP (?P<code>\d+) en GitHub raw"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: HTTP %s on GitHub raw" % (m["file"], m["code"]))),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): columnas (?P<got>.+?), se esperaban (?P<exp>.+)"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: columns %s, expected %s" % (m["file"], m["got"], m["exp"]))),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): fecha no ISO «(?P<val>[^»]+)»"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: non-ISO date «%s»" % (m["file"], m["val"]))),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): fecha no válida «(?P<val>[^»]+)»"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: invalid date «%s»" % (m["file"], m["val"]))),
    (re.compile(_NZD_PFX + r"(?P<file>\S+): valor no numérico «(?P<val>[^»]+)» \((?P<d>[^)]+)\)"),
     lambda m: (("nzd_b2_pipeline: " if m.group(0).startswith("nzd_b2_pipeline: ") else "") +
                "%s: non-numeric value «%s» (%s)" % (m["file"], m["val"], m["d"]))),
]
_NZD_BACKUP = (
    re.compile(r"nzd_b2_backup_diff: (?P<n>\d+) diferencias VPS vs RBNZ directa \(manda el VPS\): (?P<rest>.*)"),
    lambda m: "nzd_b2_backup_diff: %s differences VPS vs direct RBNZ (VPS prevails): %s" %
              (m["n"], m["rest"].replace("RBNZ directa", "direct RBNZ")),
)
PATTERNS_EN += _NZD_EIGHT + [
    _NZD_BACKUP,
    (re.compile(r"nzd_ocr_corridor: (?P<rest>.*)"),
     lambda m: "nzd_ocr_corridor: %s" % translate_nzd_notice(m["rest"])[0]),
]

# CHF reference states use the same codes across layer and agent output.
CHF_REFERENCE_EN = {
    "CONFIRMA": "CONFIRMS",
    "SIN CONTRADICCIÓN": "NO CONTRADICTION",
    "CONTRADICE": "CONTRADICTS",
    "SIN DATO NUEVO": "NO NEW DATA",
}


# t785u / CORRECCION_10: los ocho avisos B2, el diff de respaldo y los errores de corredor, con prefijo opcional.
_NZD_MARKERS = (
    "último dato",
    "no está en g8-macro-pipeline",
    ": sin filas",
    "en GitHub raw",
    "se esperaban",
    "fecha no ISO",
    "fecha no válida",
    "valor no numérico",
    "diferencias VPS",
    "manda el VPS",
)
def translate_nzd_notice(text):
    """Sustituye los avisos B2 en español por su inglés. Si falta una traducción, deja el original."""
    if not isinstance(text, str):
        return text, True
    out = text
    for rx, fn in list(_NZD_EIGHT) + [_NZD_BACKUP]:
        out = rx.sub(fn, out)
    if out.startswith("nzd_ocr_corridor: "):
        rest, ok = translate_nzd_notice(out[len("nzd_ocr_corridor: "):])
        out = "nzd_ocr_corridor: " + rest
        if not ok:
            return text, False
    if out != text:
        if any(m in out for m in _NZD_MARKERS):
            return text, False
        return out, True
    if any(m in text for m in _NZD_MARKERS):
        return text, False
    return text, True


def translate_nzd_notice_obj(obj):
    """Recorre listas y diccionarios y traduce el aviso B2 en cada texto. Devuelve el mismo objeto."""
    if isinstance(obj, str):
        return translate_nzd_notice(obj)[0]
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            obj[i] = translate_nzd_notice_obj(x)
        return obj
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            obj[k] = translate_nzd_notice_obj(v)
        return obj
    return obj
