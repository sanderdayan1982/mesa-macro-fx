# ACTA t677u · punto 2 · GBP Bank Return parado desde el 02-12 (31 series retenidas)

Fecha: 13-dic-2026 (WAT). Rama `t677u-p2-gbp-weekly-report` desde main 2497b8a. Ejecutor: ENZO (herramientas propias).

## Diagnóstico con evidencia
- La BoE SÍ publicó la edición del 9-dic-2026: https://www.bankofengland.co.uk/weekly-report/2026/9-december-2026 (HTTP 200, leída el 13-dic-2026). Reservas 663.200, billetes 102.066, STR 154.230, ILTR 97.131, TFSME 31.863, bonos en libras 12.583, préstamo APF 488.149 £mn.
- IADB (control) no sirve aún el 09-dic (leído el 13-dic-2026; RPWB56A último 02 Dec 2026 = 656.074).
- Causa (nuestra): la cabecera de la columna de referencia pasó de «2 December 2026» a «09-12-2026». `parse_edition` comparaba texto y rechazaba la edición: fetch_note publicado «weekly report page: first column is '09-12-2026', expected '9 December 2026'». Por eso la edición no se archivó y las 31 series siguieron en 2026-12-02.

## Arreglo permanente
- `ingest/weekly_web_gbp.py`: `_head_date` acepta «D Month YYYY» y «DD-MM-YYYY» y compara la FECHA; otra edición o formato desconocido sigue rechazado de forma visible.
- RPWZ4TN y RPWB59A: ver ampliación t680u. RPWZ4TK sale «-» en la página y se sigue saltando (nunca 0). RPWB72A (W&M) no está en la página: espera al IADB.

## Ampliación t680u (orden de Sander 13-dic-2026 12:37 WAT)
- `_head_date` acepta los cuatro formatos ya usados por la BoE: «2 December 2026»/«03 December 2025», «09-12-2026»/«09-09-2026», «12 08 2026» (12-ago-2026). Fixture fija por formato en `ingest/fixtures/t680u/` (páginas oficiales leídas el 13-dic-2026); el test comprueba que la fecha de la cabecera = la de la URL.
- Cabecera ilegible → `UNREADABLE_HEADER` → check `GBP_WEEKLY_HEADER_UNREADABLE` en quality.checks, error en el run (`::error::`, lista errors) y Telegram inmediato (`notify.send`, tag gbp_weekly_web). Lo mismo para cualquier `GBP_WEEKLY_CONTROL_BREACH` (web ≠ IADB).
- RPWZ4TN (Foreign currency reserve assets) y RPWB59A (Foreign currency public securities issued) entran desde la web (config/gbp.json t604u.weekly_report_web.rows). En fecha común manda el IADB (la web solo rellena donde el IADB no sirve aún esa fecha); test con fixture.
- tests_gbp_t604u: solo cambia WEB_CODES (añade las dos series), con el comentario «t680u (OWNER 13-dic-2026): RPWZ4TN y RPWB59A también desde la web del BoE». RPWZ4TK («-») y RPWB72A (no está en la web) esperan al IADB; «-» nunca es 0.
- Corrección del diagnóstico previo: con este parche la edición del 2-dic-2026 trae cabecera «2 December 2026» y la del 9-sep-2026 «09-09-2026»; el formato cambia entre ediciones, no una sola vez.

## Tests
- Nuevo `ingest/tests_t677u_gbp_weekly_web.py` con fixture fija `ingest/fixtures/t677u/weekly_report_9-december-2026.html` (t634u): formatos de cabecera, parseo del 9-dic, rechazo de otras ediciones, merge con fecha real 2026-12-09 y W&M sin estimar. tests_gbp_t604u sigue en verde sin cambios.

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


## Orden t680u (verbatim)

# ORDEN t680u · 13-dic-2026 12:37 WAT · verbatim

RESPUESTA A ENZO · t680u · GBP Bank Return · 13-dic-2026

He comprobado la edición del 9-dic en bankofengland.co.uk:

- reservas 663.200, STR 154.230;
- Foreign currency public securities issued 28.154 (26.482 el 02-12);
- Foreign currency reserve assets 26.686 (25.803 el 02-12).

Coincide con lo que dices. Buen diagnóstico.

1 · El parser tiene que aceptar TODOS los formatos de cabecera que ya ha usado el BoE

No solo «2 December 2026» y «09-12-2026». En ediciones de 2026 ya aparecen al menos:

- 2 December 2026 / 03 December 2025 (día y mes en texto);
- 09-12-2026 / 09-09-2026 (dd-mm-aaaa);
- 12 08 2026 (dd mm aaaa separado por espacios: edición del 12-ago-2026).

Añade una fixture fija para cada uno de estos formatos y un test que compruebe que la fecha leída coincide con la de la URL de la edición (la URL es la referencia). Si la cabecera trae un formato nuevo que no se puede leer, el job tiene que fallar en voz alta con un aviso de Telegram, nunca dejar la serie en silencio una semana como ahora.

2 · RPWZ4TN y RPWB59A desde la web: OK, con condiciones

- RPWZ4TN = Foreign currency reserve assets; RPWB59A = Foreign currency public securities issued. Están en la página y cuadran exactas con el IADB del 02-12.
- Puedes cambiar las aserciones de tests_gbp_t604u solo las que afectan a esas dos series, con el comentario «t680u (OWNER 13-dic-2026): RPWZ4TN y RPWB59A también desde la web del BoE».
- Cuando el IADB publique la misma fecha, manda el IADB. Si la web y el IADB difieren en cualquier fecha común, aviso de Telegram y se usa el IADB.
- RPWZ4TK («-» en la web) y RPWB72A (no está en la web) esperan al IADB. «-» nunca es 0.

3 · Las demás de las 31

En el informe, lista las 31 en tres grupos: las que vuelven con la web, las que vuelven con estas dos y las que esperan al IADB, con la fecha esperada del IADB para cada una.

Después, suite completa y smoke en verde, merge y una ingesta de GBP. Comprueba en data/gbp/quality.json publicado cuántas retenidas quedan.

