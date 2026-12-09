# ACTA t614u · punto 2 · JPY `foreign_jgb_flow_weekly` y series que desaparecen · 9-dic-2026

Órdenes: `actas/ORDEN_ENZO_t614u_salir_rojo_main.md` (t623u, punto 2) y `actas/ORDEN_ENZO_t614u_JPY_opcionA.md` (t624u, opción A), textos íntegros.

## Causa (con las líneas)
- Refresco run 48213589282 (`885a849ea`, 9-dic 03:33 WAT): `regime=NEUTRAL score=0.226 … errors=[]`, JPY source_health `fresh`, 16 de 16 series cargadas.
  No hubo fallo de descarga ni cambio de formato, y el MoF publicó con su calendario.
- `history/jpy/its_foreign_jgb_weekly.csv` no perdió filas: último dato 2026-11-28 (1.286). Calendario oficial (config `t581u.portfolio.release_calendar`):
  semana al 28-nov publicada el 3-dic 08:50 JST; semana al 5-dic el 10-dic 08:50 JST (00:50 WAT).
- La serie se juzgaba con la regla genérica de antigüedad (`quality.freshness`: semanal 7 d × 1,5 = 10,5 d). El 9-dic su edad pasó a 11 d → `stale` →
  `publish_clean.clean_block` (t514u) la sacó del JSON:

      quality.json withheld[4]: {"key": "foreign_jgb_flow_weekly", "status": "stale", "date": "2026-11-28", "next_publication": null,
        "cause": "la fuente no ha publicado según su calendario real (último dato 2026-11-28)"}
      fiscal.json: "sin_dato_nuevo": ["foreign_jgb_flow_weekly", …]
      tests_flows_jpy T-F10 → KeyError: 'foreign_jgb_flow_weekly'

- `portfolio_repatriation_4w` (la que vota, t584u), del mismo `week.csv`, ya usaba el calendario real y seguía FRESCA. `foreign_jgb_flow_weekly` es
  `display_only` («carry-unwind context»); la capa fiscal vota solo con `net_issuance_private_weekly`.
- Se repetía cada miércoles (hueco entre la publicación del jueves y los 10,5 d) y en el hueco de fiestas (semana al 26-dic → 7-ene).

## Arreglo (opción A, una PR)
1. `foreign_jgb_flow_weekly` usa el calendario real del MoF (`flows_jpy.apply_mof_calendar`, `mof_expected_week`): FRESCA mientras la última semana que
   tenemos es la última que el MoF ya publicó; retenida solo si falta una semana ya publicada. Se aplica a toda serie de `config` con `table: mof_its_weekly`
   y solo en ejecuciones en vivo (`build_fiscal(..., now)`; los replays de calibración no cambian). Ningún corte ni config tocados.
2. t611u extendida a series que DESAPARECEN (`source_regression.guard_missing`, común a las 8 monedas): una serie con filas en `history/` que la descarga no trae
   se publica con el último dato oficial y `held_source_regression` (estado «MANTENIDA (SERIE NO LLEGÓ)»), no se borra del JSON y abre la incidencia
   `quality.source_regressions` con `kind: "disappeared"` (se ve en /mesa/ STATUS). Se recupera sola en la primera descarga que la trae. Lo que sale por
   estar ATRASADO (la descarga lo trae) sigue la regla t514u sin cambios.
   Cableado: JPY, CSV semanal del MoF (cada descarga trae todas las semanas desde 2020, así que vacío = desaparecida), también si la descarga falla.
   Mecanismo disponible para las demás monedas; no se cablea sin decidir por proveedor (ver nota) porque en descargas incrementales («últimos N días»)
   una serie sin observaciones nuevas no es una serie desaparecida.
3. Tests nuevos (`ingest/tests_t614u_series_desaparecida.py`, 12 casos): desaparecida → retenida; semana del MoF al día → FRESCA; atrasada → sigue la t514u.
   Ningún test ni golden existente modificado.

