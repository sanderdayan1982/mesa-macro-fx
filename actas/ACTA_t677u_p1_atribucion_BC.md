# ACTA t677u · punto 1 · atribución MMT de la línea del banco central (USD, EUR, GBP, CAD, AUD, CHF)

Fecha: 13-dic-2026 (WAT). Rama `t677u-p1-atribucion-bc` desde main 2497b8a. Ejecutor: ENZO (herramientas propias; sin Claude Code ni Codex).

## Diagnóstico (comprobado contra el repo y contra data/mesa/liquidity_report.json generado 2026-12-13T01:11:55Z)
- `ingest/liquidity_reporter.py` main 2497b8a: el verbo del BC salía de `_tri(<cambio total de reservas/depósitos>)` en las líneas 342 (USD), 400 (EUR), 498 (GBP heredado), 549 (CAD), 669 (AUD), 716 (CHF) y en las gemelas inglesas 790 (CAD) y 846 (AUD). Coincide con la orden.
- Prueba en lo publicado: USD «La Reserva Federal (Fed) inyecta liquidez: las reservas … al alza en US$86,9 mm» con `cb_regime = DRAIN`; CHF «El SNB inyecta liquidez … +6,34» con régimen BC NEUTRAL.
- GBP en vivo usa `_build_gbp_t597u` (method_tag gbp_t597u_repo_apf), cuyo verbo ya sale solo del régimen; con NO SIGNAL no lleva verbo. Su texto publicado no cambia. Se corrige igualmente el builder heredado `_build_gbp`.
- USD, EUR y CHF no tienen boletín inglés (BUILDERS_EN solo CAD y AUD; GBP por t597u). El test inglés cubre CAD, AUD y GBP t597u; no se crean gemelas nuevas en este punto.

## Arreglo (presentación, no voto)
- Nuevo `_cb_verb`: el verbo sale del régimen confirmado de la capa (`regimes.central_bank.confirmed` o `regime`, igual que `_bulletin`). Estados no direccionales: «no tiene régimen direccional confirmado (X)». Sin régimen: solo el signo de las operaciones propias (Fed: SOMA y ON RRP; BCE: APP/PEPP, MRO, LTRO; BoE: STR, ILTR, APF; BoC: repos y bonos; RBA: OMO y bonos; SNB: SNB Bills y repos). Signos opuestos no se suman (sin neto inventado); un dato ausente no es 0.
- El cambio total de reservas/depósitos/saldos se escribe como hecho neutro al final: «(fecha; CB + Tesoro + autónomos)» / «(date; CB + Treasury + autonomous factors)».
- Votos, regímenes y `cb_direction` no cambian: `_bulletin` y sus argumentos de respaldo quedan igual (comprobado: cb_direction idéntico antes/después en las 6 divisas).

## Tests
- Nuevo `ingest/tests_t677u_cb_attribution.py` con fixture fija `ingest/fixtures/t677u/cb_attribution.json` (t634u): régimen DRAIN + reservas al alza → nunca «inyecta» (es) ni «inject» (en), para USD, EUR, GBP, CAD, AUD, CHF (es) y CAD, AUD, GBP t597u (en); sin régimen → verbo de las operaciones propias; operación ausente → «sin dato», no «estable».
- Golden t548u (`ingest/fixtures/t548u_identity/golden_main_py311/py313.json.gz`): actualizadas SOLO las 6 salidas `<ccy>/liquidity_bulletin.json` (USD, EUR, GBP heredado, CAD, AUD, CHF) con `tools/t677u_update_bulletin_golden.py`, que para si cualquier otra salida difiere. Autorizado por la orden (golden de cada boletín). Ningún otro test existente cambia.
- Smoke local (Python 3.11, navegador obligatorio) rama vs main 2497b8a, CHECK a CHECK: 104 en main, 105 en la rama; única diferencia: `+ tests_t677u_cb_attribution 0`. Rojos previos de main, iguales en ambos: tests_chf_t578u, tests_gbp_t605u, tests_gbp_t606u, tests_nzd_t557u, tests_t595u_cad_fiscal_split, tests_t611u_gbp, tests_t611u_iltr_backup. Ningún rojo nuevo.

## Efecto lateral
- notify.py avisa «FLUJO LIQUIDEZ BC» cuando cambia el texto de cb_message: en el primer refresco de cada divisa tras el merge saldrá un aviso por divisa con el texto nuevo (una sola vez).

## Boletín antes y después (datos de main a 13-dic-2026)

### USD (cb_direction antes DRAIN · después DRAIN)
- Antes (es): 🇺🇸 La Reserva Federal (Fed) inyecta liquidez: las reservas bancarias (WRESBAL) varían al alza en US$86,9 mm en la semana hasta US$2.992,3 mm (2026-12-09), con variación de Treasuries en cartera de US$+5,4 mm y flujo diario en ON RRP de US$−2,3 mm (impulso a reservas −ΔON_RRP en 5 sesiones de US$+0,1 mm; stock ON RRP US$0,4 mm).
- Después (es): 🇺🇸 La Reserva Federal (Fed) drena liquidez (régimen confirmado de la capa BC: DRAIN; SOMA y ON RRP): variación de Treasuries en cartera SOMA de US$+5,4 mm y flujo diario en ON RRP de US$−2,3 mm (impulso a reservas −ΔON_RRP en 5 sesiones de US$+0,1 mm; stock ON RRP US$0,4 mm); las reservas bancarias (WRESBAL) varían al alza en US$86,9 mm en la semana hasta US$2.992,3 mm (2026-12-09; CB + Tesoro + autónomos).

