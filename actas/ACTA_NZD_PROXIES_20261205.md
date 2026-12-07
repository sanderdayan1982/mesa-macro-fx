# ACTA · NZD · proxies diarios/semanales (orden t557u ORDEN_ENZO_NZD_PROXIES) + decisiones t559u + hueco 2 (t560u)

Fecha: 5–6 de diciembre de 2026 (WAT, UTC+1). Rama `t556u-nzd`, PR sin fusionar (la fusión solo con orden de Sander).
Fuentes: solo RBNZ, NZDM y The Treasury (gratuitas y oficiales); sin espejos no oficiales, sin datos CME/ICE.

## 0 · Correcciones del punto 0
- 0.1: `d10_govt_cash_influence` estaba duplicado en el banco central; se queda solo en la capa fiscal (`fiscal.govt_cash_influence_month`, referencia B).
- 0.2–0.3: regla A + B por capa. La puntuación es 0,85 × A + 0,15 × B. B solo vota si está vigente según su calendario real. Sus estados son CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO. Si contradice, sale la bandera `<CAPA>_DIVERGENTE` y la confianza baja un nivel.
- 0.4: reloj de publicación (`config/nzd.json` → `t557u.publication_clock`). Calendarios reales en `ingest/quality.py`:
  - `rbnz_daily_t1`: D12, D3 y B2 con el dato T publicado en T+1, desde las 15:00 de NZ.
  - `rbnz_daily_sparse`: B2 overnight, ventana de 10 días hábiles.
  - `rbnz_omo_weekly`: jueves.
  - `rbnz_weekly_d9`: lunes.
  - `rbnz_monthly_m1`: el mes M se publica dentro de M+1.
  - `treasury_ifs_m2`: el mes M se publica dentro de M+2.
  - `nzdm_event`: eventos.
- 0.5: `publish_clean`. Solo llegan a los JSON del bot las series FRESCA o REFERENCIA; lo retenido va a `quality.json` (retenidas).
- Corrección de la ruta: los vencimientos futuros se pagaban en fecha errónea. Se arreglan `bd_add` y `_pay_day` (fin de semana solo más allá del calendario D12).

## Series retiradas (historia en `history/nzd/_retiradas/`)
| Clave | Sustituta |
|---|---|
| central_bank.lsap_sales_month | lsap_sales_nzdm (D3 por evento) |
| central_bank.settlement_balances_monthly | settlement_cash_daily (D12) |
| central_bank.monetary_base | monetary_base_approx (2.3, aproximación) |
| central_bank.d10_net_reverse_repos | omo_net_effect_daily (2.2) |
| central_bank.d10_govt_cash_influence | se queda solo en la capa fiscal (0.1) |
| fiscal.tbills_issued_month / tbills_matured_month | tbills_issued_weekly / tbills_maturing (3.3) |
| fiscal.bonds_issued_month | bonds_issued_weekly (3.2 reproduce la referencia) |

Además se retiran las derivadas mensuales del motor antiguo que serían votos lentos (`blocks_nzd_t557u.DROP_DERIVED`).

## Series añadidas
- Banco central:
  - omo_net_effect_daily/5d, monetary_base_approx (aprox.)
  - lsap_sales_nzdm («QT a NZDM: no drena reservas ESAS»), lsap_sales_lgfa («drenan ESAS», serie aparte)
  - lsap_nominal_reconstructed (aprox., solo referencia), balance_sheet_phase
- Fiscal:
  - govt_cash_influence_residual (semanal), _4w, _13w (aprox.)
  - bonds_issued_weekly, tbills_issued_weekly, tbills_maturing, tbill_net_contribution_daily/weekly
  - bond_maturities_calendar, tender_schedule_weekly, nzgb_outstanding_weekly (aprox.), treasury_residual_cash (Treasury, B)
- Banca: mortgage_2y_approx (aprox., A) y transmission_signal (A por precio).
- Tipos: funding_stress_5d (t559u) y la coherencia OCR.

