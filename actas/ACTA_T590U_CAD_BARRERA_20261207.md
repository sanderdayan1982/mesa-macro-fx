# Acta t590u (punto 1) · CAD: main en rojo tras el refresco de las 21:30Z y barrera de publicación (7-dic-2026)

Orden: actas/ORDEN_ENZO_CAD_t590u.md (t590u de Sander = t589u en la numeración de Sander). Rama t590u-cad-gate desde main 97c208c82.

## Causa en los datos (commit 54fd5a020, refresh-cad del 7-dic 21:30Z)
1. `central_bank.json series_v04.settlement_total.equivalence_note` = «PRELIMINAR (se sustituye por el definitivo la mañana hábil siguiente)»
   (ingest/blocks_cad_v04.py, cosecha preliminar t510u) no tenía inglés en ingest/texts_en.py → sin equivalence_note_en; el panel pintó
   «[equivalence_note_en missing]» (tests_cad_t531u_panel).
2. `fiscal.json signals.detail` y `regime.json regimes.fiscal.detail` = «V36628 semanal z -0.3 (ESTABLE, …) · RG mensual INYECTA · SIN CONTRADICCIÓN»:
   la plantilla inglesa solo aceptaba INYECTA/DRENA/NEUTRO/NEUTRAL y CONFIRMA/CONTRADICE/SIN DATO NUEVO; ESTABLE (|z| < FISCAL_DIR_Z) y
   SIN CONTRADICCIÓN salieron por primera vez → sin detail_en.
3. ingest/run.py escribió quality.labels_en_missing con esos 3 textos; al volver a anotar cambia quality.json → tests_t537u_idempotencia.

Arreglo en la fuente: ingest/texts_en.py (frase fija de la nota preliminar; ESTABLE y SIN CONTRADICCIÓN en la plantilla V36628; _DIR_EN ESTABLE→STABLE).
data/cad re-anotado con el traductor arreglado (solo se añaden equivalence_note_en / detail_en y se quita labels_en_missing; ningún *_es ni cifra cambia).

## Por qué no lo paró la barrera (tools/t563u_refresh_gate.py)
El log del run del 21:30Z dice «labels_en missing: […3 textos…]» y a continuación «t563u refresh gate cad: PASS (0 fallos)»:
- solo exigía label_en en las entradas de serie; un gemelo X_en ausente o vacío de otro campo (equivalence_note, detail) no se miraba;
- el español solo se buscaba dentro de los *_en que existen;
- no leía quality.labels_en_missing;
- no ejecutaba los tests (decisión t563u: sin navegador en los refrescos).

## Cambios
- tools/t563u_refresh_gate.py: (5) labels_en_missing / labels_es_missing no vacíos → FAIL; (6) X_en vacío → FAIL (8 monedas) y X de
  FREE_KEYS_EN en español sin X_en → FAIL (cad/aud/nzd, mismo recorrido que el anotador); (7) pase nuevo del anotador inglés sobre copia sin
  faltantes e idempotente (cad/aud/nzd); (8) `--run-tests`: test de panel con navegador de la moneda (cad t531u, aud t536u, nzd t557u,
  chf t569u, jpy t581u) + tests_t537u_idempotencia y tests_t548u_en en cad/aud.
- Los 8 refresh*.yml llaman a la barrera con `--run-tests`; cad/aud/nzd/chf/jpy instalan requirements-test.txt + chromium antes de la barrera.
  La rama de fallo sigue siendo solo `bash tools/t564u_on_gate_fail.sh` (test t564u sin cambios).
- Test nuevo ingest/tests_t590u_gate_en_twin.py. Ningún test existente ni golden/copia congelada modificado.

## Bloqueo (STOP, decisión de Sander)
Tras el arreglo quedan 74 CHECK y 1 en rojo: tests_t548u_en §3 (copia congelada ingest/fixtures/t548u_identity/es_fields_main.json.gz,
main f7a5334b) compara 3 campos *_es del CAD que cambian con el dato real:
- data/cad/fiscal.json signals.label_es: INYECCIÓN → NEUTRAL (V36628 z −0,3 ESTABLE, dato 2-dic);
- data/cad/regime.json regimes.fiscal.label_es: INYECCIÓN → NEUTRAL (mismo motivo);
- data/cad/rates.json signals.alerts[0].threshold_es: p97 5,882 → 5,876 (la era suma una sesión).
No se cambia ni el test ni la copia sin orden. Con la barrera ejecutando tests_t548u_en, todo refresco del CAD y del AUD queda retenido
mientras no se decida (el test recorre los dos).

## t593u · §3 de tests_t548u_en: estáticos frente a dependientes del dato (8-dic-2026)

Orden: actas/ORDEN_ENZO_t593u.md. Sander autoriza expresamente modificar el test existente tests_t548u_en §3: «arregla el test, no el dato».

### Campos dependientes del dato (lista escrita en el test, `DATA_DEPENDENT_ES`, con comentario)
Los que nombra la orden y los que cambiaron en los refrescos de datos del bot de CAD/AUD desde el fixture t554u (29fe79a0f):
- `signals/label_es` (5: CAD central_bank, fiscal, rates; AUD central_bank, fiscal)
- `regimes/*/label_es` (4: CAD y AUD, central_bank y fiscal)
- `threshold_es` (16, dentro de alerts)
- `detail_es` del signal_log (75: 62 AUD + 13 CAD)
- `alerts/*` (level_es, message_es, threshold_es de alerts.json y de signals.alerts)
- `flags_es` (3)
- `omo_share_of_es/level_es` y `omo_share_of_es/price_confirmation/level_es` (AUD)
- `tib_settled/level_es` (AUD)
- `history/rows/omo_share_of_es` (AUD, serie numérica)
Estáticos (igualdad exacta): el resto (etiquetas, nombres, notas de método, levels_es, rules_es, changelog, régimen…).

### Rutas dependientes esperadas
El fixture `ingest/fixtures/t548u_identity/es_fields_main.json.gz` pasa a tener dos partes:
- `static`: 454 rutas → valor (igualdad exacta);
- `data_dependent_paths`: 188 rutas, solo rutas, sin valores.
§3 falla si falta alguna ruta esperada («los dependientes deben existir»).
Ausencia legítima vista en los refrescos posteriores al fixture t554u: solo `data/aud/fiscal.json/derived/tib_settled/level_es`,
cuando tib_settled está retenida (refrescos AUD del 7-dic 02:30Z y 07:37Z). Se acepta solo si quality.json la lista como retenida (regla t566u).
El signal_log solo crece (añade entradas al final); las demás ausencias vistas en el historial son anteriores al fixture (campos *_es aún no escritos).

### Fixture
642 → 454 entradas en la comparación exacta; 188 rutas pasan a `data_dependent_paths`. Diff de los estáticos antes/después = 0
(ningún estático cambia, ninguno se añade).

### Excepciones de «no vacío» (comunicadas a Sander)
1. `level_es` = null se acepta si el propio `level` es null (alertas de datos de alerts.json; 8 casos).
2. `threshold_es` = {} se acepta si el propio `threshold` es {} (alertas informativas; 3 casos).

### Test del test (ingest/tests_t593u_section3_static_dynamic.py)
- borrar un estático (rules_es del CAD; levels_es del AUD) → §3 falla;
- signals/label_es INYECCIÓN → NEUTRAL (banco central y fiscal del CAD) → §3 pasa;
- borrar fiscal signals/label_es del CAD → §3 falla;
- dependiente fuera del vocabulario, vacío o con NaN → §3 falla.
