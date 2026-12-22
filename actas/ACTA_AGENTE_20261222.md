# ACTA AGENTE 2026-12-22

## Diagnóstico
- `data/eur/rates.json` (generado 2026-12-21T20:59:33Z, as_of 2026-12-21) publica `series.dfr` = 2,75 con fecha 2026-12-23 y `age_days` −2; `mro_rate` = 2,90 y `mlf_rate` = 3,15 con la misma fecha. `data/eur/quality.json` da `rates.dfr` / `mro_rate` / `mlf_rate` `last_valid_date` 2026-12-23 y `age_days` −2.
- El historial `history/eur/FM.B.U2.EUR.4F.KR.{DFR,MRR_FR,MLFR}.LEV.csv` ya contiene la fila 2026-12-23 (2,75 / 2,90 / 3,15). `ingest/blocks_eur.py` `_entries` toma `S.last(ser)` sin recortar fechas posteriores a la ejecución; `build_rates` copia esa fecha a `effective_since`.
- Otras divisas: en los JSON publicados, las únicas series de observación con fecha futura o `age_days` negativo son esos tres tipos BCE. Fechas futuras en AUD `unwinds_vs_implied_pct`, JPY `boj_share_by_maturity` y NZD `tender_schedule_weekly` son calendarios de eventos y no se tocan. Tipos oficiales de USD, GBP, JPY, CAD, AUD, NZD y CHF tienen fecha ≤ 2026-12-22.

## Fuente primaria (consultada 2026-12-22)
- Serie de cambios DFR: https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.DFR.LEV?format=csvdata&lastNObservations=4 → 2026-09-16 = 2,50; 2026-12-23 = 2,75.
- Serie diaria DFR: https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV?format=csvdata&lastNObservations=4 → 2026-12-22 = 2,50.
- MRO cambios: https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.MRR_FR.LEV?format=csvdata&lastNObservations=4 → 2026-09-16 = 2,65; 2026-12-23 = 2,90. Diaria 2026-12-22 = 2,65.
- MLF cambios: https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.MLFR.LEV?format=csvdata&lastNObservations=3 → 2026-09-16 = 2,90; 2026-12-23 = 3,15. Diaria 2026-12-22 = 2,90.
- Tabla oficial: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html — «Date (with effect from)»: 16 Sep 2026 DFR 2,50 / MRO 2,65 / MLF 2,90; 23 Dec 2026 DFR 2,75 / MRO 2,90 / MLF 3,15.
- Valor vigente el 22-dic-2026: DFR 2,50, MRO 2,65, MLF 2,90.

## Cambio
- `ingest/blocks_eur.py`: las series con calendario `ecb_step` publican value/date/prev/sparkline/quality con la última observación de fecha ≤ la de ejecución. El escalón anunciado queda en `next_effective_date` / `next_value`. Los spreads (€STR − DFR, etc.) siguen usando la serie completa y emparejan por fecha.
- Test: `ingest/tests_eur_ecb_step_in_force.py` (secuencia 2026-09-16 = 2,50 y 2026-12-23 = 2,75: 2,50 el 22-dic y 2,75 el 23-dic; `age_days` ≥ 0).
- Sin cambio de metodología, umbrales, votos ni fórmulas. No se editan `data/`, `history/` ni `logs/`.

## Comprobaciones (2026-12-22, Python 3.11.14)
- Test nuevo: falla en el código previo (`_entries` publicaba DFR 2,75 / 2026-12-23 / age_days −1 el 22-dic) y pasa tras el recorte.
- `bash tools/smoke.sh`: 121 CHECK; 119 en 0. Rojos `tests_gbp_t605u` y `tests_gbp_t606u` (faltan `fiscal_flow_ex_financing_weekly` y `exchequer_residual_provisional` en el JSON GBP publicado): iguales en `main`, ajenos a este cambio. `tests_eur_ecb_step_in_force` y `tests_t689u_eur_ecb_step_wfs71` en 0. `tests_t548u_identity` en 0.
- El JSON publicado de EUR no se reescribe a mano: el recorte entra en el siguiente `refresh-eur`.

## Seguimiento · tests GBP t605u / t606u (misma PR, commit aparte)
- CI de la #91: `smoke` rojo solo por `tests_gbp_t605u` y `tests_gbp_t606u`, igual que en `main`.
- `data/gbp/quality.json` (2026-12-21T19:54:42Z): `fiscal_flow_ex_financing_weekly` está en `withheld`, status stale, fecha 2026-12-09, causa «la fuente no ha publicado según su calendario real (último dato 2026-12-09, próxima publicación esperada 2026-12-17)». El residuo semanal publicado va al 2026-12-16; la financiación neta, al 2026-12-09 (REFERENCIA). La pieza 1 se fecha en la última semana común y la regla t514u la retiene. No se toca `data/` ni el motor.
- Los tests de fixture fija siguen enteros. Sobre el JSON publicado, la ausencia solo se acepta si `quality.withheld` declara la serie con causa y fecha; si falta sin esa declaración, el test falla. Casos añadidos para serie presente, retenida declarada y ausencia no declarada.
- `exchequer_residual_provisional` tampoco está en el JSON publicado: `provisional_card` exige pieza 1 de la misma semana que el residuo oficial (2026-12-16) y no imputa (`test_no_piece_1_no_estimate`). Decisión del propietario: los dos tests que leen esa tarjeta aceptan su ausencia solo si la pieza 1 está en `quality.withheld` con causa y fecha, y esa fecha es anterior a la del residuo oficial. Ausencia sin retención, o con pieza 1 de la misma semana, sigue siendo fallo. Las aserciones de la tarjeta quedan cubiertas con fixture fija.