## Voto
`foreign_jgb_flow_weekly` no vota (display_only). Voto fiscal del JPY: entradas `net_issuance_private_weekly`; régimen del JPY sin cambio por esta serie.
Si una serie que vota desapareciese, `publish_clean.vote_gate` (t514u) ya deja la capa sin voto mientras la entrada no esté FRESCA (`held_source_regression` no
lo es): traffic NONE, «SIN DATO NUEVO», el motor reparte el peso entre las demás capas. No se imputa nada.

## Revisión común: series semanales / de evento con regla genérica de antigüedad aunque la config tiene calendario oficial
Criterio: entradas publicadas en `data/<ccy>/*.json` con `frequency` weekly/event, sin marca de calendario (`calendar`, `next_publication`,
`calendar_inherited_from`) y fuera de `event_freshness`. Umbral genérico = `nominal_period_days[weekly]` × 1,5 (+ `lag_days` × 1,5). «Edad máx.» = edad justo antes de la
siguiente publicación. Solo se corrige JPY `foreign_jgb_flow_weekly`; el resto, para decidir.

| Moneda | Series | Regla actual | Calendario disponible en la config | Umbral / edad máx. |
|---|---|---|---|---|
| USD | bank_credit, loans_leases, ci_loans, deposits, borrowings (H.8) | genérica + `lag_days` 9 | `calendar.h8_release` (viernes 16:15 ET, miércoles) + `lag_note`; sin lista de fechas | 27 d / 15 d: bien |
| USD | bank_credit_wow_pct, loans_leases_wow_pct, ci_loans_wow_pct, deposits_wow_pct, borrowings_wow_pct (derivadas H.8) | genérica SIN `lag_days` | la de su origen (H.8) | **13,5 d / 15 d: hoy `stale` (edad 14) con el origen `fresh`** |
| USD | total_assets, treasury_securities, mbs, primary_credit, tga, reserves (H.4.1) + 6 derivadas (net_liquidity, net_liquidity_wow_pct, primary_credit_wow_pct, total_assets_wow, drains_total, total_assets_13w_change) | genérica (9 d) | `calendar.h41_release` (jueves 16:30 ET, miércoles); sin fechas | 13,5 d / 8 d: bien |
| EUR | mro_weekly, ltro_weekly, monpol_securities, other_securities, mpo_liabilities (ILM) + derivadas monpol_runoff_13w, monpol_wow, app_pepp_reconciliation | genérica (9 d) | `calendar.wfs_release` (martes 15:00 CET, posición del viernes), `app_release` | 13,5 d / 11 d: justo (2,5 d) |
| EUR | app_holdings_weekly, pepp_holdings_weekly, app_pepp_wfs71_reconciliation (hoy `unavailable`) | genérica (9 d) | `calendar.wfs_release`, `app_release` | 13,5 d / 11 d |
| EUR | govt_deposits, govt_debt_held, other_ea_liabilities + derivadas govt_deposits_wow, fiscal_impulse_4w, fiscal_impulse_13w, fiscal_impulse_v04_weekly, net_issuance_private_weekly | genérica (9 d) | `calendar.wfs_release` / ILM; para emisión, `sources.issuers_v04.DE.calendar` | 13,5 d / 11 d |
| EUR | de_supply_4w, de_bills_bid_to_cover, de_bonds_bid_to_cover (evento) | genérica de evento (400 d × 1,5 = 600 d: nunca retrasada) | `event_freshness` ya tiene `de_auction`/`de_settlement` para las hermanas (de_auction_*, coverage_DE, settled_DE), estas 3 no | 600 d: no detecta una subasta que falta |
| JPY | policy_rate, ioer, basic_loan_rate (central_bank y rates; evento) | genérica de evento (600 d) | `calendar.boj_mpm_2026` y `t581u.events.mpm.dates` (fechas) | 600 d: no detecta una reunión sin publicar |
| JPY | bid_to_cover_superlong, boj_share_by_maturity, auction_calendar (evento) | genérica de evento (600 d) | `event_freshness` tiene `superlong`/`30y`/`10y` para otras series de subasta; `sources.mof_auction_calendar` | 600 d |
| JPY | net_issuance_private_weekly, net_issuance_private_4w, net_issuance_private_13w (voto fiscal) | genérica (7 d, 10,5 d) | calendarios de emisión/liquidación (`event_freshness` issued_jgb, matured_*), `t581u` | 10,5 d: revisar antes de que alcance el voto |
| GBP | 28 series del informe semanal del BoE (reserves, notes_in_circulation, str_lending, ltr_lending, apf_loan, tfsme, sterling_bonds, iltr, ctrf, fx_*, apf_gilt_stock, apf_sales_weekly, policy_balance_sheet(+_wow_pct), net_liquidity_wow_pct, reserves_wow_pct, repo_*, qt_pace(+_weekly_raw), currency_drain, reserves_vs_pmrr_ceiling, exchequer_residual_weekly/4w, str/iltr_weekly_change, repo_apf_net_weekly) | genérica (7 d) | `calendar.weekly_report_release` (jueves, miércoles) y `t597u.weekly_report_clock` (ya usado en `calendar_gbp.weekly_report_lag` solo para `quality.weekly_report`) | 10,5 d / 8 d: justo (2,5 d) |
| GBP | net_treasury_financing_weekly (referencia), interest_on_reserves | genérica (7 d) | `calendar.weekly_report_release`, `t597u.reference_releases` | 10,5 d |
| AUD | unwinds_vs_implied_pct (derivada), tn_wa_yield (evento) | genérica | `calendars_t526u` ya mapea sus orígenes (`rba_weekly_wed_bd2`, etc.) pero estas no heredan (`calendar_inherited_from` ausente) | 10,5 d / 600 d |
| NZD | long_end_turnover_share (derivada, D9) | genérica (9 d) | `nzdm_tender_schedule` / D-tables sin calendario D9 propio | 13,5 d |
| CHF | sight_deposits_wow, sight_deposits_4w_change, sight_deposits_13w_change_pct (derivadas) | genérica (9 d) | `calendar.sight_deposits_release` (lunes 10:00 CET) + `t569u.release_timing.snbbipo` | 13,5 d / 10 d: bien |
| CAD | — | — | todas con calendario | — |

