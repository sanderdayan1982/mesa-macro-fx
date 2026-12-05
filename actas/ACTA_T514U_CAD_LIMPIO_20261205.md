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
