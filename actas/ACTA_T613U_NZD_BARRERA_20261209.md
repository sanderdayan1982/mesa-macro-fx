# ACTA t613u · punto 3 · NZD sin publicar (barrera «ingest.validate») · 9-dic-2026

Órdenes: `actas/ORDEN_ENZO_t613u_p3_NZD_barrera.md` (t622u) y `actas/ORDEN_ENZO_t614u_salir_rojo_main.md` (t623u, punto 1), textos íntegros.

## Síntoma
`logs/nzd/prebarrier_incident.json`, 4 incidencias el 9-dic (runs 48225099333, 48240274958, 48364234214, 48394158212):
`rates ERR as_of=… health=fresh signal=SIN DATO NUEVO`. El refresco no se publica y se queda el último `data/nzd` bueno.

## Causa
La línea que quedó en la incidencia es solo la última de la salida del validador. La anterior es la que explica el ERR:

    SCHEMA rates signals/score -> None is not of type 'number'
    SCHEMA banking signals/score -> None is not of type 'number'

- No es contradictorio: `source_health.status` mide la descarga (16 de 16 series cargadas) y «SIN DATO NUEVO» es el estado
  de voto que fija `publish_clean.vote_gate` (t514u) cuando una entrada de voto no está al día (en rates: bank_bill_30d,
  bank_bill_90d, nzgb_10y). La capa sale sin voto: traffic NONE, score null, label «SIN DATO NUEVO». Es el diseño.
- Lo que se rompió es el schema. `schema/block.schema.json` permite `signals.score` null desde t514u, pero el commit eb3a4ba50
  (t597u, GBP, entró en main con la PR #46 el 8-dic) añadió en la raíz `if currency == GBP … else score: number`. El «else» exige
  número a toda moneda que no sea GBP y anula el null del vote_gate. El NZD pasó con ese schema el 8-dic (17:48Z) porque entonces
  todas sus entradas de voto estaban al día. Desde el 9-dic el refresco de GitHub no obtiene los datos nuevos de las
  tablas B2 del RBNZ (bank bills y nzgb_10y), la capa queda sin voto y el schema la rechaza. La salida de ese mismo estado
  reproduce el hash del daily_log del run 48394158212 (6c566c91bbf5054d) y el mismo régimen.
- Detrás había un segundo bloqueo que el schema tapaba: con la capa en ese estado, `banking.volume_confirmation.text`
  sale «crédito, dinero y depósitos (referencia mensual de octubre de 2026): SIN DATO NUEVO» (estado a secas de
  `confirm_text`). `texts_en.py` solo traducía «SIN DATO NUEVO para …», el texto no tenía gemelo inglés y la barrera t563u
  (0 label_en missing) habría retenido el refresco en el paso siguiente (3 fallos).

## Arreglo (sin relajar ninguna barrera)
1. `schema/block.schema.json`: el «else» se queda igual (score número) salvo cuando `signals.traffic_light == NONE`, que es
   exactamente el estado del vote_gate. Un semáforo vivo (GREEN/YELLOW/RED) con score null, o un score fuera de rango, sigue fallando
   en las 8 monedas. GBP no cambia.
2. `ingest/texts_en.py`: plantilla para «<sujeto> (referencia mensual de <mes> de <año>): SIN DATO NUEVO» →
   «<subject> (monthly reference for <Month> <year>): NO NEW DATA». No cambia ninguna plantilla existente.

## Tests
Nuevo: `ingest/tests_t613u_nzd_barrera.py` (10 casos). Reproduce el fallo con el «else» antiguo, comprueba que el schema actual
acepta el estado de vote_gate de rates y banking, que la barrera sigue cerrada (score null con semáforo vivo, score fuera de rango, en 7 monedas),
que GBP no cambia y el gemelo inglés. Sin el arreglo, 3 casos fallan. No se modifica ningún test existente ni ningún golden.

## Voto y régimen
Mismas entradas, código de main frente a la rama, con y sin red (ingest.run --ccy nzd --lane daily): señales de las 4 capas
(semáforo, score, label) y regime.json idénticos. Solo cambia `banking.json` (el `text_en` nuevo) y desaparece
`labels_en_missing` de quality.json en el caso sin red.

## Incidencia con todas las líneas (t614u, punto 1)
`tools/t608u_prebarrier.py` guardaba como máximo 3 líneas «FAIL» y la última excepción; con el validador, que imprime
«SCHEMA …» y luego «<capa> ERR …», solo quedaba la última línea y la causa no se veía. Ahora `error_lines` guarda todas las líneas de error
(FAIL, GATE FAIL, SCHEMA, MISSING, HEARTBEAT, ERROR, las «ERR» del validador y la excepción final; máx. 40, sin IP ni claves),
las «FAIL» primero como antes. `line` junta las líneas con « | » y `lines` las lleva por separado. Test nuevo:
`ingest/tests_t614u_incidencia_lineas.py` (8 casos; incluye el caso real del NZD).

## Excepción autorizada por Sander (t614u, solo para esta PR)
Se fusiona con un único rojo aceptado en el smoke: **tests_flows_jpy**. Causa: el refresco del JPY 885a849ea (9-dic 02:33Z) quitó
`foreign_jgb_flow_weekly` de `data/jpy/fiscal.json` y el test lee esa serie (`KeyError: 'foreign_jgb_flow_weekly'`). Es anterior y ajeno a
esta PR; se arregla aparte (JPY).
`tests_t608u_barrera` también falla antes del refresco porque lee la incidencia abierta del NZD; debe ponerse en verde tras el refresco del NZD.

## Pendiente (no se toca aquí)
- El AUD usa la misma `confirm_text`; con este arreglo también tiene su gemelo inglés.
- La causa de que el refresco de GitHub no obtenga las tablas B2 del RBNZ (desafío de Cloudflare a la IP del runner) no se arregla desde el código.