## Referencias B que se mantienen (peso 0,15)
| Capa | Fuentes B |
|---|---|
| Banco central | R1/R3/D10 |
| Fiscal | D10, R3, D30, Treasury IFS (residual cash del núcleo de la Corona) |
| Banca | C5/C50 (MCA.MDC.PSC), S40 (BSCA.MAC1L1.A), L1 (LIQ.MBA3.M11ZZZZR4) |
| Otras | B21 (INRL.MAL2.D2) para el margen de la hipoteca; D35 (ROSI.MAA1.W) Kauri |

## Decisiones t559u (Sander, 6-dic-2026), en `config/nzd.json` → `t557u.decisions_t559u` con su origin
1. 3.4: se restan las tenencias LSAP del RBNZ, y eso alimenta 3.1 y 3.6. **Abril de 2025: 8.487 = 14.850 de mercado − 6.363 LSAP del RBNZ, frente a 6.942 reales en D10.**
2. 2.4: no se activa. Queda como referencia B, porque R1 va a valor de mercado.
3. Las ventas LGFA del RBNZ drenan ESAS y van en serie separada.
4. Funding:
   - m5 = últimas 5 observaciones en ≤ 10 días hábiles; con menos de 3 no hay dato.
   - Era desde el 2-abr-2026: https://www.rbnz.govt.nz/financial-markets/domestic-markets/domestic-markets-media-releases-listing-page/2026/04/changes-to-rbnz-open-market-operations-to-come-into-effect-from-today (decisión de marzo: https://www.rbnz.govt.nz/news-and-events/news/2026/03/rbnz-releases-summary-of-submissions-and-key-decisions-from-liquidity-management-consultation).
   - era_thin con menos de 120 observaciones. Suelo de ESTRÉS +10 pb. Test sintético que activa ESTRÉS en `ingest/tests_nzd_t557u.py`.
5. 3.2 sin emisión fuera de mercado. Fuera de mercado (fichero NZDM «non-market issuance», tipos desde 2021): Nominal Bond y Inflation-Indexed Bond colocados con el RBNZ, más las letras fuera de mercado (EQC, etc.).

## Validaciones (2021-01 → 2026-10, n = 70 meses salvo donde se indica; `validation/nzd_t557u_validacion.json`)

| Punto | Resultado | Meses que falla |
|---|---|---|
| 2.2 libro OMO (stock vs D10) | corr niveles 0,9998 · dirección 66/70 | 2021-02, 2021-03, 2021-05, 2026-10 |
| 2.2 efecto neto | corr 0,9998 · MAE 5,5 m · signo 68/70 | 2021-03, 2021-05 |
| 2.3 base monetaria | corr cambios 1,0 · MAE 10,6 m (0,02 %) · dirección 70/70 | — |
| 2.4 LSAP reconstruido vs R1 | corr cambios 0,910 · MAE 1.743 m · dirección 51/70 → **no se activa** | — |
| 2.4 frente a D10 nominal | dirección 67/70 | — |
| 3.1 flujo fiscal implícito (con 3.4 sin LSAP) | corr 0,801 · MAE 2.229 m · signo 60/70 (85,7 %) | 2021-03, 2021-08, 2022-08, 2023-02, 2023-06, 2023-08, 2024-08, 2025-05, 2025-09, 2026-03 |
| 3.2 bonos sin fuera de mercado | corr 0,9924 · MAE 221 m · signo 70/70 | — |
| 3.3 letras, emisión | corr 0,9943 · MAE 5,6 m · 70/70 | — |
| 3.3 letras, vencimientos | corr 0,9975 · MAE 2,9 m · 70/70 | — |
| 3.4 vencimientos sin LSAP | corr 0,9803 · MAE 136,9 m · signo 70/70 (literal: 0,9586 / 404 m) | — |
| 3.6 NZGB nominales vs D30 (mensual) | corr cambios 0,9855 · MAE 362 m (0,23 %) · 68/69 | 2021-07 |
| 3.6 serie semanal en vivo | corr cambios 0,9533 · MAE 436,7 m (0,28 %) · dirección 69/69 | — |
| 5 hipoteca especial 2 años aprox. (n = 58) | MAE 0,21 pp · dirección 40/57 | 2023-02..05, 2023-11, 2024-02, 2024-04, 2024-05, 2024-10, 2024-11, 2025-05..07, 2025-11, 2026-02, 2026-09, 2026-10 |

