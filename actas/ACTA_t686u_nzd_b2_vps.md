# ACTA t686u · NZD B2 desde el fichero del VPS (regla t628u)

13-dic-2026 (WAT). Rama `t686u-nzd-b2-pipeline`. Órdenes: t628u (10-dic), t677u punto 4, t683u, t686u (13-dic): «implementa la regla t628u en mesa-macro-fx».

## Diagnóstico
- 12 series NZD retenidas (stale, último dato 2026-12-04): bank_bill_30d/60d/90d, nzgb_1y/2y/5y/10y, swap_1y/2y/10y, swap_2_10_spread_bps, mortgage_2y_approx.
- Causa: el runner de GitHub no obtiene el XLSX B2 de la RBNZ (302 a backup.rbnz.govt.nz y 403; también 403 desde la box). La regla t628u no estaba implementada.

## Arreglo
- `ingest/nzd_b2_pipeline.py` (nuevo) y `_nzd_b2_from_pipeline` en `ingest/run.py` (solo NZD; modo fixtures sin cambios).
- Fuente principal: g8-macro-pipeline/data/ por GitHub raw. Los ficheros son NZD_BILL_30D/60D/90D, NZD_BOND_1Y/2Y/5Y/10Y y NZD_CASH_ON (solo filas oficiales; las PROXY nunca entran). Se mapean a las mismas claves B2 por Series Id.
- Controles:
  - columnas exactas;
  - fechas ISO y valores numéricos («-» = sin dato, nunca 0);
  - frescura por calendario: último dato ≥ 3.er día hábil anterior a la fecha de Auckland;
  - regresión t611u: append_history_csv → guard_series, sin cambios.
- Si un control falla: `::error::` + error en quality.json. Después:
  - se prueba la RBNZ directa (respaldo);
  - si tampoco hay B2, las series se mantienen con el último dato oficial (held_source_regression, kind «disappeared», incidencia en /mesa/ STATUS).
  - Nunca se sigue sin B2 en silencio.
- Respaldo comparado: si la RBNZ directa responde, se compara en las fechas comunes. Una diferencia genera aviso y error, y manda el VPS.
- Swaps: el VPS no publica INM.DS01/DS02/DS10/DS61. Esas 4 series y mortgage_2y_approx (usa DS02) quedan mantenidas con su último dato oficial e incidencia (t614u) hasta que el VPS las publique. Si aparecen NZD_SWAP_*.csv se leen sin tocar el código. No se tocan los clones del VPS.
- Sin cambio de metodología: mismas claves, mismos cálculos, mismos votos.

## Verificación
- Ejecución local no fixtures (lane daily, 13-dic): bank_bill_30d fresh 2026-12-10 (3,17), nzgb_10y fresh 2026-12-10 (4,66), overnight_interbank fresh 2026-12-09. swap_2y queda held_source_regression 2026-12-04, con incidencias para DS01/DS02/DS10/DS61.
- Test `tests_t686u_nzd_b2_pipeline` (7 casos, fixtures en ingest/fixtures/t686u_nzd_b2/, copia de los CSV del VPS del 13-dic).
