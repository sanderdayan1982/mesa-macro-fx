# ACTA · honestidad de datos y lógica · 2026-12-22

## Diagnóstico
- GBP `data/gbp/fiscal.json` (generated_at 2026-12-22T10:31:31Z): `derived.net_treasury_financing_weekly.coverage.settlement_reports_through` = 2026-12-11, `partial_week` true, `net_financing_cash` null en la semana al 2026-12-16. `ingest/fiscal_gbp.py` `build_weekly` hacía `settled_through = min(last, latest_bill_settlement, latest_gilt_settlement)`. D2.1E solo avanza con liquidación de subasta de gilt; la última de 2026 liquidó el 2026-12-11. D1A cubre hasta 2026-12-21 (`gross_marketable_debt.date`). `data/gbp/quality.json` retiene `dmo_gilt_auction` stale con último dato 2026-12-10: la regla genérica de edad (evento, periodo 7 d) no conoce la pausa oficial.
- EUR `data/eur/regime.json`: `regimes.fiscal.regime` = INJECTION y `label` = NEUTRAL / `traffic_light` YELLOW. `ingest/engine.py` `_blk_v04` copiaba `label` y `traffic_light` de la sombra v0.3.
- AUD `data/aud/agent.json` F5: «el Tesoro está neutro y el BC inyecta: la inyección viene del BC». Régimen BC INJECTION as-of 2026-12-21; Tesoro NEUTRAL as-of 2026-12-16. `net_issuance_private_5d` = 6054.77 (2026-12-22, − = drena → inyección). `omo_net_5d` = 2640.0 (2026-12-16). ES = 168140 (2026-12-21).
- CAD `data/cad/fiscal.json`: `series.rg_closing_balance` status/calendar_status `reference`, fecha 2026-12-01. `derived.fiscal_flow_ex_financing_daily` misma fecha y valor derivado, pero `status` `fresh` porque `ingest/run.py` `_cad_fiscal_residual` forzaba `status="fresh"`.
- JPY `data/jpy/central_bank.json` `boj_jgb_runoff_daily`: valor = compras − amortizaciones (`qt_jpy.build_rows`, `round(p - r, 1)`), `sign_note` ya dice «purchases − BoJ-held redemptions», pero `label_en` / `desglose.py` invertían el texto a «redemptions − purchases».
- NZD `data/nzd/calendar.json` (generated_at 2026-12-22T11:00:24Z): emite subasta NZDM de bonos el 2026-12-24 y de letras el 2026-12-29. `_calendar_nzd` sintetiza el próximo martes/jueves.

## Fuente primaria (consultada 2026-12-22)
- UK DMO Press Notice 30-Nov-2026: https://www.dmo.gov.uk/media/fw0psaes/pr301126.pdf — próxima subasta de gilt Thursday 7 January 2027 (5¼% Treasury Gilt 2041). Remit revisado 28-Oct-2026 Annex B: última subasta 2026 Thursday 10-Dec-26 (4⅝% Treasury Gilt 2030). Copia D2.1A en `history/gbp/dmo_gilt_auctions_D21A.csv`: última fila 2026-12-10, cash 5895.08.
- UK DMO D1A archivo `history/gbp/dmo_gilts_in_issue.csv`: última fecha 2026-12-21.
- NZDM bonos diciembre 2026: https://debtmanagement.treasury.govt.nz/investor-resources/new-zealand-government-bond-tender-schedule-december-2026 — tenders 1020 (03-Dec-26) y 1021 (10-Dec-26).
- NZDM bonos enero 2027: https://debtmanagement.treasury.govt.nz/investor-resources/new-zealand-government-bond-tender-schedule-january-2027 — 1022 (21-Jan-27) y 1023 (28-Jan-27).
- NZDM letras: https://debtmanagement.treasury.govt.nz/government-securities/treasury-bills — próximas 1901 (19 Jan 2027) y 1902 (26 Jan 2027); últimas 2026: 1900 (8 Dec 2026) y 1899 (1 Dec 2026).
- Festivos NZ: https://www.employment.govt.nz/leave-and-holidays/public-holidays/public-holidays-and-anniversary-dates y https://www.govt.nz/browse/work-and-tax/public-holidays-and-work/dates-for-public-holidays-and-anniversary-days/ — 2026-12-25, 2026-12-28, 2027-01-01, 2027-01-04. Ya estaban en `config/nzd.json`.
- PSPC RG: el JSON CAD publicado fecha `rg_closing_balance` 2026-12-01 con calendario `pspc_sqt_dcb` (publicación mensual ~día 4).

## Cambio
- GBP (`fiscal_gbp.py`, `dmo_auctions_gbp.py`, `config/gbp.json`): el arreglo de semana sin subasta y de pausa DMO ya está en `main` desde el lote 1 (`42c7833e7`, 26-dic-2026). Esta rama no lo vuelve a tocar.
- `ingest/engine.py` `_blk_v04`: el arreglo de `label`/`traffic_light` del 22-dic no se reaplica. El lote 1 del 26-dic-2026 (orden de Sander) fija el contrato de lectura: el estado oficial es `confirmed`/`regime` con `canonical_traffic_light`; `label` y `traffic_light` siguen siendo la heurística instantánea del bloque. El test EUR comprueba ese contrato.
- `ingest/narrative.py` F5: si el Tesoro vota NEUTRAL y el BC INJECTION (o DRAIN con emisión que domina / as-of fiscal atrasado ≥ 2 días), el texto nombra los votos, el as-of fiscal y la emisión neta a 5 sesiones; no atribuye el movimiento solo al BC.
- `ingest/run.py`: el residual diario CAD hereda status y calendario de `rg_closing_balance`.
- `ingest/qt_jpy.py`, `ingest/desglose.py`, `ingest/tests_jpy_t590u_qt.py`: rótulos «purchases − redemptions» / «compras − amortizaciones». El número no se invierte.
- `config/nzd.json` + `_calendar_nzd`: fechas oficiales NZDM, blackout 2026-12-11…2027-01-18, OMO del RBNZ separado de la subasta de bonos. No se sintetiza subasta NZDM en festivo ni blackout.
- Tests: `ingest/tests_currency_honesty_20261222.py`.
- Golden t548u py311/py313: solo cambia `jpy/liquidity_bulletin.json` por el rótulo JPY del desglose. PR #92 también regenera ese gzip (solo `aud/liquidity_bulletin.json`); el orden de fusión exigirá regenerar el golden otra vez.
- Sin umbrales, pesos, cortes ni reglas de voto. No se editan `data/`, `history/` ni `logs/`. Tampoco los demás ficheros de la PR #92.

## Rebase 2026-12-29
- `main` avanzó (lote 1 y lote 2, 26-dic-2026). Conflicto solo en `ingest/engine.py`: se conserva el contrato del lote 1 y el calendario NZD de esta rama.
- Los arreglos GBP ya estaban en `main`. Quedan F5 AUD, residual CAD, rótulos JPY y calendario NZD.

## Comprobaciones
- 2026-12-22, Python 3.11.18: smoke 122 CHECK en 0 sobre la base de entonces.
- 2026-12-29: tests de honestidad, identidad t548u, NZD y JPY en 0 tras el rebase. Smoke completo se vuelve a correr antes del push.