En 3.6 la serie semanal en vivo queda por debajo de la referencia de 0,988 por el desajuste entre fin de semana y fin de mes.

## Comprobación de URLs y fechas
- Todas las URLs del RBNZ, la NZDM y The Treasury se comprobaron el 5–6 de diciembre de 2026.
- Ids de serie verificados: D35 ROSI.MAA1.W, L1 LIQ.MBA3.M11ZZZZR4, S40 BSCA.MAC1L1.A, B21 INRL.MAL2.D2, C50 MCA.MDC.PSC.
- Treasury IFS: https://www.treasury.govt.nz/publications/financial-statements-government (hoja «FI Residual Cash»; último mes, octubre de 2026: −2.517 m).

## Tensión de financiación en la era (`validation/nzd_funding_stress.csv`, 2-abr-2026 → 3-dic-2026)
- 170 días hábiles: 113 NORMAL, **11 FRICCIÓN**, **0 ESTRÉS**, 46 sin dato. Sin dato significa menos de 3 observaciones del overnight en 10 días hábiles: hueco en la gráfica y sin voto.
- Episodios de FRICCIÓN:
  - 15–20-abr-2026 (4 días)
  - 13-may-2026 (1 día)
  - 4–11-nov-2026 (6 días)
- ESTRÉS es imposible en la era: era_thin (62 de 120 observaciones); además nunca se cumplió el suelo de m5 ≥ +10 pb.
- Hoy (3-dic): m5 7,0 pb NORMAL · p80 7,67 · p97 8,8.

## Decisiones t561u (Sander, 6-dic-2026), en `config/nzd.json` → `t557u.decisiones_t561u` con su origin
- **Umbral A fiscal.** Ya no es el fijo de ±1.000 m. Ahora es **±0,5 σ de la suma de 4 semanas** del flujo fiscal implícito (3.1).
  - La σ se calcula en ventana expansiva sobre la era disponible (desde 2020-10), sin mirar adelante en el histórico, con un mínimo de 26 sumas. Es el método del CAD.
  - Valor hoy: **±2.117 m** (n = 295 sumas; ha ido entre 1.519 y 2.131 m), frente a los 1.000 m fijos.
  - Semanas con umbral, 2021-04-16 → 2026-12-03:

    | Umbral | INJECTION | DRAIN | NEUTRAL |
    |---|---|---|---|
    | σ | 160 | 55 | 80 |
    | 1.000 m | 187 | 64 | 44 |

  - Cambian 36 semanas, todas de INJECTION/DRAIN a NEUTRAL.
  - Episodios conocidos (35 semanas, `validation/nzd_fiscal_threshold_episodios.csv`):
    - Cierre del año fiscal de la Corona el 30-jun. Fuente: The Treasury, «Year Ended 30 June», https://www.treasury.govt.nz/publications/financial-statements-government.
    - Días de impuesto provisional 28-ago, 15-ene y 7-may, y la opción ratio 28-jun/28-oct/28-feb. Fuente: config `calendar.tax_dates`, de ird.govt.nz.
    - **Solo cambia 1:** la semana del 10-may-2024 (impuesto del 7-may), con suma −1.775 m, pasa de DRAIN a NEUTRAL (umbral 1.987).
  - Lectura actual: suma de 4 semanas +1.115 m, que con el umbral σ es NEUTRAL; con 1.000 sería INJECTION. El régimen general sigue NEUTRAL (score −0,08).
  - CSV: `validation/nzd_fiscal_threshold.csv`. Resumen: `validation/nzd_fiscal_threshold_resumen.json`.
- **Banca A, min_valid.**
  - El bloque A de banca tiene **N = 2 entradas**: hipoteca especial 2 años aproximada y BKBM 90 d − OCR.
  - Con la regla del AUD (mayoría de las válidas, mínimo floor(N/2) + 1), queda floor(2/2) + 1 = **2**. Es correcto: las dos tienen que estar válidas y de acuerdo.
  - El código lo comprueba con `blocks_nzd_t557u.banking_min_valid`.
