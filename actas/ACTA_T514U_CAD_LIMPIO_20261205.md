# ACTA T514U — CAD limpio (FRESCA / REFERENCIA) · 5-dic-2026

**Orden:** t514u · Sander (propietario) · 5-dic-2026. Este es el OK expreso que exige el CLAUDE.md del repo.
**Rama:** `t514u-cad-limpio` · repo `sanderdayan1982/mesa-macro-fx` · PR sin fusionar hasta orden de Sander.
**Regla (todas las divisas, aplicada solo al CAD):** los JSON de los bots (`agent`, `central_bank`, `fiscal`, `banking`, `rates`, `regime`) y el panel publican únicamente FRESCA o REFERENCIA. No hay estado PROXY. Nada DEGRADED visible. Una serie STALE por retraso de la fuente sale del voto y de `agent.json` («SIN DATO NUEVO»); queda solo en `quality.json` con su causa y vuelve sola. Capa de publicación: `ingest/publish_clean.py` (`vote_gate` + `clean_block` + sombra v0.4).
**Refresco:** `--lane all` con datos reales en la rama (5-dic-2026, WAT). `data/mesa` y `history/mesa` no se tocan. No hay dispatch de `refresh.yml` en main.
**Resultado del refresco local:** régimen FLOOR_FRICTION, score 0,554, puerta PASS, errors []. `quality.withheld` [], `vote_gate` [], `sin_dato_nuevo` [].

## Las 18 marcas (partidas 1–10)

| # | Partida | Qué se hizo |
|---|---|---|
| 1 | Cabecera «Fiscal flow 7d» | Sustituida por «Lectura fiscal semanal (V36628)»: dirección, Z y fecha (`signals.weekly_reading`). En el refresco: +C$1,7B INYECTA · Z +0,85σ · dato 2026-11-25. |
| 2a | `fiscal_flow_proxy_daily` | Retirada: no se construye, no se publica, no aparece en el panel. |
| 2b | `fiscal_flow_zscore` | Idem. |
| 2c | `fiscal_flow_7d_cum` | Idem. El boletín del Tesoro ya no la usa (antes rellenaba «C$— mm»). |
| 2d | `fiscal_flow_30d_mean` | Idem. |
| 2e | `fiscal_flow_30d_sd` | Idem. |
| 2f | `reserve_impact_daily` | Idem. |
| 2g | `fiscal_regime` | Idem. Se quitó también la tarjeta «Fiscal regime» del panel. |
| 2h | `fiscal_regime_score` | Idem. |
| 2i | `fiscal_stress` | Idem. |
| 3 | `fiscal_flow_weekly_valet` | FRESCA. Etiqueta: «Lectura fiscal semanal (−Δ caja del Gobierno en el BoC)». Calendario `boc_weekly_b2`. Si no hay lectura al día, score None y rótulo «SIN DATO NUEVO». |
| 4 | Componentes sombra v0.4 | Salen de los JSON de los bots. Van a `history/cad/_shadow_v04.json` (los bots no lo leen; `replay_v04` tampoco). |
| 5 | GOCCADDEPTOT | Diagnóstico (Valet HTTP 200, 5-dic): la identidad TOT = AP + V36628 se cumple en 2134 de 2134 semanas (1986-01-01 → 2026-11-18), diferencia máxima 0. BOC = V36628 en 2400 de 2400 semanas. TOT falta el 25-nov mientras AP y BoC sí están publicados: la fuente publica TOT con retraso, no se ha parado. Fechas últimas: TOT 18-nov, BOC 25-nov, AP 2-dic. Se deja de descargar. Se calcula como AP + V36628 hasta la última fecha común, etiqueta «Caja total del Tesoro (calculada: AP + BoC)». CSV histórico en `history/cad/_retiradas/`. |
| 6 | `overnight_ops_net_daily` | Ceros en días hábiles sin operaciones, en calendario de eventos, verificados. Diagnóstico: última OR liquidada 16-nov y vencida 17-nov; última ORR 2023-10-26. SPRA_OUT y SRA_OUT = 0 todos los días hábiles del 18-nov al 4-dic. No es un fallo de ingesta: no hubo operaciones. Campos: `calendar_kind` «evento…», `no_operations_since`, nota de equivalencia. |
| 7 | `repurchased_private` | Retirada del enriquecimiento v0.4, del panel y de lo publicado. Sigue alimentando por debajo `net_issuance_private_daily` a través de `iss`. |
| 8 | V36852 (`bank_assets`) | Retirada a `history/cad/_retiradas/` (y fila en el README de esa carpeta). No se descarga ni se publica. Equivalente StatCan (10-10-0109 / 10-10-0114): solo propuesta, si se alcanza el paso 8; no se añade. |
| 9 | `deposit_rate` | Sale de `OPERATING.BAND.LO` (escalón, calendario `boc_step_band`), `source_id` «OPERATING.BAND.LO», con `in_force_since`. La fórmula anterior coincide con esta serie en todas las fechas desde 2020-03-27 (la ventana de 750 días no se ve afectada). Antes de 2020 la fórmula era incorrecta porque ignoraba el corredor de 25 pb. |
| 10 | Pestaña SYSTEM | Sin STALE. Taxonomía publicada: solo FRESCA / REFERENCIA. |

