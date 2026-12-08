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

## t595u · §3 de tests_t548u_en: dependientes del dato por patrón (8-dic-2026)

Problema: con datos CAD nuevos (refresco local de la rama t589u) fallaban 6 campos `*_es` que el fixture de la t593u trataba como estáticos:
`central_bank.derived.sovereign_bonds_wow_pct.level_es` (NORMAL → VIGILANCIA) y `regime.regimes.fiscal.regime_es`, `confirmed_es`,
`raw_regime_es`, `state.confirmed_es`, `state.raw_es` (INYECCIÓN → NEUTRAL). La barrera t563u habría revertido cualquier refresco del CAD
que cambiara de estado.

### Patrón (ingest/tests_t548u_en.py · ENGINE_STATE_ES_T595U)
Además de la lista DATA_DEPENDENT_ES de la t593u, es dependiente del dato todo `*_es` cuyo gemelo sin `_es` es un código de estado que
calcula el motor. Patrón por nombre de hoja:
- regime_es · raw_regime_es · confirmed_es
- state/raw_es · state/confirmed_es · state/candidate_es
- level_es · reserves_level_es · spread_level_es
- traffic_light_es · direction_es (hoy sin `*_es` en CAD/AUD; cubiertos por si aparecen)
- current_es (régimen vigente en regime_changelog / regime_history)
- new_es · old_es de transitions[] / changelog[] (la ventana de las 12 últimas transiciones y el insert(0) de regime_history desplazan los índices)
- signal_es · phase_es
- etiqueta_es de signals/ y de derived/funding_stress_5d/

Se comprueban por vocabulario permitido: la unión de las tablas de estados de narrative.py (REGIME_ES, GEN_ES, REG_ES, LEVEL_ES_*,
SIGNAL_ES, TRANSMISSION_ES, ROLE_ES, PHASE_ES).
Siguen estáticos (igualdad exacta): levels_es (nombres de umbrales), rules_es (notas de método) y los 2 etiqueta_es de a31_context /
b_confirmation (insignia fija «CONTEXTO»).

### Fixture
- Estáticos (comparación exacta): 454 → 20. Salen 434 entradas.
- data_dependent_paths: 188 → 622.
- Diff de los estáticos restantes antes/después = 0 (ninguno cambia, ninguno se añade).

### Comprobación con los datos CAD nuevos
Con el data/cad del refresco local de la rama t589u (estados nuevos), §3 da 0 fallos.

### Test del test (ingest/tests_t595u_section3_pattern.py)
- régimen fiscal del CAD: regime_es, confirmed_es, raw_regime_es, state.confirmed_es INYECCIÓN → NEUTRAL → §3 pasa;
- level_es NORMAL → VIGILANCIA (sovereign_bonds_wow_pct y series/reserves del CAD) → §3 pasa;
- borrar un estático (levels_es de series/reserves del CAD; etiqueta_es «CONTEXTO» de a31_context del AUD) → §3 falla;
- borrar una ruta dependiente esperada (regimes/fiscal/regime_es y fiscal signals/label_es del CAD) → §3 falla;
- regime_es fuera del vocabulario → §3 falla.

## t596u · arreglo de la barrera del AUD (8-dic-2026)

El refresco AUD del 8-dic (run 47954122461) fue retenido por la barrera t563u por dos causas:
1. §3 de tests_t548u_en: faltaba `data/aud/central_bank.json/derived/omo_matured_daily/level_es`, porque la serie `omo_matured_daily` pasó a
   «retenidas» en quality.json (calendario rba_maturity: último dato 2026-12-02, próxima publicación esperada 2026-12-07).
2. tests_t537u_idempotencia: el refresco AUD reescribía `data/cad/agent.json` con `liquidity_reporter._wj`, que no ponía el salto de línea final.

### Correcciones (orden de Sander t596u)
- §3: la excepción de tib_settled se generaliza. Cualquier ruta `*_es` de una serie (`series|derived|series_v04/<clave>`) que
  `data/<ccy>/quality.json` liste en «retenidas» (bloque/clave) o «withheld» (block/key) puede faltar. Solo vale para esa serie y mientras
  esté retenida. Funciones `series_of_path`, `withheld_series`, `is_withheld_series_path` en ingest/tests_t548u_en.py.
- `liquidity_reporter._wj`: escribe siempre el salto de línea final.
- Test nuevo ingest/tests_t596u_retenidas_newline.py: retenida y ausente → §3 pasa (omo_matured_daily, tib_settled); ausente sin estar
  retenida → §3 falla; la excepción no cubre otra serie; _wj termina en salto de línea y dos escrituras dan bytes idénticos.
- Simulación local de un refresco AUD en vivo con el arreglo: barrera t563u PASS (0 fallos). Identidad t548u: 42 salidas idénticas.
