# ACTA t677u · punto 4 · AUD: refresco retenido por la barrera t563u (etiqueta de la señal NEUTRAL)

Fecha: 13-dic-2026 (WAT). Rama `t677u-p4b-aud-signal-label`.

## Diagnóstico
- logs/aud/refresh_gate.json (main): incidentes del 08-dic 00:30Z, 11-dic 08:02Z, 12-dic 00:56Z y 13-dic 11:53Z (run manual 49106040911): published=false, «kept: last good data/aud». Los tres últimos con el mismo fallo: «quality.json labels_en_missing / labels_es_missing: central_bank.json.derived.net_liquidity_wow_pct.signal=NEUTRAL» y tests_t548u_en.
- Causa (nuestra): la señal de banda de net_liquidity_wow_pct pasó a «NEUTRAL» y SIGNAL_ES/SIGNAL_EN (ingest/narrative.py) solo traen BAND_LOW/HIGH/MID + semáforo. El anotador la deja sin traducir y la barrera no publica el AUD. El último dato AUD publicado es el del 11-dic 18:35Z.
- Es una etiqueta, no un cálculo ni un voto: net_liquidity_wow_pct y su umbral no cambian.

## Arreglo
- SIGNAL_ES/SIGNAL_EN: «NEUTRAL» → «NEUTRAL» (igual que REG_ES/REG_EN).
- Test `tests_t677u_signal_neutral_label` con entradas fijas (es y en). tests_t548u_identity y tests_t548u_en siguen en verde sin tocar ningún golden.

## Nota sobre omo_matured_daily (AUD)
Sigue retenida por la regla de calendario t567u (schedule rba_maturity: se esperaba un vencimiento el 10-dic y la serie no tiene ese día). No se pudo contrastar con la fuente: el CSV a3-omo-repo-transaction-details del RBA devuelve «Access Denied» (Akamai) desde la box. No se toca hasta ver el CSV desde el runner.

## Orden (verbatim)

ORDEN PARA ENZO · t677u · huecos MMT de los boletines (7 divisas) · 13-dic-2026