### EUR (cb_direction antes DRAIN · después DRAIN)
- Antes (es): 🇪🇺 El Banco Central Europeo (BCE) drena liquidez: el exceso de liquidez varía €−2,0 mm en la semana hasta €2.034,3 mm (2026-12-10), con variación en la cartera de bonos de política monetaria de €−10,8 mm y operaciones de refinanciación MRO (€20,39 mm) y LTRO (€29,17 mm).
- Después (es): 🇪🇺 El Banco Central Europeo (BCE) drena liquidez (régimen confirmado de la capa BC: DRAIN; APP/PEPP, MRO y LTRO): variación en la cartera de bonos de política monetaria (APP/PEPP) de €−10,8 mm y operaciones de refinanciación MRO (€20,39 mm) y LTRO (€29,17 mm); el exceso de liquidez varía €−2,0 mm en la semana hasta €2.034,3 mm (2026-12-10; CB + Tesoro + autónomos).

### GBP (cb_direction antes null · después null)
- Antes (es): BoE · STR net flow (+ allocated, − matured; by operation) +4,8 bn GBP (2026-12-10)
- Después (es): BoE · STR net flow (+ allocated, − matured; by operation) +4,8 bn GBP (2026-12-10)
- Antes (en): BoE · STR net flow (+ allocated, − matured; by operation) +4.8 bn GBP (2026-12-10)
- Después (en): BoE · STR net flow (+ allocated, − matured; by operation) +4.8 bn GBP (2026-12-10)

### CAD (cb_direction antes INJECTION · después INJECTION)
- Antes (es): 🇨🇦 El Banco de Canadá (BoC) inyecta liquidez: las reservas (settlement balances) varían C$+4,68 mm hasta C$85,95 mm (2026-12-09), con repos de liquidez a plazo en C$70,49 mm (Δ C$+5,32 mm) y variación de bonos soberanos en cartera de C$+1,07 mm.
- Después (es): 🇨🇦 El Banco de Canadá (BoC) inyecta liquidez (régimen confirmado de la capa BC: INJECTION; repos y bonos): repos de liquidez a plazo en C$70,49 mm (Δ C$+5,32 mm) y variación de bonos soberanos en cartera de C$+1,07 mm; las reservas (settlement balances) varían C$+4,68 mm hasta C$85,95 mm (2026-12-09; CB + Tesoro + autónomos).
- Antes (en): 🇨🇦 The Bank of Canada (BoC) injects liquidity: reserves (settlement balances) change C$+4.68 bn to C$85.95 bn (2026-12-09), with term liquidity repos at C$70.49 bn (Δ C$+5.32 bn) and a change in sovereign bonds held of C$+1.07 bn.
- Después (en): 🇨🇦 The Bank of Canada (BoC) injects liquidity (confirmed central-bank layer regime: INJECTION; repos and bonds): term liquidity repos at C$70.49 bn (Δ C$+5.32 bn) and a change in sovereign bonds held of C$+1.07 bn; reserves (settlement balances) change C$+4.68 bn to C$85.95 bn (2026-12-09; CB + Treasury + autonomous factors).

### AUD (cb_direction antes INJECTION · después INJECTION)
- Antes (es): 🇦🇺 El Banco de la Reserva de Australia (RBA) inyecta liquidez: los saldos de liquidación (ES balances) varían A$+1,25 mm hasta A$162,46 mm (2026-12-10), con operaciones OMO vivas en A$44,87 mm y variación semanal de bonos en AUD de A$+1,74 mm.
- Después (es): 🇦🇺 El Banco de la Reserva de Australia (RBA) inyecta liquidez (régimen confirmado de la capa BC: INJECTION; OMO y bonos): operaciones OMO vivas en A$44,87 mm y variación semanal de bonos en AUD de A$+1,74 mm; los saldos de liquidación (ES balances) varían A$+1,25 mm hasta A$162,46 mm (2026-12-10; CB + Tesoro + autónomos).
- Antes (en): 🇦🇺 The Reserve Bank of Australia (RBA) injects liquidity: settlement balances (ES balances) change A$+1.25 bn to A$162.46 bn (2026-12-10), with OMO outstanding at A$44.87 bn and a weekly change in AUD bonds of A$+1.74 bn.
- Después (en): 🇦🇺 The Reserve Bank of Australia (RBA) injects liquidity (confirmed central-bank layer regime: INJECTION; OMO and bonds): OMO outstanding at A$44.87 bn and a weekly change in AUD bonds of A$+1.74 bn; settlement balances (ES balances) change A$+1.25 bn to A$162.46 bn (2026-12-10; CB + Treasury + autonomous factors).

### CHF (cb_direction antes NEUTRAL · después NEUTRAL)
- Antes (es): 🇨🇭 El Banco Nacional Suizo (SNB) inyecta liquidez: los depósitos a la vista domésticos varían CHF +6,34 mm en la semana hasta CHF 434,0 mm (2026-12-04), con vencimientos semanales de SNB Bills por sin dato (stock SNB Bills CHF 85,2 mm, repos de absorción CHF 71,1 mm).
- Después (es): 🇨🇭 El Banco Nacional Suizo (SNB) mantiene neutral su impulso de liquidez (régimen confirmado de la capa BC: NEUTRAL; SNB Bills y repos): vencimientos semanales de SNB Bills por sin dato (stock SNB Bills CHF 85,2 mm, repos de absorción CHF 71,1 mm); los depósitos a la vista domésticos varían CHF +6,34 mm en la semana hasta CHF 434,0 mm (2026-12-04; CB + Tesoro + autónomos).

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