- **3.6 NZGB en circulación (semanal): ACTIVO.**
  - Su origin dice que va peor que la referencia (corr de cambios 0,9533 frente a 0,988) solo porque ahora se resta la LSAP. Es la corrección conceptual de t559u punto 1.
  - Dirección 69/69 · MAE 0,28 %.

## Excepciones de gráfica (t550u)
- Funding m5: los días sin dato se pintan como hueco y no como cero. Los aplica `hchart` solo en el panel NZD; el test del panel lo comprueba.
- BLF: zero_if_empty, porque D12 es una hoja de eventos.

## GDT
- Descartado por sus términos de uso. No se ha construido nada.

## Hueco 2 (demanda china): serie semanal sin construir (t560u); tarjeta mensual de CONTEXTO (t561u)
- Candidata: Stats NZ, «Effects of COVID-19 on trade» (comercio provisional diario/semanal).
- **Falla el control 1 (serie viva en 2026), así que no se construye nada.**
- Stats NZ: «After consultation with subscribers we have decided to cease publishing this release. Therefore this week's release will be the final Effects of COVID-19 on trade release.»
- Última publicación: 22-dic-2021, con datos hasta el 15-dic-2021.
- URLs:
  - https://www.stats.govt.nz/information-releases/effects-of-covid-19-on-trade-at-15-december-2021-provisional/
  - https://www.stats.govt.nz/large-datasets/csv-files-for-download/ (último CSV: effects-of-covid-19-on-trade-at-15-december-2021-provisional.csv)
- Comprobado el 6-dic-2026 a las 16:47 WAT.
- Cuando existía era semanal, con datos diarios y ~1 semana de retraso.
- Series: exportaciones por país (China, valor) y por producto (lácteos, $ y toneladas).
- Licencia de la página: Creative Commons 4.0 International (CC BY 4.0).
- AUD: nada por ahora.

### t561u: tarjeta mensual de CONTEXTO (sin voto) en la capa externa
Comprobaciones hechas el 6-dic-2026, ~17:20 WAT. **Las cuatro se cumplen.**
1. **Gratuita y con licencia.** Licencia Creative Commons Attribution 4.0 International: pie de cada página de Stats NZ, enlace https://creativecommons.org/licenses/by/4.0/.
2. **Descarga automática permitida.** https://www.stats.govt.nz/robots.txt solo prohíbe /admin y /Security, y pide «Crawl-delay: 10»; el descargador espera 10 s entre peticiones.
3. **Fechas reales.** Octubre de 2026 se publicó el 19-nov-2026 a las 10:45 NZ. La página anuncia «Overseas merchandise trade: November 2026 will be released on 18 December 2026». Calendario real `statsnz_omt_m1` (el mes M sale dentro de M+1).
4. **Series exactas.**
   - XLSX de la publicación, por ejemplo https://www.stats.govt.nz/assets/Uploads/Overseas-merchandise-trade/Overseas-merchandise-trade-October-2026/Download-data/overseas-merchandise-trade-october-2026.xlsx.
   - Hoja «Table 3, Exports by destination», fila «CN People's Republic of China»: exportaciones de bienes (fob, con reexportaciones), en millones de NZ$, provisional. Columnas: mes, «Three months ended» y «12 months ended», año actual frente al anterior.
   - **Las exportaciones lácteas a China no se publican por país** en la publicación mensual: Table 5 da los lácteos en total. No se usan.

Tarjeta:
- Valor: variación interanual de la suma de 3 meses. **Octubre de 2026: +8,44 %** (4.495,2 m frente a 4.145,2 m), con la marca «monthly · context» y el mes real.
- Historia: 24 meses descargados (2024-07 → 2026-10). Faltan 2024-11, 2024-12, 2025-11 y 2026-01, cuya ruta de fichero no sigue el patrón; quedan como huecos.
- Retención: si pasa su calendario, la retiene publish_clean y va a quality.json.
- Ficheros: `ingest/china_trade_nzd.py`, `history/nzd/STATSNZ:china_exports_3m.csv`, config `t557u.external_context.china_exports`.
- No entra en ningún escenario ni voto. AUD: nada.