Repo: sanderdayan1982/mesa-macro-fx (main 2497b8a). Principalmente ingest/liquidity_reporter.py, data/<ccy>/*.json y data/mesa/liquidity_report.json.

Rumi hizo un informe de huecos y Claude lo comprobó contra el repo y contra el liquidity_report.json publicado a las 01:11Z del 13-dic. Esta orden recoge solo los huecos confirmados, por prioridad. Lo que no se confirmó está al final, para que no lo toques.

Reglas de siempre:

- Coste cero.
- Ninguna fuente, cifra ni umbral sin comprobarlo en la fuente primaria (URL y fecha).
- Metodología y votos intocables salvo donde esta orden lo dice.
- Rama, PR y CI en verde antes del merge.
- Una PR por punto.
- No te fíes de mi diagnóstico sin comprobarlo: si algo no coincide, para y dímelo.

1 · Error de atribución MMT en las líneas del banco central (USD, EUR, GBP, CAD, AUD, CHF)

Hallazgo. En liquidity_reporter.py (líneas 342, 400, 498, 549, 669 y 716, y en las gemelas inglesas 790 y 846), el verbo del banco central sale del cambio total de reservas o depósitos: «El SNB inyecta liquidez: los depósitos a la vista varían +6,34». Eso es un error de lectura. Las reservas cambian también por el Tesoro y por los factores autónomos, así que su subida no significa que el banco central inyecte. La guía de CHF lo prohíbe de forma expresa.

Prueba de que está mal hoy: el boletín de USD dice «La Fed inyecta liquidez» mientras cb_regime = DRAIN. Las reservas subieron sobre todo por el retiro de la TGA.

Arreglo (presentación, no voto):

- La frase del banco central describe solo sus propias operaciones:
  - Fed: SOMA y ON RRP.
  - BCE: APP/PEPP, MRO y LTRO.
  - BoE: STR, ILTR y APF.
  - BoC: repos y bonos.
  - RBA: OMO y bonos.
  - SNB: SNB Bills y repos.
  - El verbo sale del régimen confirmado de esa capa (regimes.central_bank), como ya hace _bulletin, o de esas operaciones. Nunca del cambio total de reservas.
- El cambio total de reservas o depósitos se cuenta como hecho neutro: «las reservas varían X (CB + Tesoro + autónomos)», sin decir que el banco central inyecta o drena.
- Los votos, los regímenes y cb_direction no cambian.
- Test: con un regímen DRAIN y las reservas al alza, el texto no puede decir «inyecta». Repite el test para cada divisa y en español e inglés.

2 · GBP: Bank Return parado desde el 02-12, con 31 series retenidas

Hallazgo. En data/gbp/quality.json hay 31 series retenidas (reserves, str_lending, ltr_lending, apf_loan…). Todas tienen la causa «la fuente no ha publicado según su calendario real (último dato 2026-12-02, próxima publicación esperada 2026-12-10)». Rumi decía 1; son 31. La capa del banco central de GBP está ciega desde hace una semana.

Arreglo:

- Diagnostica si el BoE publicó el Bank Return del 10-12 (fuente primaria y URL) y por qué no entró.
- Arréglalo de forma permanente y relanza una ingesta de GBP.
- Las 31 tienen que volver con su fecha real.
- Si el BoE no publicó, demuéstralo con la URL y deja las series como están.

3 · Línea «Desglose» en los 7 boletines

Hallazgo. El formato acordado tiene tres piezas: «saldo fiscal puro · gestión de deuda · QT del banco central». Hoy:

- Solo AUD lo lleva en el boletín, y con dos piezas (falta la QT).
- GBP tiene las tres piezas calculadas en fiscal.json (t597u/t605u), pero el boletín consolidado no las muestra.
- USD, CAD, NZD, CHF y JPY no lo llevan.

Arreglo: una línea Desglose al final del bloque del Tesoro de cada divisa, en español e inglés, con la misma semana o el mismo periodo que la línea fiscal.

Divisa Pieza 1 · saldo fiscal puro Pieza 2 · gestión de deuda Pieza 3 · QT del banco central GBP ya calculada (t605u) ya calculada (t605u) gilt_redeemed_apf; si no se mueve, «0 (ventas APF en pausa)» AUD ya calculada (t592u) ya calculada (t592u) vencimientos de AGS en poder del RBA (t591u). Los semis van como contexto, sin voto, y fuera de la pieza 3 JPY residuo, ya en el boletín emisión neta al sector privado boj_jgb_runoff_daily / treasury_ex_boj_redemptions_daily CAD flujo fiscal sin financiación (ya existe) emisión neta de principal vencimientos de bonos en poder del BoC (variación de bond holdings sin compras) USD DTS sin las cuentas de deuda pública DTS: emisiones menos amortizaciones de deuda pública en efectivo amortizaciones de Treasuries del SOMA (H.4.1). Propón la serie exacta antes de usarla NZD flujo fiscal implícito (ya existe) emisión neta NZDM ventas/vencimientos de NZGB del LSAP al NZDM. LGFA va como línea aparte, sin voto, hasta que Sander decida CHF residuo de la cuenta de la Confederación emisión neta MMDRC y bonos «no aplica (el SNB absorbe con repos y SNB Bills)»

Condiciones:

- Si una pieza no se puede calcular, el texto lo dice con el motivo («sin dato», «no separable: …»). Nunca un 0 inventado.
- Identidad: pieza 1 + pieza 2 = −Δcaja del Tesoro, con tolerancia 0 en todo el histórico común. Es el mismo test que GBP t605u, ahora para cada divisa. La pieza 3 va aparte y fuera de esa suma, como en GBP.
- Sin votos nuevos y sin cambiar ningún voto.
- Golden de cada boletín actualizado.

4 · Series retenidas en NZD (12), CHF (3), JPY (3) y AUD (2)

Para cada una:

- Causa.
- Si es la fuente o es nuestro.
- Arreglo si es nuestro.

Las 12 de NZD (bank bills, NZGB y swaps) seguramente son el 403 de la RBNZ. Confírmalo y dime si vuelven solas cuando el B2 responda.

Series:

- CHF: bills_yield_minus_saron_bps, snb_bills_28d_yield y snb_bills_long_yield.
- JPY: clf_loans_daily, coupons_jgb_net y call_1m_minus_policy_bps.
- AUD: sf_repos_surplus_rate y omo_matured_daily.

5 · SNB: decisión del 10-dic

El tipo está bien en el panel: 0,0 al 11-12. Comprueba que la evidencia y el calendario del SNB tienen la decisión del 10-dic-2026 (mantiene en 0 %) y la próxima del 18-mar-2027, con la URL de snb.ch.

Lo que el informe de Rumi decía y NO es un hueco del dashboard (no lo toques)

- AUD 4,85 % frente a 4,35 %: el dashboard está bien. 4,85 % está verificado en policy_decisions.csv (RBA, 3-nov). El que está viejo es el paquete de la guía.
- GBP PMRR: config/gbp.json ya usa 365–515. El error está solo en la guía.
- CAD «parado al 2-dic»: ya no. Los saldos de liquidación están al 09-12.
- CHF depósitos a la vista al 04-12: es el último dato semanal publicado (sale los lunes), así que no está parado.
- Guías md, PDF y HTML, literatura MMT e incoherencias internas: son documentos de estudio de los bots, no código. No es trabajo tuyo.

Informe que espero

Una PR por punto (1 a 5), cada una con:

- Diagnóstico con evidencia.
- Arreglo.
- Tests.
- El boletín antes y después de cada divisa afectada.
- Merge y regeneración de liquidity_report.json.

Al final, los contadores totales.