## Cambios extra de redacción del panel (para llegar a cero STALE / DEGRADED / PROXY)

Comprobación headless (Chrome, copia temporal de `cad/index.html` apuntando a un servidor local con `data/cad`; la copia no se commitea). Pestañas COMMAND, REGIME, ALERTS, AGENT, CALENDAR, HISTORY y SYSTEM: cero apariciones de stale / degraded / proxy (mayúsculas o minúsculas). 138 FRESCA y 16 REFERENCIA.

Para llegar a cero, además de las 18 marcas, se retocó la redacción visible:

- Texto de metodología en SYSTEM: ya no dice «fiscal flow proxy = −Δ(balance at BoC + term deposits)». Ahora describe la lectura semanal de V36628 y los saldos RG solo como saldos, sin derivados diarios.
- Puerta anti-invención: el ítem «A5 hash/degraded» se muestra como «A5 hash/integridad» (el chequeo en `ingest/gate.py` no cambia; solo el rótulo en el panel CAD).
- Operator log (SYSTEM): en el JSON recortado, la clave `"degraded"` se muestra como `"incidencias"` (los logs siguen igual; es un `replace` visual).
- Pie de la tarjeta del agente: «degradado: ninguno» → «incidencias: ninguna».
- Subtítulo capa 2: «lectura semanal V36628 (−Δ caja del Gobierno en el BoC, vota) · saldos RG mensuales de referencia (PSPC, no votan)».
- Subtítulo capa 4: «deposit rate = OPERATING.BAND.LO (BoC)», ya no «target − 5 bp (since 2025-01-30)».
- Boletín del Tesoro (`ingest/liquidity_reporter.py`): usa la Z de la lectura semanal y la emisión neta de 5 sesiones en el mismo signo que F4 (en el refresco: Z +0,85; C$+3,73 mm, drena reservas). Ya no menciona el acumulado de 7 días ni deja el hueco «C$— mm».
- F7 Tesoro, solo en el `daily_log` del CAD: NZD y CHF se rotulan «(aproximación)» en vez de «(proxy)». Archivo: `ingest/narrative.py`, función `f7_treasury`, rama `me == "CAD"`. No se tocan `gbp/index.html` ni los `agent.json` de las demás divisas (diff vacío frente a main). En las otras páginas, si se regeneraran, seguirían viendo «(proxy)». El blotter y la tabla de jefe del panel CAD no muestran «(proxy)» porque el CAD no es una de las divisas proxy (GBP/NZD/CHF).

## Tests cambiados (sin debilitarlos) y test nuevo

