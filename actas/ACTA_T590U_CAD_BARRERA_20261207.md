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
