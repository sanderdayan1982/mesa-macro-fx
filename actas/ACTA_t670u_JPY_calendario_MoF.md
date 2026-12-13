# ACTA t670u · JPY sin publicar desde el 10-dic · 13-dic-2026

## Orden de Sander (literal)

[t670u] 13-dic-2026 11:33 WAT · verbatim (puntos 4 y 5; repite 1-3 de t669u)

4 · Tu informe dice «Incidencias 0», pero tu propio Telegram de las 10:00 dice otra cosa

Sander tiene el aviso de las 10:00 WAT en su Telegram:

- mesa_jpy STALE y cron_refresh_jpy STALE: el turno laborable del 11-dic a las 09:30Z sin actualizar. El dashboard Mesa Macro del JPY lleva atrasado desde el jueves.
- Clon sucio de nzd-b2 y de pipeline.

Nada de esto sale en tu informe de las 11:18. Esto es exactamente lo que la regla fija prohíbe.

- Arregla ya el JPY. Relanza, encuentra por qué el turno del 11-dic no actualizó y haz el arreglo permanente.
- Limpia los dos clones sucios. Explica qué tenían sin commitear y de dónde salió.
- Los contadores del informe tienen que incluir todo lo que marca el vigilante y los dashboards, no solo el health.json. Explica por qué salía «Incidencias 0».

5 · Telegram: los avisos de root están ahogando los de verdad

Sander tiene más de 1.600 mensajes sin leer: un aviso por cada login SSH y por cada sudo. Así, avisos importantes como el del JPY o el del GBP se pierden.

- Los avisos de root pasan a un resumen diario, a las 22:00 WAT, con el número de logins y de sudos y la lista de comandos. El registro completo sigue en /var/log/sudo-enzo-ops.log.
- Aviso inmediato solo para lo sensible: cambios en g8_sudo_guard, en Check B, en usuarios, claves SSH, sudoers o firewall, borrados fuera de /tmp y cualquier comando fuera de la lista permitida.
- Los avisos de feeds y fallos siguen siendo inmediatos.
- No quites el registro ni el guardián. Solo cambia cómo se notifican.

## Causa raíz (punto 4 · JPY)

1. El calendario de subastas del MoF se guarda en history/jpy/_auction_calendar.json con clave (fecha, emisión). Antes de la subasta el MoF
   lista la emisión sin número («30-year», «5-year»); con el resultado, con número («30-year(92)», «5-year(190)»). La caché conservaba las dos filas.
2. ops_jpy.merge_mof_results leía la fila vieja sin resultados como hueco de liquidación: coverage_gaps 2026-12-09 y 2026-12-11, mof_cut clavado en 2026-12-08.
3. Con eso issued_jgb / issued_tbill quedaban «stale» según su calendario, la regla t514u retiraba net_issuance_private_weekly y el panel dejaba de mostrar «Unexplained residual».
4. tests_jpy_t581u_panel (barrera t563u) fallaba desde el run 48698611609 (11-dic 02:30Z) y la barrera retenía TODO el refresco JPY:
   data/jpy se quedó en el último bueno (10-dic 19:04Z). 9 runs seguidos en rojo con el mismo fallo (logs/jpy/refresh_gate.json).
   No hubo cambio de código JPY entre el último verde (10-dic 19:00Z) y el primer rojo.

## Arreglo (permanente, sin tocar tests existentes)

- ingest/ops_jpy.py: issue_base() y dedupe_calendar(); merge_mof_results ignora la fila previa sin resultados cuando la misma subasta
  (fecha + emisión sin número) ya trae su fila con resultados. Un hueco real (subasta celebrada sin resultado) se sigue marcando.
- ingest/run.py: la caché del calendario se deduplica al guardarse (dedupe_calendar).
- Test nuevo con fixture fija (t634u): ingest/tests_jpy_t670u_calendar.py + ingest/fixtures/t670u/auction_calendar_2026-12-03_11.json
  (filas de la caché de main del 13-dic). Antes del arreglo: gaps 2026-12-09, 2026-12-11, 2026-12-14 y cobertura 2026-12-08;
  después: solo 2026-12-14 (letra 1425, resultado aún no en caché: hueco real) y cobertura 2026-12-11.
- No cambia ningún cálculo, voto, señal ni umbral: la capa fiscal vuelve a votar con la regla de siempre porque su dato vuelve a estar al día.

## Verificación local (13-dic-2026)

- Refresco JPY daily en copia local con el arreglo: coverage_gaps [], mof_cut 2026-12-13, net_issuance_private_weekly fresh 2026-12-11.
- tests_jpy_ops, t581u, t587u, t590u_qt, t594u_fiscal_puro, t581u_panel, t670u_calendar: OK. t563u_refresh_gate --ccy jpy --run-tests: PASS (0 fallos).

## Publicación tras el arreglo: voto fiscal antes y después (13-dic-2026)

- PR #61 fusionada: merge 3abbc377. Lanzamiento manual refresh-jpy lane=all: run 49100786790 (11:54 WAT, success) → commit a9e64a2 «data(jpy): all refresh 2026-12-13T10:57Z».
- JPY quality.json generado 2026-12-13T10:56:51Z = 11:56:51 WAT; as_of fiscal 2026-12-11; as_of régimen 2026-12-10 (antes: generado 10-dic 20:02 WAT, as_of fiscal 2026-12-04).

| | antes (4448ac9, último publicado 10-dic 20:04 WAT) | después (a9e64a2, 13-dic 11:57 WAT) |
|---|---|---|
| Voto fiscal | RED −1 DRAIN | RED −1 DRAIN |
| Régimen | NEUTRAL / YELLOW | NEUTRAL / YELLOW |
| weighted_score | 0.226 | 0.226 |
| flags | BANCO_CENTRAL_DIVERGENTE, FISCAL_DIVERGENTE | BANCO_CENTRAL_DIVERGENTE, FISCAL_DIVERGENTE |

Corrección: el 0.532 → 0.226 que se dio antes salía de mi prueba local SIN el arreglo (la capa fiscal retenida por el hueco falso) y nunca se publicó.
Lo publicado no cambia voto, señal, score ni régimen. Ningún cálculo, umbral ni señal se modificó.