Resumen: de 252 entradas weekly/event publicadas, 92 usan hoy la regla genérica con algún calendario descrito en la config (GBP 30, USD 22, EUR 22, JPY 12, CHF 3, AUD 2, NZD 1; CAD 0 de 36). En el JPY, además, la corregida ahora (`foreign_jgb_flow_weekly`).
Con falsa retención hoy: las 5 derivadas wow_pct de USD banking (stale con el origen fresh). Con margen justo: EUR ILM/WFS y GBP informe semanal (2,5 d).
Con riesgo inverso (nunca marcan retraso): eventos con umbral de 600 d (policy_rate, ioer, basic_loan_rate, de_* y subastas JPY).

## Nota: aceptado / pendiente
- La corrección de la serie del JPY es la única que se aplica ahora (orden t624u).
- Cablear `guard_missing` en las demás monedas es una decisión por proveedor (qué descargas traen la serie completa en cada llamada); lista para Sander.

## Cierre · orden t626u (9-dic-2026)
`actas/ORDEN_ENZO_t614u_fusion57_plan92_t626u.md`, texto íntegro. Sander autoriza fusionar la PR #57 con dos rojos aceptados:
- `tests_flows_jpy`: circular; lee el `data/jpy/fiscal.json` publicado antes del arreglo y solo se pone en verde cuando el refresco del JPY publique con el código nuevo.
- `tests_nzd_t557u`: anterior y ajeno a esta PR; causa la B2 del RBNZ (t625u).
Los cambios en `mesa/index.html` y `publish_clean.py` se quedan (muestran la incidencia nueva). `guard_missing` solo cableado en el ITS del JPY.