## Tabla por capa (ejecución real, datos a 3-dic-2026; FRESCA = dentro de su calendario real, REFERENCIA = B mensual o contexto vigente, STALE = retenida)
| Capa | Serie | Estado | Fecha | Calendario |
|---|---|---|---|---|
| 1 BC | settlement_cash_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | orrf_usage_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | fx_swaps_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | blf_usage_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_allocated_weekly | FRESCA | 2026-12-03 | rbnz_omo_weekly |
| 1 BC | omo_outstanding | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_spread_to_ocr_bps | FRESCA | 2026-12-03 | rbnz_omo_weekly |
| 1 BC | bond_repurchases | FRESCA | 2026-12-04 | nzdm_event |
| 1 BC | bmls_holdings | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | total_assets | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | lsap_holdings | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | reverse_repos_monthly | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | fx_investments | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | deposits_total | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | currency_in_circulation | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | net_foreign_assets | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 1 BC | d10_rbnz_transactions | REFERENCIA | 2026-10-30 | rbnz_monthly_m1 |
| 1 BC | d10_fx | REFERENCIA | 2026-10-30 | rbnz_monthly_m1 |
| 1 BC | d10_net_fx_swaps | REFERENCIA | 2026-10-30 | rbnz_monthly_m1 |
| 1 BC | lsap_nominal_reconstructed (aprox.) | REFERENCIA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | settlement_cash_dod | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | settlement_cash_wow | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | settlement_cash_20d_change | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_reliance_share | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_outstanding_level | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_outstanding_4w_change | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_takeup_wow | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | residual_flow_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | residual_flow_5d_cum | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | residual_flow_20d_cum | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | fiscal_big_day | FRESCA | 2026-12-03 | — |
| 1 BC | settlement_cash_ex_omo | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | orrf_used | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | fx_swap_active | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | balance_sheet_phase | FRESCA | 2026-12-03 | — |
| 1 BC | omo_settled_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_matured_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_net_daily | FRESCA | 2026-12-04 | rbnz_daily_t1 |
| 1 BC | omo_maturities_next_4w | FRESCA | 2026-12-06 | [['2026-12-10', -6085.0], ['2026-12-17', -40.0], ['2026-12-24', -600.0], ['2026-12-31', 0.0]] |
| 1 BC | omo_net_5d | FRESCA | 2026-12-04 | rbnz_daily_t1 |
| 1 BC | omo_net_effect_daily | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | omo_net_effect_5d | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | monetary_base_approx (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 1 BC | lsap_sales_nzdm | FRESCA | 2026-11-18 | nzdm_event |
| 1 BC | lsap_sales_lgfa | FRESCA | 2026-12-07 | nzdm_event |
| 1 BC | b_confirmation | FRESCA | 2026-12-03 | — |
| 2 Fiscal | crown_settlement_account | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 2 Fiscal | govt_cash_influence_month | REFERENCIA | 2026-10-30 | rbnz_monthly_m1 |
| 2 Fiscal | bond_maturities_month | REFERENCIA | 2026-10-30 | rbnz_monthly_m1 |
| 2 Fiscal | tbill_tender_btc | FRESCA | 2026-12-01 | nzdm_event |
| 2 Fiscal | tbill_tender_yield | FRESCA | 2026-12-01 | nzdm_event |
| 2 Fiscal | tbill_tender_volume | FRESCA | 2026-12-01 | nzdm_event |
| 2 Fiscal | bond_tender_coverage | FRESCA | 2026-12-03 | nzdm_event |
| 2 Fiscal | bond_tender_tail_bp | FRESCA | 2026-12-03 | nzdm_event |
| 2 Fiscal | bond_tender_volume | FRESCA | 2026-12-03 | nzdm_event |
| 2 Fiscal | nzgb_non_resident_holdings | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 2 Fiscal | nzgb_outstanding | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 2 Fiscal | treasury_residual_cash | REFERENCIA | 2026-10-31 | treasury_ifs_m2 |
| 2 Fiscal | tbill_allocation_ratio | FRESCA | 2026-12-01 | nzdm_event |
| 2 Fiscal | tbill_1y_yield | FRESCA | 2026-12-01 | nzdm_event |
| 2 Fiscal | nzdm_ecp_on_issue | REFERENCIA | 2026-11-30 | nzdm_event |
| 2 Fiscal | tbill_yield_minus_ocr_bps | FRESCA | 2026-12-01 | — |
| 2 Fiscal | tbill_bid_to_cover | FRESCA | 2026-12-01 | — |
| 2 Fiscal | bond_bid_to_cover | FRESCA | 2026-12-03 | — |
| 2 Fiscal | bond_tail_bp | FRESCA | 2026-12-03 | — |
| 2 Fiscal | tbill_allocation | FRESCA | 2026-12-01 | — |
| 2 Fiscal | issuance_ahead_5d | FRESCA | 2026-12-04 | — |
| 2 Fiscal | long_end_turnover_share | FRESCA | 2026-11-27 | — |
| 2 Fiscal | mmt_note | FRESCA | — | — |
| 2 Fiscal | tender_settled | FRESCA | 2026-12-04 | — |
| 2 Fiscal | bill_matured | FRESCA | 2026-12-04 | — |
| 2 Fiscal | tender_coverage | FRESCA | 2026-12-03 | — |
| 2 Fiscal | net_issuance_private_daily | FRESCA | 2026-12-04 | — |
| 2 Fiscal | net_issuance_private_5d | FRESCA | 2026-12-04 | — |
| 2 Fiscal | tender_settlements_next_4w | FRESCA | 2026-12-06 | [['2026-12-08', 350.0], ['2026-12-09', 250.0], ['2026-12-15', 350.0]] |
| 2 Fiscal | bill_maturities_next_4w | FRESCA | 2026-12-06 | [] |
| 2 Fiscal | coupons_market_next_4w | FRESCA | 2026-12-06 | [] |
| 2 Fiscal | ecp_on_issue | FRESCA | 2026-11-30 | — |
| 2 Fiscal | govt_cash_influence_residual (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | govt_cash_influence_residual_4w (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | govt_cash_influence_residual_13w (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | bonds_issued_weekly (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | tbills_issued_weekly (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | tbills_maturing | FRESCA | 2026-11-18 | nzdm_event |
| 2 Fiscal | tbill_net_contribution_daily | FRESCA | 2026-12-02 | nzdm_event |
| 2 Fiscal | tbill_net_contribution_weekly | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | bond_maturities_calendar | FRESCA | 2026-05-15 | nzdm_event |
| 2 Fiscal | tender_schedule_weekly | FRESCA | 2026-12-07 | — |
| 2 Fiscal | nzgb_outstanding_weekly (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 2 Fiscal | b_confirmation | FRESCA | 2026-10-31 | — |
| 3 Banca | housing_lending | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | business_lending | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | agriculture_lending | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | consumer_lending | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | broad_money | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | private_sector_credit | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | core_funding_ratio | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | core_funding | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | loans_and_advances | REFERENCIA | 2026-10-31 | rbnz_monthly_m1 |
| 3 Banca | mortgage_2y_approx (aprox.) | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 3 Banca | transmission_signal | FRESCA | 2026-12-03 | — |
| 3 Banca | volume_confirmation | FRESCA | 2026-10-31 | — |
| 4 Tipos | ocr | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | odr | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | orrf_rate | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | overnight_interbank | FRESCA | 2026-12-01 | rbnz_daily_sparse |
| 4 Tipos | bank_bill_30d | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | bank_bill_60d | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | bank_bill_90d | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_1y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_2y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_5y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_10y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | swap_1y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | swap_2y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | swap_10y | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | swap_2_10_spread_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_turnover_weekly | FRESCA | 2026-11-27 | rbnz_weekly_d9 |
| 4 Tipos | bank_bill_30d_minus_ocr_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | overnight_interbank_minus_ocr_bps | FRESCA | 2026-12-01 | rbnz_daily_sparse |
| 4 Tipos | friction_confirmed | FRESCA | 2026-12-03 | — |
| 4 Tipos | floor_leak | FRESCA | 2026-12-01 | — |
| 4 Tipos | band_position | FRESCA | 2026-12-01 | rbnz_daily_sparse |
| 4 Tipos | bank_bill_90d_minus_ocr_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | hike_pricing_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | bill_curve_slope_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_2y_minus_ocr_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | curve_10y_2y_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | bond_swap_spread_10y_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | nzgb_10y_5d_change_bps | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| 4 Tipos | turnover_wow_pct | FRESCA | 2026-11-27 | rbnz_daily_t1 |
| 4 Tipos | funding_stress_5d | FRESCA | 2026-12-03 | rbnz_daily_t1 |
| E Externa (contexto) | china_exports_3m_yoy | REFERENCIA | 2026-10-31 | statsnz_omt_m1 |

Resumen: {"1 BC": {"FRESCA": 35, "REFERENCIA": 11}, "2 Fiscal": {"REFERENCIA": 7, "FRESCA": 37}, "3 Banca": {"REFERENCIA": 9, "FRESCA": 3}, "4 Tipos": {"FRESCA": 30}, "E Externa (contexto)": {"REFERENCIA": 1}} · retenidas (STALE): 0


## t562u · dos arreglos en la tarjeta de China y regla general de huecos (6-dic-2026)

- **Meses que faltaban (2024-11, 2024-12, 2025-11, 2026-01): recuperados, sin interpolar.** El fallo no era de Stats NZ: el nombre del XLSX
  cambia de mayúsculas entre publicaciones (p. ej. `overseas-merchandise-trade-November-2024.xlsx`) y el patrón fijo daba 404. Ahora
  `ingest/china_trade_nzd.py` toma el enlace del XLSX de la propia página de cada publicación, lee su Tabla 3 (fila CN) y rellena los meses con
  hueco dentro de la historia (hasta 4 por ejecución, con el Crawl-delay de 10 s). La historia tiene 28 meses seguidos (2024-07 a 2026-10), sin huecos.
- **Regla general de las gráficas (CAD, AUD y NZD): un hueco en history corta la línea, nunca la une.** Dos tipos de hueco: un valor sin dato (null) y
  un salto de fechas mayor que el paso normal de la serie (diaria > 7 días, semanal > 11, mensual > 42, trimestral > 110). Una serie con más de
  max(2, 5 %) de saltos es irregular (eventos, escalones: subastas, repos, bandas) y solo la corta un null. `tools/panel_src/t562u_gap_rule.py` la
  aplica a `hchart` de `cad/index.html` y `aud/index.html`; `nzd/index.html` la hereda de aud (se elimina la excepción solo-NZD). Ningún JSON de datos
  de CAD ni de AUD cambia. Lista de series cuya línea ahora se corta: `validation/t562u_huecos_graficas.txt` (CAD 6, AUD 9, NZD 13 series con hueco real).
  Test: `ingest/tests_t562u_gap_rule.py` (navegador obligatorio).
- **Próxima publicación de China: 18-dic-2026** (antes 31-dic por la regla de fin de mes). Sale del bloque «Next release» de la publicación de octubre de Stats NZ
  («Overseas merchandise trade: November 2026 will be released on 18 December 2026»), guardado con la fecha real de publicación en
  `history/nzd/STATSNZ:omt_release_calendar.csv` (octubre 2026 publicado el 19-nov-2026; noviembre 2025 el 19-dic-2025). La regla de retención usa esa
  fecha: el 19-dic sin dato nuevo la serie queda STALE y se retiene. La nota «Next release» de la tarjeta «Gap 2 · source note» la muestra.

## t563u · cierre de las etiquetas en inglés, barrera de publicación y lista explícita de series de eventos (6-dic-2026)

- Causa del fallo «[LABEL_EN MISSING]» en /nzd/ COMMAND: las 3 series bancarias nuevas de `extra_ids` en `ingest/blocks_nzd_t557u.py`
  (L1 `mismatch_ratio_1w`, S40 `deposits_by_sector_total`, B21 `mortgage_rate_2y_special`) no traían `label_en`. Arreglado en la fuente.
  El «49/49 a 0» de t562u se midió antes del refresco posterior a la fusión, que trajo esas series: falso verde (incidencia).
- Test estático nuevo `ingest/tests_t563u_labels_en_static.py` (8 monedas): toda serie que puede emitir el código o la config lleva label_en.
- Barrera de publicación `tools/t563u_refresh_gate.py` en los 8 workflows de refresco, antes de «Commit data»: 0 label_en ausentes
  (CAD, AUD, NZD, donde el panel pinta inglés), 0 «undefined/NaN», 0 español en campos *_en. Si falla: no se publica, se restauran los datos
  del último refresco bueno, se anota en `logs/<ccy>/refresh_gate.json` y el run termina en rojo. Se eligió la comprobación de JSON y no el
  test del panel con navegador: es rápida y sin dependencia frágil en cada refresco, cubre las 8 monedas (5 no tienen test de panel) y
  revisa justo los campos que pinta el panel. El smoke también la pasa sobre los JSON actuales.
- Decisión t509u de Sander: se retira el umbral automático de t562u. Lista explícita `charts.event_series` en `config/cad.json`,
  `config/aud.json` y `config/nzd.json` (con motivo y origen); la ingesta marca `chart.event_series`. Las series de la lista solo cortan
  la línea con un null; el resto corta en cada salto de fecha. Test: `ingest/tests_t563u_event_series.py` (navegador obligatorio).
  Gráficas que cambian: `validation/t563u_event_series.txt` (CAD 1, AUD 6, NZD 15).

## t564u · umbrales de texto y restauración tras la barrera (6-dic-2026)

- En COMMAND → THRESHOLDS de CAD, AUD y NZD, los umbrales numéricos conservan su formato y los descriptivos se muestran como texto, con preferencia por `threshold_en`. Los tres tests de panel fallan si aparece «NaN» en cualquiera de las siete pestañas.
- Si falla la barrera, los ocho workflows restauran los datos y el historial de la moneda y de la mesa al último commit, y limpian los archivos no rastreados en esas rutas. El commit de incidencia y la recuperación del rebase se limitan a `logs/<ccy>/refresh_gate.json`. El smoke comprueba la restauración en un repositorio temporal, las rutas del commit y los ocho workflows.

## t565u · conciliación fiscal y boletines (7-dic-2026)

- El residual 3.1 agrupa las sesiones hábiles ESAS de sábado a viernes. Publica sesiones observadas y esperadas, y rotula las semanas incompletas. Las sumas de 4 y 13 semanas y el umbral expansivo de A usan semanas completas (elección de ENZO). Se restan las recompras del RBNZ por liquidación D3. Las operaciones del 26-nov, 30-nov y 2-dic liquidan el 30-nov (255 m), 2-dic (100 m) y 4-dic (100 m), respectivamente.
- BMLS se rotula «solo NZGB» (elección de ENZO). D3 publica saldos nominales NZGB y LGFA, 20 m y 70 m al 4-dic. El RBNZ documenta compraventas BMLS a T+2 y una facilidad BLF distinta. D3 no identifica el flujo liquidado de BMLS por operación, así que sus tenencias no se restan en 3.1. [Facilidades del RBNZ](https://www.rbnz.govt.nz/financial-markets/domestic-markets/our-monetary-policy-implementation-framework/facilities-at-a-glance)
- La conciliación del 26-nov al 3-dic, con seis sesiones comunes, explica NZ$71,541 m de diferencia entre ambos residuales y deja NZ$0 m sin explicar. Véase [tabla de conciliación](../validation/t565u_conciliacion_fiscal.txt). En el corte del 3-dic la semana parcial suma NZ$1.901,541 m tras restar NZ$355 m de recompras. El refresco real añade la quinta sesión y cierra la semana en NZ$2.212,541 m.
- Los ocho boletines leen el régimen confirmado de cada capa y publican el origen de la dirección. Las llamadas sin régimen conservan el cálculo por flujo (elección de ENZO). NZD abre el boletín fiscal con el dato más reciente entre emisión neta y residual semanal. Los huecos en las frases se expresan como «sin dato» o «no data».
- `OMO_RELIANCE_RISING` exige un aumento del peso OMO en 20 sesiones y nivel distinto de SAFE (elección de ENZO). El cambio se publica con fecha, ventana y origen. BLF imputa cero con la antigüedad del D12. El calendario indica resultados de la subasta NZDM hacia 14:35 y decisión OCR a las 14:00 NZT.
