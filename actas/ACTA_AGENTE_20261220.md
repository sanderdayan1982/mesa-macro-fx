# ACTA AGENTE 2026-12-20

## Diagnóstico
- PR #89 ya corregía `tests_v04 --ccy activation` (centinela de histéresis CAD). Tras fusionar `main` (hasta `9fc6ed2b7`, 2026-12-19), seguían en rojo el smoke y los refrescos en seco de CAD, AUD y JPY.
- CAD, refresco en seco 2026-12-20: `ingest.run` sin red no leía `history/cad/boc_holdings.csv` ni `history/cad/goc_outstanding.csv` cuando fallaba la página del BoC, y desaparecían las series netas (`boc_share_bonds` y compañeras). Además `publish_clean` pone `rates.signals.label = SIN DATO NUEVO` cuando un input de voto no está al día (aquí `bond_2y`, `bond_10y`, `curve_10y_2y_bps`, último dato 2026-12-16, esperados el 2026-12-18) y el anotador no escribía `label_es`. La alerta de la curva retenida sale de la lista, así que el índice `alerts[4]` del fixture deja de existir. El refresco real `refresh-cad` 50420925737 (2026-12-19T00:53Z) quedó retenido por `tests_t548u_en` con esas mismas rutas.
- AUD, refresco en seco: la nota `vote gate t514u: sf_repos_margin sin dato nuevo` no tenía inglés. `sf_repos_margin` sigue en blanco («sin dato»); no se rellena. Con la capa sin print, `regime.central_bank.label` y `v03_shadow.raw_regime` quedan `null`, y el fixture exigía sus `*_es`.
- JPY, refresco en seco con navegador: fallaban las descargas del calendario MoF y el corte `mof_data_cut` retrocedía al 2026-11-30 aunque `history/jpy/_auction_calendar.json` ya trae las liquidaciones hasta el 2026-12-18. La tarjeta semanal quedaba retenida y el panel no pintaba «Unexplained residual».
- Smoke sobre el dato publicado: fechas fijas ya superadas (depósitos C2, semana fiscal CAD, desglose GBP, archivo ILTR) y la hipoteca NZD retenida con el swap 2A.

## Fuente primaria (2026-12-20)
- Bank of Canada, C2 month-end: https://www.bankofcanada.ca/rates/banking-and-financial-statistics/chartered-bank-selected-liabilities-month-end-formerly-c2/ — V41552773, octubre 2026 = 3 234 987 millones. `history/cad/V41552773.csv` coincide (alta en el refresco semanal 2026-12-18). Próxima publicación según el calendario del repo (fin del mes siguiente + 8 semanas): 2027-01-25.
- Bank of Canada, resultados de subasta en `history/cad/groups/AUC_BOND_RESULTS.csv`: 2026-12-02, ISIN CA135087V434, 5 000 millones, emisión 2026-12-03. La semana 1–7 dic de principal neto pasa de 6 821,795 a 11 321,795; el 1-dic sigue en 10 161,795.
- RBNZ B2: https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates/wholesale-interest-rates — publicado 18-dic-2026, próxima publicación 21-dic-2026, última fila 17-dic-2026. La hipoteca aproximada NZD está retenida con el swap 2A; no se inventa un dato nuevo.

## Cambio
- `ingest/run.py`: si falla la descarga de tenencias BoC / GOC outstanding, se usa el último archivo guardado y se deja el error en la lista. Si el calendario MoF no se descarga y el archivo guardado ya cubre ese mes, el corte no retrocede.
- `ingest/narrative.py`: `SIN DATO NUEVO` → `SIN DATO NUEVO` / `NO NEW DATA`.
- `ingest/texts_en.py`: inglés de la nota de la compuerta de voto y de la etiqueta DMO D1A de cupones.
- Tests: las rutas `*_es` pueden faltar si la alerta se retiró con una serie retenida o si el código gemelo es `null`; los tests de dato vivo leen la última observación oficial, la identidad del desglose y el archivo ILTR actual. Sin cambios de umbrales, votos ni fórmulas.

## Comprobaciones (2026-12-20)
- `bash tools/smoke.sh` en Python 3.12: todas las comprobaciones en 0 salvo `tests_t548u_identity` (no hay golden de 3.12). La misma prueba con Python 3.11.14 → `t548u identidad byte a byte: 42 salidas · OK`. El CI usa 3.11.
- Refresco en seco con navegador: USD, EUR, GBP, JPY, AUD, NZD, CAD, CHF → PASS.
- No se tocan `config/*.json` de metodología, ni se rellenan series en blanco (`sf_repos_margin`, `pooled_collateral_ops_daily`, `call_3m`, `clf_loans_daily`).
