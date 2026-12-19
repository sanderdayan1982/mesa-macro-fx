# ACTA AGENTE 2026-12-18

## Diagnóstico
- `refresh-usd` runs 50380522552 (2026-12-18T20:21:54Z) y 50381386887 (2026-12-18T20:26:37Z): barrera previa `tests_v04 --ccy activation` rc=1. Única línea: `FAIL cad fiscal: a v0.3 state is not carried into the v0.4 hysteresis (first v0.4 run starts from NEUTRAL); the shadow continues it`. El mismo fallo ya está en `logs/usd/prebarrier_incident.json` desde 2026-12-11.
- El test está en `ingest/tests_v04.py` (`main_activation`). Fabrica un `prev` v0.3 sin etiqueta `engine` con `recent = [[d0, 1e6]]` y `d0 = min(as_of v0.4, as_of sombra v0.3) − 1 día`. Exige (1) que el estado v0.4 arranque solo con el print actual y (2) que `1e6` siga en `v03_shadow.state.recent`.
- Reproducción local 2026-12-18 sobre `data/cad`: v0.4 fiscal `as_of=2026-12-09`, score `-0.3502`, régimen NEUTRAL; sombra v0.3 `as_of=2026-12-16`. El test pone `d0=2026-12-08`. Tras `classify_regime`, el estado v0.4 queda `[('2026-12-09', -0.3502)]` (correcto: no arrastra el 1e6) y la sombra queda `[('2026-12-16', -0.0115)]` sin `1e6`.
- Causa: `config/cad.json` `regime.dual.persistence.entry_days = 7`. `engine.block_regime_step` descarta prints con `d < as_of − entry_days`. Para la sombra, `as_of=2026-12-16` → ventana desde `2026-12-09`; `2026-12-08` queda fuera. El motor hace lo que dice `ingest/engine.py` (`_blk_v04`: si `prev_state.engine != "0.4"`, el estado v0.4 empieza vacío y la sombra sigue el `prev` v0.3). No es un fallo de migración de histéresis.
- El hueco de 7 días es el desfase normal CAD: el print v0.4 `govt_delta` toma `central_bank.government_account` (Valet V36628, semanal B2); la sombra v0.3 toma el `as_of` fiscal, que puede ir por delante con series diarias/otras semanales. El 2026-12-11 el mismo test falló con v0.4 `2026-12-02` y sombra `2026-12-09` (`data/cad/regime.json` en `e19311dad`).
- Fuente primaria, 2026-12-18: https://www.bankofcanada.ca/valet/observations/V36628/json?recent=4 publica 2026-12-09 = 23 987 y 2026-12-16 = 23 397; V36636 2026-12-09 = 85 952 y 2026-12-16 = 81 234. `data/cad/central_bank.json` y `history/cad/V36628.csv` siguen en 2026-12-09 = 23 987 / 85 952, coherentes con el último B2 archivado. El JSON fiscal CAD tiene `as_of=2026-12-16`. El arreglo de esta acta no toca datos ni fuentes.

## Propuesta
- No cambiar metodología (cortes, persistencia, arranque v0.4 desde NEUTRAL, ni el descarte de prints fuera de `entry_days`).
- Ajustar solo el fixture del test: un centinela el día anterior a cada `as_of`, para que cada motor lo vea dentro de su ventana de 7 días. Si las dos fechas coinciden, se mantiene el `1e6` único.

## Cambio
- `ingest/tests_v04.py`: el `prev` v0.3 lleva `[as_of v0.4 − 1, 1e6]` y, si el `as_of` de la sombra es otro, también `[as_of sombra − 1, 2e6]`. La aserción de la sombra busca el centinela de su propia ventana. El motor no se modifica.

## Comprobaciones (2026-12-18)
- `python -m ingest.tests_v04` → 0 fallos.
- `python -m ingest.tests_v04 --ccy activation` → 0 fallos (en `main` fallaba solo `cad fiscal: a v0.3 state…`).
- `ingest.validate --ccy cad|usd`, `tools/t563u_refresh_gate.py --ccy cad|usd --no-log`, `tests_t608u_barrera` → PASS.
- `bash tools/smoke.sh`: `tests_v04_activation` pasa de 1 a 0; ninguna otra comprobación empeora respecto a `main`. Siguen en rojo, igual que en `main` y ajenas a este lote: paneles sin Playwright en este entorno, `tests_cad_deposits_government_next_pub`, `tests_t595u_cad_fiscal_split` y varios tests GBP/AUD/identity.

## No tocado
- `ingest/engine.py`, `config/*.json`, umbrales, votos, regímenes, series de voto.
- JSON de `data/`, `history/`, `logs/` (salen de los workflows `refresh-*`).
