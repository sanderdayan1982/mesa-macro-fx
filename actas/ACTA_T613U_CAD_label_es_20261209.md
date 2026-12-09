# ACTA t613u · punto 2 · CAD sin publicar (rates.json.signals.label_es) · 9-dic-2026

Orden: `actas/ORDEN_ENZO_t613u_fusion54_CAD_NZD_estado.md` (t622u, punto 2).

## Síntoma
Los refrescos del CAD (runs 48165914091 del 8-dic 21:31Z y 48240485980 del 9-dic 06:02Z) no se publican: la barrera t563u falla en `tests_t548u_en` §3 con
`data/cad/rates.json/signals/label_es: ruta dependiente esperada ausente`. El último dato publicado del CAD es el del 8-dic 07:15Z.

## Causa (reproducida en local con `python -m ingest.run --ccy cad --lane daily` sobre datos frescos)
- `ingest/funding_cad.py` `LABEL` tiene cinco etiquetas de señal: NORMAL, FLOOR FRICTION, FUNDING STRESS, FUNDING CRISIS, NO SIGNAL.
- `ingest/narrative.py` `REGIME_ES` solo traducía dos («FLOOR FRICTION» y «NO SIGNAL», vía `GEN_ES`/`REG_ES`). `annotate_obj` solo escribe `label_es` cuando la etiqueta está en `REGIME_ES`, y si no está no la escribe y tampoco avisa.
- Con el dato del 8-dic la media de 5 días de CORRA − objetivo bajó de 3,8 a 2,0 pb (nivel WATCH → SAFE): `signals.label` pasó de «FLOOR FRICTION» a «NORMAL» y `label_es` no se escribió. Desde la t528u hasta el 8-dic la señal publicada siempre había sido «FLOOR FRICTION», por eso el defecto estaba latente.
- Cambio que lo desencadenó: el dato nuevo (CORRA del 8-dic entrando en la ventana de 5 días). No lo causan la #51, la #52, la #53 ni la revisión Valet V80691311 del 2-dic (esa serie es el Prime rate; no entra en la señal de financiación).
- El test hizo bien su trabajo: tests_t548u_en §3 exige `signals/label_es` y la serie no está en `retenidas` de quality.json.

## ¿Misma causa que el NZD (schema de la #46, eb3a4ba50)? No
- Run 48240485980 (CAD): «Validate JSON against schema (t608u)» = success, «v0.4 reconciliation» = success, «Anti-invention gate» = success, «Publish gate (t563u)» = failure. No hay `logs/cad/prebarrier_incident.json`.
- Refresco local del CAD con datos frescos: `ingest.validate --ccy cad` → central_bank, fiscal, banking y rates en OK (`rates OK as_of=2026-12-09 health=fresh signal=NORMAL`); ningún `SCHEMA … None is not of type 'number'`. El CAD tiene el voto al día, así que el vote_gate no deja score null y el `else score: number` de la #46 no se dispara.
- Son dos defectos distintos con una misma forma (un defecto latente que solo aparece con un dato nuevo y que el smoke, que corre sobre el dato ya publicado, no veía). Riesgo residual: si algún día el vote_gate deja el CAD en «SIN DATO NUEVO» (score null), le pasará lo del NZD; lo cubre la PR del schema del NZD, que esta PR no duplica ni toca.

## Arreglo
`ingest/narrative.py`: tabla `CAD_FUNDING_SIGNAL_ES` (NORMAL → NORMAL; FUNDING STRESS → ESTRÉS DE FINANCIACIÓN; FUNDING CRISIS → CRISIS DE FINANCIACIÓN) y `annotate_cad_funding_label`, que `annotate_cad_data_dir` llama solo con `components=True` (el CAD) para `rates.json`. El AUD entra con `components=False`, así que su salida no cambia (`tests_t548u_identity` sigue en OK: el AUD publica también una señal «NORMAL» sin label_es). Los valores están en `REGIME_ES` bajo claves `CAD_SIGNAL:*` (vocabulario que exige tests_t548u_en §3) y no entran en `GEN_ES`/`GEN_ENUM` (gate.py, agent.json). Ningún test existente modificado, ningún golden tocado.

## Pruebas
- Test nuevo `ingest/tests_t613u_cad_signal_label_es.py`: sin el arreglo falla (8 fallos, reproduce el error de la barrera); con él pasa. Incluye que el AUD no cambia.
- Refresco local del CAD con y sin el arreglo, mismas entradas: `regime.json`, `agent.json`, `banking.json`, `fiscal.json`, `central_bank.json`, `alerts.json` y `quality.json` idénticos salvo marcas de tiempo; `rates.json` solo gana `signals.label_es = "NORMAL"`. Voto y régimen del CAD sin cambios (NEUTRAL 0,746 · PHASE_REPOSICION). Barrera t563u del CAD con tests (panel, idempotencia, t548u_en): PASS.

## Smoke y rojos de main (9-dic-2026)
- Smoke local de la rama (Python 3.11, mismo conjunto que CI): 99 comprobaciones, 97 en 0 y 2 en rojo. Los dos rojos son los mismos que main, ajenos a esta PR y aceptados por la orden t614u:
  - `tests_flows_jpy`: `KeyError: 'foreign_jgb_flow_weekly'` (el refresco del JPY 885a849ea quitó la serie de data/jpy/fiscal.json; se arregla aparte).
  - `tests_t608u_barrera`: incidencia abierta del NZD (barrera ingest.validate); se pone en verde al publicar el refresco del NZD.
- No se fusiona esta PR mientras main tenga algún rojo distinto de esos dos.
