# Acta t528u · CAD · etiquetas en español desde los JSON (opción B)

Orden de Sander, 6-dic-2026. Rama `t526u-cad-tarjeta`. Sin fusión.

El motor, al refrescar, escribe la etiqueta ya traducida en campos nuevos (`level_es`, `regime_es`, `spread_level_es`, `reserves_level_es`, `label_es`, `etiqueta_es`, `confirmed_es`, `levels_es`, `message_es`, …) junto a los códigos, que no se tocan. El panel solo pinta esos campos.

Diccionario único en `ingest/narrative.py`: se mantienen íntegros `GEN_ES` y `REG_ES` (los textos en español que ya salían no cambian) y se amplían con:

- funding: SAFE→NORMAL, WATCH→FRICCIÓN, STRESS→ESTRÉS, CRISIS→CRISIS
- resto de series: SAFE→NORMAL, WATCH→VIGILANCIA, STRESS→ESTRÉS, CRISIS→CRISIS

`funding_cad.ES` y `notify.REG_ES` pasan a ser alias de ese diccionario.

Si un código no está, se escribe tal cual y el anotador lo declara. No se inventa español. En el changelog del replay v0.3 quedan sin traducir `NEUTRAL_PARTIAL` y `NEUTRAL_CONFLICT` (no existían en GEN_ES/REG_ES); el panel muestra el código.

El test de t521u (comentario t528u) recorre el texto visible del panel (no las clases CSS) y comprueba que cada código de los 7 JSON + alertas tiene su `*_es`. El 29 de días de ESTRÉS no se toca.