- **Nuevo:** `ingest/tests_cad_t514u_publish_rule.py` — recorre `status` / `calendar_status` / `freshness` / `estado` en los 6 JSON de los bots; prohíbe claves retiradas, `components_v04` en esos JSON, la palabra «proxy» en etiquetas, y estados distintos de FRESCA/REFERENCIA; comprueba etiquetas, `deposit_rate`, que GOCCADDEPTOT no se descarga, `publish_rule`, `quality.withheld`, cadenas del panel, y pruebas unitarias de `clean_block` y `vote_gate`. Ampliado: el boletín no puede llevar el acumulado de 7 días ni «C$— mm»; el `daily_log` del CAD no puede llevar «(proxy)» / stale / degradad*; el HTML debe llevar «hash/integridad», «incidencias», el subtítulo de V36628 y OPERATING.BAND.LO.
- `schema/block.schema.json` ~253–260 (`$defs.status.enum`): se añade `"reference"`.
- `ingest/tests_cad_source_current_schema.py:15` y `:28`: ALLOWED y el mensaje del enum incluyen `"reference"` (el resto de estados siguen exigidos).
- `ingest/tests_cad_statcan.py:62–63`: en vez de exigir `bank_assets` degradada, exige que esté retirada (ni se descarga ni se construye). Más estricto.
- `ingest/tests_cad_t510u_proxies.py:45`: de 5 mensuales a 4 (V36852 retirada).
- `ingest/tests_cad_t510u_proxies.py:53`: V36852 en `banking.retired`, fuera del cálculo de volumen del bloque B.
- `ingest/tests_cad_t510u_proxies.py:60`: GOCCADDEPTOT sale del set de series descargadas.
- `ingest/tests_cad_t510u_proxies.py:199`: los derivados diarios del CSV RG no se publican (más estricto que «no votan»).
- `ingest/tests_cad_t510u_proxies.py:204`: V36852 en `_retiradas`, ausente de `banking.json`.

**Smoke:** 28/28 (los 27 de main más el test nuevo).

## Diagnósticos 5 y 6 (evidencia)

Ver marcas 5 y 6 arriba. Conclusión 5: TOT no está muerta; va con retraso frente a AP y BoC; la identidad aguanta en toda la historia común, así que el cálculo oficial «AP + BoC» es FRESCA. Conclusión 6: los ceros posteriores al 17-nov son días sin operaciones, no un hueco de ingesta.

## CIRO / ARGOS

En el repo no aparecen los nombres CIRO ni ARGOS. El único canal de alerta es `ingest/notify.py` (Telegram): dispara cuando un bloque queda `unavailable` o `degraded`, y el digest muestra LAG por bloque. No existe alerta por serie. No se ha construido nada nuevo (hace falta orden expresa de Sander).

## Pendiente de confirmación de Sander

1. **Alertas `fiscal_extraordinary` y `fiscal_drain`:** se retiraron de `config/cad.json` y quedaron listadas en `alerts.retired_t514u`, porque colgaban de los derivados diarios del CSV RG (partida 2) y de un estado DEGRADED/STALE que ya no puede verse. Confirmar que esa retirada es definitiva.
2. **Alerta por serie a CIRO/ARGOS:** no existe hoy; no se ha construido. Si se quiere, hace falta una orden nueva.
3. **F3, mes y trimestre móvil:** el `daily_log` dice «mes: no publicado por la fuente, trimestre móvil: no publicado por la fuente». No es una marca STALE/DEGRADED/PROXY, pero conviene que Sander diga si ese texto debe mostrarse, ocultarse o reformularse.

## Qué no hace esta orden

No fusiona. No lanza `refresh.yml` en main. No empieza otra divisa. No añade un equivalente StatCan de V36852 (solo se puede proponer).

## t515u — respuestas al PR #19 (orden de Sander, 5-dic-2026)

Misma rama `t514u-cad-limpio`, mismo PR #19. Sin fusionar y sin dispatch en main. Refresco local `--lane all` con datos reales: FLOOR_FRICTION, score 0,554, puerta PASS. Smoke 28/28.

