# ACTA t627u · punto 1 · la prueba en seco (#58) entra en main como INFORMATIVA · 10-dic-2026

Orden: `actas/ORDEN_ENZO_t627u_dryrun_AUD.md` (t627u, literal; copia de `/workspace/vps-notes/ORDEN_ENZO_t627u_dryrun_AUD.md`).

## Decisión de Sander (t627u, punto 1)
- «Fusiónala con el job refresh-dryrun en modo informativo: corre en cada PR, enseña todas las líneas en el resumen y no bloquea la fusión.»
- «Pasa a obligatoria en cuanto las 8 monedas estén en verde (punto 4). Ese cambio va en su propia PR, con su acta.»
- Motivo: hoy, obligatoria, bloquearía todas las PR por los rojos del CAD, el JPY y el AUD.

## Qué cambia
- `git merge origin/main` (c201745b1) en `t614u-refresh-dryrun`: commit de fusión 181dd71c9, sin conflictos. Sin rebase ni force-push.
- `.github/workflows/smoke-panel-check.yml`: el job `refresh-dryrun` (matriz de 8 monedas, sin fail-fast) lleva
  `continue-on-error: true` **a nivel de job** (commit fa0a7817c). Sigue corriendo en cada PR a main y escribe en
  `$GITHUB_STEP_SUMMARY` la tabla por moneda y barrera (✅/❌) y, en «Bloqueos», todas las líneas de error de cada barrera rota
  (`tools/t614u_refresh_dryrun.py`, función `report`). Un rojo de una moneda deja su job `refresh-dryrun (<ccy>)` en rojo (visible en la
  lista de checks), pero no tumba el run. El job `smoke` no cambia y sigue siendo bloqueante.
- YAML validado con `python yaml.safe_load` (todos los workflows) y `actionlint` 1.7.7: sin errores.
- `ingest/tests_t614u_refresh_dryrun.py`: es el test nuevo de esta misma PR (no está en main). Se adapta para exigir
  `continue-on-error: true` en `refresh-dryrun` y que `smoke` no lo lleve. Ningún test existente en main ni ningún golden modificado.
  10/10 OK.

## Cuándo pasa a obligatoria
En su propia PR, con su acta, quitando `continue-on-error: true`, cuando las 8 monedas estén en verde en la prueba en seco
(cola t627u, punto 5: después de arreglar el AUD, el CAD (#56) y el JPY («Unexplained residual»)).

## Rojos actuales de la prueba en seco por moneda (sobre la rama con main c201745b1)
Prueba en seco local en la box (sin red, `unshare -rn`, con navegador), 10-dic-2026 ~00:15 WAT:
- USD ✅ · EUR ✅ · GBP ✅ · NZD ✅ · CHF ✅ (ingest.run rc 2 = errores de fuente, esperado sin red).
- CAD ❌: `tests_t548u_en` y `t563u_refresh_gate --run-tests`: «FAIL 19 campos *_es dependientes del dato ausentes, vacíos o fuera del
  vocabulario» (p. ej. `data/cad/fiscal.json/derived/boc_holdings_bonds_total/level_es`, `boc_share_bonds/level_es`, …).
- JPY ❌: `t563u_refresh_gate --run-tests › tests_jpy_t581u_panel`: «AssertionError: 'Unexplained residual' not found in …».
- AUD ❌: `tests_v04 --ccy activation`: «FAIL aud central_bank: no hist_dir → skipped with a note»; `tests_t548u_en` y la barrera t563u:
  nota «vote gate t514u: sf_repos_margin sin dato nuevo» sin inglés y 5 campos `*_es` dependientes ausentes.

## Reglas
Sin `[skip netlify]`, sin secretos, sin IP, sin datos CME/ICE. Ningún lanzamiento manual. No se toca nada del NZD ni los clones del VPS.

## CI de la #58 en modo informativo — run 48429020316 (head 35c3bb145)
- `refresh-dryrun`: USD ✅ · EUR ✅ · GBP ✅ · NZD ✅ · CHF ✅ · CAD ❌ · JPY ❌ · AUD ❌.
  - CAD: `tests_t548u_en` / t563u: «19 campos *_es dependientes del dato ausentes…».
  - JPY: `t563u › tests_jpy_t581u_panel`: «'Unexplained residual' not found».
  - AUD: `tests_v04 --ccy activation`: «FAIL aud central_bank: no hist_dir → skipped with a note»; `tests_t548u_en` / t563u: nota del vote_gate
    «sf_repos_margin sin dato nuevo» sin inglés y 5 `*_es` dependientes.
- `smoke`: rojo solo por `CHECK tests_nzd_t557u 1` (102 CHECK), el rojo conocido de main (B2 del NZD).
- Los rojos de `refresh-dryrun` quedan visibles en su job pero no bloquean (continue-on-error a nivel de job). La conclusión del run es
  failure solo por el job `smoke` (tests_nzd_t557u). main no tiene protección de rama ni checks obligatorios (`protected: false`).
