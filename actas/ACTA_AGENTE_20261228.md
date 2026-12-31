# ACTA AGENTE 2026-12-28

## Diagnóstico
- `data/aud/central_bank.json` (refresh AUD 2026-12-28T10:14Z) publica `series.sf_repos_margin` (`AORRLFPR`) = `0.0`, `status: fresh`, `level: SAFE`, `date: 2026-12-23`, `prev_value: 1.0`, `prev_date: 2026-08-13`. `history/aud/AORRLFPR.csv` termina en `2026-08-13,1.0`. `ingest/blocks_aud.py` (`_entries`, `zero_if_empty`) escribía `0.0` cuando la celda A3 del último día AESAT estaba vacía.
- `data/aud/fiscal.json` publica `derived.tb_wa_yield` = `2.3192` el `2026-12-10` (`prev_value: 4.4156`, `prev_date: 2026-12-09`, `latest_outlier: true`). En la historia de 24 puntos, `2026-10-08` = 2.6065, `2026-10-22` = 2.8373, `2026-11-12` = 2.9752, `2026-11-26` = 2.0335 y `2026-12-10` = 2.3192. `ingest/ops_aud.py` `issuance_flows` metía en `tb_yield` todo `kind != "tn"`, incluidos los TIB; `tb_tail_bp` ya filtraba `kind == "tb"`.

## Fuente primaria (consultada 2026-12-28)
- RBA A3 CSV: https://www.rba.gov.au/statistics/tables/csv/a3-es-balances-and-repo-agreements.csv — Publication date 24-Dec-2026. Columna `AORRLFPR` («SF Repos at Margin», $m). Último valor no vacío: 13-Aug-2026 = 1. El 23-Dec-2026 AESAT = 170510 y `AORRLFPR` vacío. El RBA no publica 0 en esa columna (43 observaciones no vacías, ningún 0).
- RBA A3 XLSX notas: https://www.rba.gov.au/statistics/tables/xls/a03.xlsx — «SF Repos at Margin» «is published with a three-calendar-month publication lag: the series is updated on the last business day of each calendar month to cover the period up until the last business day of the calendar month three months earlier.»
- AOFM Data Hub: https://www.aofm.gov.au/data-hub — `treasury bonds - issuance.xlsx` (URL resuelta https://www.aofm.gov.au/sites/default/files/2025-06-20/treasury%20bonds%20-%20issuance.xlsx, 301 681 bytes, SHA-256 `47dd72a46683e3ee…`, idéntico a `history/aud/aofm_tb_issuance.xlsx`): último tender `TB1736`, Date Held 2026-12-09, ISIN AU0000013740, cupón 2.5 %, Weighted Average Issue Yield 4.4155625.
- AOFM `Treasury Indexed Bonds - Issuance_0.xlsx` (URL resuelta https://www.aofm.gov.au/sites/default/files/2025-07-10/Treasury%20Indexed%20Bonds%20-%20Issuance_0.xlsx, 49 990 bytes, SHA-256 `444b144a4cb39299…`, idéntico a `history/aud/aofm_tib_issuance.xlsx`): `TIB314`, Date Held 2026-12-10, ISIN AU0000171134, cupón 0.25 %, Weighted Average Issue Yield 2.31915. Los otros cuatro puntos TIB mezclados: TIB310 2026-10-08 = 2.6065; TIB311 2026-10-22 = 2.837333…; TIB312 2026-11-12 = 2.975175; TIB313 2026-11-26 = 2.03345.

## Propuesta
- Celda vacía de `AORRLFPR` → sin dato (`null`), misma rama t541u que `sf_repos_surplus_rate`. `omo_repos_absorb` no cambia.
- `tb_wa_yield` solo con `kind == "tb"`.

## Cambio
- `ingest/blocks_aud.py`: `sf_repos_margin` con celda A3 vacía queda `value: null`, `status: unavailable`, causa t541u (último dato y serie). No se escribe `0.0`.
- `ingest/ops_aud.py`: `tb_wa_yield` solo admite rendimientos `kind == "tb"`.
- Tests: `ingest/tests_aud_t541u_open_repo.py` deja de exigir 0 FRESCA en el margen vacío; `ingest/tests_aud_false_data_20261228.py` cubre celda vacía → null, uso publicado el último día A3, exclusión TIB sintética y exclusión TIB314 / fechas TIB en los XLSX AOFM del historial.
- Sin umbrales, pesos, cortes, reglas de voto ni `config/aud.json`. `omo_repos_absorb` sigue en `zero_if_empty`. No se editan `data/`, `history/` ni `logs/`. El JSON publicado cambia en el siguiente `refresh-aud`.
- `central_bank.sf_repos_margin` sigue en `publish_rule.vote_inputs`. En el próximo refresco, si A3 sigue con la celda vacía, la serie queda retenida y la compuerta t514u saca la capa BC del voto hasta que A3 publique un dato. Quitar la serie del voto sería metodología.

## Comprobaciones (2026-12-28, Python 3.11.18)
- `ingest.tests_aud_t541u_open_repo`: 0 fallos. `ingest.tests_aud_false_data_20261228`: 0 fallos. El resto de `ingest/tests_aud_*.py`: 0.
- `bash tools/smoke.sh`: 126 CHECK, todos en 0. Ninguna comprobación empeora respecto a `main`.
- `tests_v04 --ccy aud` sigue con 4 fallos de fixture fechada (OMO 2026-09-16, corte OMO, face value 2026-08-31, cupones 2026-09-21), iguales en `main` y ajenos a este cambio. El smoke corre `ingest.tests_v04` y `tests_v04 --ccy activation`, ambos en 0.
