# ACTA AUD · arreglos técnicos 2026-12-22

## Diagnóstico
- `data/aud/central_bank.json` (generated_at 2026-12-22T02:30:40+00:00) publica `series.sf_repos_margin` con `value: 0.0`, `status: fresh`, `date: 2026-12-21`, `prev_date: 2026-08-13`. `history/aud/AORRLFPR.csv` termina en `2026-08-13,1.0`. `ingest/blocks_aud.py` (`zero_if_empty`) convertía la celda A3 vacía en 0 porque `sf_repos_margin` no tenía `blank_policy: no_data` (sí lo tiene `sf_repos_surplus_rate`).
- `data/aud/agent.json` boletín: «emisión neta de bonos AGS y Treasury Notes en 5 sesiones: sin dato» / «no data». `ingest/liquidity_reporter.py` leía `derived.net_issuance_5d`; `data/aud/fiscal.json` publica `derived.net_issuance_private_5d` = 6054.77 (2026-12-22).
- `data/aud/banking.json` tiene `as_of` 2026-12-21 y `generated_at` congelado en `2026-12-03T01:51:54+00:00`. `ingest/blocks_aud_t526u.banking` copiaba el bloque anterior con `out = dict(bk or {})` y no renovaba `generated_at`.

## Fuente primaria (2026-12-22)
- RBA A3: https://www.rba.gov.au/statistics/tables/csv/a3-es-balances-and-repo-agreements.csv — Publication date 22-Dec-2026. Columna `AORRLFPR` («SF Repos at Margin», $m). Último valor no vacío: 13-Aug-2026 = 1. Filas 16-Dec-2026 a 21-Dec-2026: AESAT informado (21-Dec-2026 = 168140), `AORRLFPR` vacío. El RBA no publica 0 en esa columna.

## Cambio
- `config/aud.json`: `sf_repos_margin.blank_policy = no_data`. `omo_repos_absorb` sin cambio.
- `ingest/blocks_aud.py`: la misma rama t541u trata el blanco como sin dato; `build_central_bank` no falla si `sf_repos_margin` falta o su `value` es `None`.
- `ingest/liquidity_reporter.py`: AUD lee `net_issuance_5d` y, si falta, `net_issuance_private_5d` (ES y EN).
- `ingest/blocks_aud_t526u.py`: `banking` escribe `generated_at` con `now_iso()`.
- Tests: `ingest/tests_aud_tech_fixes.py`; `tests_aud_t541u_open_repo` deja de exigir 0 FRESCA en el margen vacío. Golden t548u: solo `aud/liquidity_bulletin.json`.
- Sin umbrales, pesos, cortes ni reglas de voto. No se editan `data/`, `history/` ni `logs/`. El JSON publicado cambia en el siguiente `refresh-aud`.

## Nota de publicación
- `central_bank.sf_repos_margin` sigue en `publish_rule.vote_inputs`. Cuando el refresco lo retenga por celda vacía, la compuerta t514u sacará la capa BC del voto hasta que A3 vuelva a informar un uso. Eso no se altera aquí: quitar la serie del voto sería metodología.

## Comprobaciones (2026-12-22, Python 3.11.18)
- `ingest.tests_aud_tech_fixes`: 0 fallos. `ingest.tests_aud_t541u_open_repo`: 0. `ingest.tests_t548u_identity`: 42 salidas OK (solo cambia `aud/liquidity_bulletin.json` del fixture congelado: «sin dato» → A$−4,92 mm).
- `bash tools/smoke.sh`: 122 CHECK, todos en 0.