1. **Alertas fiscales sustituidas, no solo retiradas.** Las dos antiguas (sobre derivados del CSV RG) quedan en `alerts.retired_t514u` con la nota de sustitución. Nuevas reglas en `config/cad.json`, ambas sobre `fiscal.fiscal_flow_weekly_valet`, la lectura semanal que vota (−Δ V36628):
   - `fiscal_extraordinary`: `abs_z >= 2`, sobre la misma z de 26 semanas que usa la lectura (`zscore_abs`).
   - `fiscal_drain`: `streak DRENA >= 2`, es decir, DRENA dos semanas seguidas (`drena_streak`, con los mismos umbrales ±0,5).
   - Evaluadores nuevos en `ingest/engine.py` `_rule_hit`. Son aditivos: ninguna otra divisa usa esas expresiones. Si la lectura no está al día, el valor es None y la alerta no salta.
   - Hoy: ninguna de las dos activa (|z| 0,85; racha DRENA 0; la última DRENA fue la semana del 11-nov, z −2,0).
2. **`quality.json` → `retenidas`.** Lista para que los bots especialistas avisen ellos mismos a ARGOS y CIRO; no se añade Telegram.
   - Campos de cada fila: `serie`, `codigo`, `capa`, `ultimo_dato`, `debia_publicarse`, `causa`, `fuera_del_voto_desde`, además de `bloque`, `clave` y `entrada_de_voto`.
   - Se recalcula en cada ejecución a partir de lo retenido en ese momento, así que se vacía sola cuando la fuente publica.
   - `fuera_del_voto_desde` se conserva del `quality.json` anterior mientras la serie siga retenida.
   - Código: `ingest/publish_clean.py` `retenidas()`. Hoy la lista está vacía (`[]`).
3. **F3 sin «no publicado por la fuente».**
   - Nuevas `fiscal.derived.fiscal_flow_weekly_4w` y `fiscal_flow_weekly_13w`: suma de 4 y 13 semanas de −Δ V36628 (`S.rolling_sum`, igual que `fiscal_flow_4w_cum` del AUD). Son FRESCA y no votan.
   - F3 del CAD dice «mes (4 semanas)» y «trimestre (13 semanas)».
   - Regla para todas las divisas, en `ingest/narrative.py` `f3_treasury`: un dato inexistente se omite.
   - No se regeneran los datos de las otras divisas en este PR. En su próximo refresco desaparece «trimestre móvil: no publicado por la fuente» del F3 de AUD, JPY y CHF.
   - Queda la frase femenina en F2 («atribución semanal no publicada por la fuente», `ingest/narrative.py:347` y `:355`). Afecta a EUR, CHF y NZD (listas `portfolio_monthly`) y no se ha tocado, porque describe una atribución, no un dato ausente. Lo decide Sander.
4. **F1 abre con el dato más fresco.**
   - Diario `TOTAL_SETTLEMENT_BALANCES` (`central_bank.series_v04.settlement_total`): valor, fecha y variación de 5 y 20 sesiones. Después, «semanal al 2026-11-25 (control): …» con V36636. Se usa fecha ISO, como el resto de la narrativa, para que la puerta A1 la trace.
   - Para la variación de 20 sesiones se completó el archivo diario `history/cad/market_ops_indicators.csv` con Valet solo desde la ruptura RTR (2026-11-04), sin empalmar con la serie solo-Lynx. Ventana de 20 sesiones: 2026-11-05 → 2026-12-04.
   - **Motor del régimen del BC: no se toca.** Sigue en v0.3 sobre el B2 semanal: banda de Net Liquidity, `reserves_wow` de V36636 y nivel de reservas, as-of 2026-11-25. Los componentes v0.4 sobre Lynx diario siguen en sombra.
   - **Propuesta (solo propuesta):** no pasar todavía el régimen del BC al diario. Net Liquidity (activos totales − depósitos del Gobierno − SRA) solo existe en el B2 semanal. El diario total tiene historia solo desde 2026-11-04, sin ruptura, e insuficiente para los cortes de era. Opción para decidir más adelante: sustituir solo el componente de flujo `reserves_wow` por la variación de 5 sesiones del total diario cuando haya al menos 52 semanas de historia posterior a la ruptura, con recalibración de los cortes. Hasta entonces, el diario manda en el texto (F1) y el semanal en el voto.
5. **V36852:** la búsqueda de un sustituto en Statistics Canada (10-10-0109 / 10-10-0114) queda pendiente para otra orden de Sander. No se ha hecho ni se ha añadido nada.

**Tests (t515u):** solo se amplía el test nuevo `ingest/tests_cad_t514u_publish_rule.py`:
- reglas y evaluación de las dos alertas;
- campos publicados de la lectura semanal;
- `retenidas`: una serie retrasada simulada aparece con todos los campos, conserva «fuera del voto desde» y desaparece tras la publicación simulada;
- ausencia de «no publicado por la fuente» en `narrative.py` y en el `daily_log`;
- F3 con 4 y 13 semanas;
- F1 abriendo con el diario y con el semanal de control.

No se ha modificado ningún otro test existente.

## t516u — decisiones de Sander y fusión (6-dic-2026)

1. **Relleno de `history/cad/market_ops_indicators.csv` desde el 4-nov: ACEPTADO.** Claude (revisión independiente) lo cotejó fila por fila con Valet (SETTLEMENT_BALANCES / TOTAL_SETTLEMENT_BALANCES) del 4-nov al 4-dic: coincidencia exacta, sin empalme con el tramo anterior a la ruptura RTR (2026-11-04).
2. **«no publicado por la fuente» fuera de la narrativa en todas las divisas.**
   - En `ingest/narrative.py`, F2 (`portfolio_monthly`, EUR · CHF · NZD): si el dato solo existe en mensual se da el mensual con su fecha real como referencia («(referencia mensual, fecha)» o «(referencia mensual): stock de fecha …»), sin la frase «atribución semanal no publicada por la fuente».
   - En F4 se quita también la variante «vencimientos no publicados por la fuente» y se omite lo que falta.
   - Solo cambia el código. Los datos de las demás divisas no se regeneran en este PR; el texto nuevo sale en su próximo refresco.
   - El test `ingest/tests_cad_t514u_publish_rule.py` genera en memoria la narrativa de las 8 divisas (sin escribir y con el jefe simulado) y falla si aparece «no publicado/a(s) por la fuente».
3. **Motor del BC:** se queda con el B2 semanal (V36636). Pendiente anotado en `CALIBRACION_CAD.md`.

## t517u — tarjeta «Reserves» de la cabecera con el dato diario (6-dic-2026)

Orden de Sander t517u (aprueba el PR si el smoke está en verde). Rama `t517u-reservas-diario`, desde main tras `7f27e06a`.

- **Cambio (solo `cad/index.html`, tarjeta «Reserves» de COMMAND):** el valor principal es el total diario de saldos de liquidación (`central_bank.series_v04.settlement_total`, TOTAL_SETTLEMENT_BALANCES, Lynx + RTR; la misma serie que abre F1) con su fecha y la variación de 5 sesiones (calculada en el panel con la misma ventana que F1). Debajo, en pequeño: «semanal al <fecha> (control): <valor> mm», con la fecha y el valor de V36636 leídos del JSON.
- **Nivel y rango:** los umbrales (rango 50–70 mm, STRESS, CRISIS) existen solo para el semanal V36636 en `config/cad.json`. El nivel SAFE/STRESS y el rango del BoC se quedan con el semanal y la tarjeta lo dice: «nivel según el semanal».
- **No se toca** el motor del régimen ni ningún JSON: no hace falta campo nuevo.
- **Test:** se amplía `ingest/tests_cad_t514u_publish_rule.py` (bloque t517u): la tarjeta lee `settlement_total`, lleva el texto del diario con fecha y 5 sesiones, la línea de control semanal y «nivel según el semanal», y el nivel sigue saliendo del semanal. Comprobado que el test falla con la tarjeta anterior. No se modifica ningún otro test.
- Commit sin `[skip netlify]` porque cambia HTML (lección de t516u).
