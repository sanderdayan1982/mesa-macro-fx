# ACTA t531u · CAD niveles en español (opción B) · 6-dic-2026

Orden expresa de Sander (t531u). Rama `t531u-cad-niveles` desde main `8bf28cb0`. Sin secretos, datos CME/ICE ni IP.

## 1 · Cambios (antes → después)

| Pestaña | Campo (JSON) | Antes | Después |
|---|---|---|---|
| COMMAND · Layer alerts | `signals.alerts[].threshold_es` (central_bank, rates) | `STRESS 40,000 · CRISIS 30,000`; `WATCH 12 · STRESS 13 · CRISIS 14`; `WATCH (> p80)`/`STRESS (> p97 + persistencia)` | `ESTRÉS 40,000 · CRISIS 30,000`; `VIGILANCIA 12 · ESTRÉS 13 · CRISIS 14`; `FRICCIÓN (> p80)` / `ESTRÉS (> p97 + persistencia)` |
| COMMAND · Layer alerts | `level_es` de funding_stress_5d (arreglo de un fallo mío de t528u) | `VIGILANCIA` | `FRICCIÓN` |
| ALERTS | `threshold_es` (misma tabla) | códigos en inglés | igual que arriba |
| COMMAND · tarjeta SLF | título (HTML) | `Advances (SLF) — stress monitor` (con el CSS: ADVANCES (SLF) — STRESS MONITOR) | `Anticipos (SLF) — monitor de estrés` |
| REGIME · reglas | `regime.json › rules_es` (misma clave que `rules`; `rules` intacto) | `…funding_stress_5d >= STRESS (t520u)` / `>= WATCH (…)` | `…>= ESTRÉS (t520u)` / `>= FRICCIÓN (…)` |
| HISTORY · Signal log | `history.signal_log[].detail_es` (`note` intacta) | `NetLiq RISK_OFF · reserves SAFE (in range) · phase NORMALIZATION` | `NetLiq RISK_OFF · reserves NORMAL (in range) · phase NORMALIZACIÓN` |
| HISTORY · fases | `PHASE_ES` | QE, QT, REPOSICION, ESTABLE, NORMALIZATION | QE, QT, REPOSICIÓN, ESTABLE, NORMALIZACIÓN |

Entrada de hoy: `detail_es` se genera desde los componentes (señal de Net Liquidity, nivel de reservas, rango, fase). Las 13 entradas antiguas solo tienen `note`: se traducen las palabras de nivel con GEN_ES y la fase; la `note` original no se toca.

## 2 · Textos de ayuda en inglés que se quedan (no se cambian por orden)

Lista automática (heurística de palabras inglesas) sobre el texto pintado de cada pestaña; «origen» = dónde vive el texto. Los códigos de fuente (Valet, V36610…), cabeceras de CSV y claves de métrica no se listan: son identificadores.

Familias: (a) subtítulos de tarjeta y descripciones largas (`label`/`desc`/`note` en central_bank, fiscal, banking, rates .json); (b) pistas de la tabla Layer alerts (`hint`): «0.17 = at target; 1.0 = at ceiling», «QT drag», «any Advances > 0 = standing facility in use»…; (c) notas de fuente por serie (`dato … · fuente · nota`); (d) texto de las reglas de REGIME (solo las palabras de nivel pasan a español); (e) Methodology (SYSTEM); (f) cabeceras fijas del HTML.

### COMMAND (129)

- as of 2026-11-25  — _compuesto en el panel (HTML + JSON)_
- net liquidity band +1 · reserves wow +0.9 · v0.3 contable  — _compuesto en el panel (HTML + JSON)_
- BC 2.º Z 2.42 · vs USD +2.85 · Tesoro 1.º Z 1.96 · vs USD +3.84 · sello bb3dbb1473b0  — _compuesto en el panel (HTML + JSON)_
- NET LIQUIDITY Δ W/W  — _cad/index.html_
- CENTRAL BANK LIQUIDITY — BANK OF CANADA  — _cad/index.html_
- Daily settlement balances (Lynx + RTR, Valet SETTLEMENT_BALANCES) · weekly B2 balance sheet (Wednesday, published Friday) · Net Liquidity = Total ass…  — _cad/index.html_
- NET LIQUIDITY  — _data/cad/agent.json · USD.bc.note_
- Net Liquidity = Total assets − GoC deposits − SRA  — _data/cad/central_bank.json · derived.net_liquidity.label_
- NET LIQUIDITY Δ% W/W  — _data/cad/central_bank.json · derived.net_liquidity_wow_pct.label_
- Net Liquidity Δ% w/w  — _data/cad/central_bank.json · derived.net_liquidity_wow_pct.label_
- SETTLEMENT BALANCES (RESERVES)  — _cad/index.html_
- Members of Payments Canada (settlement balances)  — _data/cad/central_bank.json · series.reserves.label_
- GOC DEPOSITS AT BOC (≈TGA)  — _cad/index.html_
- Government of Canada deposits  — _data/cad/central_bank.json · series.government_account.label_
- TOTAL ASSETS  — _data/cad/central_bank.json · series.total_assets.label_
- Total assets  — _data/cad/central_bank.json · series.total_assets.label_
- Government of Canada Bonds  — _data/cad/central_bank.json · series.sovereign_bonds.label_
- TREASURY BILLS HELD  — _cad/index.html_
- Treasury Bills  — _data/cad/central_bank.json · series.bills.label_
- TERM/OVERNIGHT REPO (SPRA)  — _cad/index.html_
- Securities purchased under resale agreements  — _data/cad/central_bank.json · series.liquidity_repos.label_
- Advances (Standing Liquidity Facility)  — _data/cad/central_bank.json · series.emergency_lending.label_
- CURRENCY DRAIN (−Δ NOTES)  — _cad/index.html_
- Currency drain (−Δ notes in circulation, autonomous)  — _data/cad/central_bank.json · derived.currency_drain.label_
- dato 2026-11-25 · publicado 2026-12-04 · próxima publicación esperada 2026-12-11 · Z -0.51σ · Outside money: NOT subtracted from Net Liquidity (cross…  — _compuesto en el panel (HTML + JSON)_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z +1.74σ · TOTAL_SETTLEMENT_BALANCES · Valet SETTLEMENT_BALANCES (…  — _compuesto en el panel (HTML + JSON)_
- Lynx settlement balances — actual (daily, BoC indicators table)  — _data/cad/central_bank.json · series_v04.settlement_actual.label_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z +1.92σ · BoC:market-operations-indicators:settlement_actual · Va…  — _compuesto en el panel (HTML + JSON)_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z +3.08σ · REAL_TIME_RAIL_AMOUNT · Valet SETTLEMENT_BALANCES (HTML…  — _compuesto en el panel (HTML + JSON)_
- Δ SETTLEMENT BALANCES (DAILY)  — _data/cad/central_bank.json · derived.settlement_daily_chg.label_
- Δ settlement balances (daily)  — _data/cad/central_bank.json · derived.settlement_daily_chg.label_
- Δ settlement balances (5 sessions)  — _data/cad/central_bank.json · derived.settlement_5d_chg.label_
- Δ settlement balances (20 sessions)  — _data/cad/central_bank.json · derived.settlement_20d_chg.label_
- TERM REPO NET FLOW (DAILY, BY SETTLEMENT/MATURITY)  — _cad/index.html_
- Term repo net flow (daily)  — _data/cad/central_bank.json · derived.term_repo_net_daily.label_
- dato 2026-12-03 · Z +1.17σ · Valet:group:TERM_REPO_RESULTS  — _compuesto en el panel (HTML + JSON)_
- TERM REPOS OUTSTANDING (FROM OPERATIONS)  — _data/cad/central_bank.json · derived.term_repo_outstanding.label_
- Term repos outstanding (from operations)  — _data/cad/central_bank.json · derived.term_repo_outstanding.label_
- dato 2026-12-04 · Z +2.32σ · Valet:group:TERM_REPO_RESULTS  — _compuesto en el panel (HTML + JSON)_
- TERM REPO NET 5 SESSIONS  — _cad/index.html_
- Term repo net flow (5 sessions)  — _data/cad/central_bank.json · derived.term_repo_net_5d.label_
- TERM REPOS MATURING NEXT 4 WEEKS  — _cad/index.html_
- OR − ORR NET (DAILY)  — _cad/index.html_
- OR − ORR net flow (daily)  — _data/cad/central_bank.json · derived.overnight_ops_net_daily.label_
- OVERNIGHT REPOS (OR) — DIARIO  — _data/cad/central_bank.json · series_v04.ind_or.label_
- Overnight repos (OR) — diario  — _data/cad/central_bank.json · series_v04.ind_or.label_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z -0.19σ · SPRA_OUT · Valet SETTLEMENT_BALANCES (HTML table fallba…  — _compuesto en el panel (HTML + JSON)_
- OVERNIGHT REVERSE REPOS (ORR) — DIARIO  — _data/cad/central_bank.json · series_v04.ind_orr.label_
- Overnight reverse repos (ORR) — diario  — _data/cad/central_bank.json · series_v04.ind_orr.label_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z 0.00σ · SRA_OUT · Valet SETTLEMENT_BALANCES (HTML table fallback…  — _compuesto en el panel (HTML + JSON)_
- TERM REPOS SETTLED (INDICATORS TABLE)  — _cad/index.html_
- Term repos settled (daily, indicators table)  — _data/cad/central_bank.json · series_v04.ind_term_repos.label_
- dato 2026-12-07 · publicado 2026-12-07 · próxima publicación esperada 2026-12-08 · Z -0.49σ · BoC:market-operations-indicators:ind_term_repos · Valet…  — _compuesto en el panel (HTML + JSON)_
- SECURITIES LENDING (DAILY)  — _cad/index.html_
- Securities lending outstanding (daily)  — _data/cad/central_bank.json · series_v04.ind_securities_lending.label_
- dato 2026-12-04 · publicado 2026-12-04 · próxima publicación esperada 2026-12-07 · Z +2.64σ · BoC:market-operations-indicators:ind_securities_lending…  — _compuesto en el panel (HTML + JSON)_
- BALANCE-SHEET PHASE  — _data/cad/central_bank.json · derived.balance_sheet_phase.label_
- reserves | 77,254 | NORMAL | range_low 50,000 · range_high 70,000 · ESTRÉS 40,000 · CRISIS 30,000 | below BoC 50–70B range = scarcity zone  — _compuesto en el panel (HTML + JSON)_
- emergency_lending | 0 | NORMAL | VIGILANCIA 0 · ESTRÉS 1,000 · CRISIS 5,000 | any Advances > 0 = standing facility in use  — _compuesto en el panel (HTML + JSON)_
- government_account | 23,256 | NORMAL | VIGILANCIA 50,155 · ESTRÉS 58,356 | high/rising = fiscal drain  — _compuesto en el panel (HTML + JSON)_
- sovereign_bonds_wow_pct | 0.57 | NORMAL | VIGILANCIA -0.36 | QT drag  — _compuesto en el panel (HTML + JSON)_
- TREASURY / FISCAL EQUIVALENT — RECEIVER GENERAL  — _cad/index.html_
- RG CLOSING BALANCE AT BOC  — _cad/index.html_
- Receiver General closing cash balance at BoC  — _data/cad/fiscal.json · series.rg_closing_balance.label_
- RG TERM DEPOSITS AT BANKS  — _cad/index.html_
- RG term deposits at financial institutions  — _data/cad/fiscal.json · series.rg_term_deposits.label_
- dato 2026-12-01 · próxima publicación esperada 2027-01-04 · Z -2.04σ · RG:Term-Deposit-Outstanding · cash moved BoC→banks: adds reserves, not fiscal …  — _compuesto en el panel (HTML + JSON)_
- GOC DEPOSITS AT BOC (WEEKLY, VALET V36628 ≡ GOCCADDEPBOC)  — _cad/index.html_
- GoC deposits at BoC (weekly, Valet)  — _data/cad/fiscal.json · series.government_account_cb.label_
- NET ISSUANCE TO THE PRIVATE SECTOR — 5 SESSIONS (− = DRAIN)  — _cad/index.html_
- Net issuance to the private sector (5 sessions; − = drain)  — _data/cad/fiscal.json · derived.net_issuance.label_
- dato 2026-12-04 · Z +0.50σ · derived · v0.4 first pass: bills + bonds − BoC purchase − private maturities + repurchases; coupons pending  — _compuesto en el panel (HTML + JSON)_
- NET ISSUANCE (DAILY, BY SETTLEMENT)  — _cad/index.html_
- Net issuance to the private sector (daily; − = drain, + = maturities/repurchases)  — _data/cad/fiscal.json · derived.net_issuance_private_daily.label_
- BILLS + BONDS ISSUED TO THE PRIVATE SECTOR  — _data/cad/fiscal.json · derived.issued_private.label_
- Bills + bonds issued to the private sector (amount − BoC purchase), by issue date  — _data/cad/fiscal.json · derived.issued_private.label_
- PRIVATE-HELD MATURITIES  — _data/cad/fiscal.json · derived.maturities_next_4w.label_
- Private-held bills + bonds matured, by maturity date  — _data/cad/fiscal.json · derived.matured_private.label_
- BOC PRIMARY PURCHASE AT AUCTION  — _cad/index.html_
- BoC primary-market purchase at auction  — _data/cad/fiscal.json · derived.boc_primary_purchase.label_
- PRIVATE-HELD MATURITIES NEXT 4 WEEKS  — _cad/index.html_
- V0.4 · NET ISSUANCE V2, 5 SESSIONS — COUPONS AND REDEMPTIONS NET OF BOC HOLDINGS (− = DRAIN)  — _cad/index.html_
- Net issuance v2, 5 sessions (− = drain)  — _data/cad/fiscal.json · derived.net_issuance_v2_5d.label_
- V0.4 · NET ISSUANCE TO THE PRIVATE SECTOR V2 (DAILY; NET OF BOC HOLDINGS)  — _cad/index.html_
- Net issuance to the private sector v2 — coupons and redemptions NET of BoC holdings (daily; − = drain)  — _data/cad/fiscal.json · derived.net_issuance_private_v2_daily.label_
- dato 2026-12-04 · Z +0.11σ · derived · round 2: BoC holdings by ISIN since 2018-12; before that the v0.4 first pass applies  — _compuesto en el panel (HTML + JSON)_
- V0.4 · GOC BOND REDEMPTIONS TO THE PRIVATE SECTOR (DAILY; NET OF BOC)  — _cad/index.html_
- GoC bond redemptions to the private sector (outstanding − BoC par; daily)  — _data/cad/fiscal.json · derived.bond_redemptions_net_daily.label_
- dato 2026-12-04 · Z -0.27σ · bankofcanada.ca:bank-of-canada-holdings + Valet:GOC_OUTSTANDING  — _compuesto en el panel (HTML + JSON)_
- V0.4 · GOC BOND COUPONS TO THE PRIVATE SECTOR (DAILY; NET OF BOC)  — _cad/index.html_
- GoC bond coupons to the private sector (daily)  — _data/cad/fiscal.json · derived.bond_coupons_net_daily.label_
- dato 2026-12-04 · Z -0.22σ · bankofcanada.ca:bank-of-canada-holdings + Valet:GOC_OUTSTANDING  — _compuesto en el panel (HTML + JSON)_
- V0.4 · T-BILL MATURITIES TO THE PRIVATE SECTOR (DAILY; NET OF BOC)  — _cad/index.html_
- T-bill maturities to the private sector (outstanding − BoC par; daily)  — _data/cad/fiscal.json · derived.tbill_maturities_net_daily.label_
- dato 2026-12-04 · Z -0.29σ · bankofcanada.ca:bank-of-canada-holdings + Valet:GOC_OUTSTANDING  — _compuesto en el panel (HTML + JSON)_
- V0.4 · BOC SHARE OF GOC BONDS OUTSTANDING (RATIO, PAR)  — _cad/index.html_
- BoC share of GoC bonds outstanding (par / nominal)  — _data/cad/fiscal.json · derived.boc_share_bonds.label_
- dato 2026-12-04 · bankofcanada.ca:bank-of-canada-holdings + Valet:GOC_OUTSTANDING  — _compuesto en el panel (HTML + JSON)_
- V0.4 · BOC HOLDINGS OF GOC BONDS (PAR)  — _cad/index.html_
- BoC holdings of GoC bonds (par)  — _data/cad/fiscal.json · derived.boc_holdings_bonds_total.label_
- V0.4 · GOC BOND REDEMPTIONS NEXT 12 MONTHS — NET OF BOC HOLDINGS  — _cad/index.html_
- V0.4 · GOC BOND COUPONS NEXT 4 WEEKS — NET OF BOC HOLDINGS  — _cad/index.html_
- V0.4 · T-BILL MATURITIES NEXT 4 WEEKS — NET OF BOC HOLDINGS  — _cad/index.html_
- Receiver General AM auction coverage  — _data/cad/fiscal.json · derived.rg_am_coverage.label_
- Receiver General AM auction placed (BoC → banks)  — _data/cad/fiscal.json · derived.rg_am_placed.label_
- Receiver General AM deposits matured (banks → BoC)  — _data/cad/fiscal.json · derived.rg_am_matured.label_
- Spending creates NFA; taxes destroy NFA; bond issuance drains reserves but does NOT change NFA (composition swap). Reserve impact and NFA creation ar…  — _data/cad/fiscal.json · derived.mmt_note.text_
- Equivalence: Canada has no DTS with receipts/withdrawals, but the Receiver General publishes a DAILY closing cash balance at the BoC plus term deposi…  — _compuesto en el panel (HTML + JSON)_
- Personal deposits, 5-year fixed term  — _data/cad/banking.json · series.deposit_5y.label_
- Total deposits held by general public (C2)  — _data/cad/banking.json · series.deposits_public.label_
- Total deposits held by general public (C2) Δ% m/m (mensual · referencia)  — _data/cad/banking.json · derived.deposits_public_mom_pct.label_
- Daily · deposit rate = OPERATING.BAND.LO (BoC) · Bank Rate = target + 25 bp · spreads on common dates only  — _cad/index.html_
- Position in operating band (0 = deposit floor, 1 = Bank Rate)  — _data/cad/rates.json · derived.band_position.label_
- Presión repo CAD overnight precio y volumen, no saldo  — _compuesto en el panel (HTML + JSON)_
- CORRA − target (bps, secondary)  — _data/cad/rates.json · derived.overnight_minus_policy_bps.label_
- Overnight money market financing rate (OMMFR, V39050) — contraste de CORRA  — _data/cad/rates.json · series.overnight_mm_financing.label_
- TARGET FOR THE OVERNIGHT RATE  — _data/cad/rates.json · series.policy_rate.label_
- Target for the overnight rate  — _data/cad/rates.json · series.policy_rate.label_
- BANK RATE (CEILING)  — _cad/index.html_
- Bank Rate (corridor ceiling, target + 25 bps)  — _data/cad/rates.json · series.bank_rate.label_
- Treasury bills: 1 month  — _data/cad/rates.json · series.bill_1m.label_
- Treasury bills: 3 month  — _data/cad/rates.json · series.bill_3m.label_
- Treasury bills: 6 month  — _data/cad/rates.json · series.bill_6m.label_
- Treasury bills: 1 year  — _data/cad/rates.json · series.bill_1y.label_
- Benchmark bond yield: 2 year  — _data/cad/rates.json · series.bond_2y.label_
- Benchmark bond yield: 10 year  — _data/cad/rates.json · series.bond_10y.label_
- band_position | 0.3 | NORMAL | ESTRÉS 0.5 | 0.17 = at target; 1.0 = at ceiling  — _compuesto en el panel (HTML + JSON)_
- policy_minus_3m_bps | -29 | NORMAL |  | > 0 = market prices cuts  — _compuesto en el panel (HTML + JSON)_
- corra_dispersion_bps | 12 | VIGILANCIA | VIGILANCIA 12 · ESTRÉS 13 · CRISIS 14 | wide dispersion = uneven distribution of reserves  — _compuesto en el panel (HTML + JSON)_

### REGIME (14)

- THREE REGIMES REPORTED TO THE DESK — CENTRAL BANK · TREASURY (OR EQUIVALENT) · GENERAL  — _cad/index.html_
- cuts INJ ≥ +0.38 (exit +0.05) · DRAIN ≤ -0.55 (exit -0.33)  — _compuesto en el panel (HTML + JSON)_
- 2 · TREASURY / FISCAL REGIME  — _cad/index.html_
- cuts INJ ≥ +2.24 (exit +0.97) · DRAIN ≤ -3.04 (exit -1.52)  — _compuesto en el panel (HTML + JSON)_
- GENERAL REGIME (TO THE DESK HEAD)  — _cad/index.html_
- score +1.10 · PRICE GATE: price gate: reserves ample AND friction confirmed  — _compuesto en el panel (HTML + JSON)_
- Rule (engine v0.3) both inject → LIQUIDITY INJECTION · both drain → LIQUIDITY DRAIN · partial or conflict → NEUTRAL, labelled (agreement only) · per-…  — _compuesto en el panel (HTML + JSON)_
- inputs: reserves NORMAL (out of range) · spread FRICCIÓN +4.4 bps  — _compuesto en el panel (HTML + JSON)_
- LIQUIDITY_SCARCITY: reserves BELOW boc_target_range (absolute) AND rates.funding_stress_5d >= ESTRÉS (t520u)  — _compuesto en el panel (HTML + JSON)_
- FLOOR_FRICTION: reserves within/above boc_target_range AND rates.funding_stress_5d >= FRICCIÓN (FRICCIÓN: CORRA − objetivo media 5 d > p80 de la era;…  — _compuesto en el panel (HTML + JSON)_
- LIQUIDITY_DRAIN: general regime: central bank AND treasury both DRAIN, or dual-weighted score ≤ drain threshold (regime.dual)  — _compuesto en el panel (HTML + JSON)_
- LIQUIDITY_INJECTION: general regime: both INJECTION, or dual-weighted score ≥ injection threshold (regime.dual)  — _compuesto en el panel (HTML + JSON)_
- ▲ L2 Silent Fiscal Easing (2/3) — FISCAL INJECTION  — _compuesto en el panel (HTML + JSON)_
- hover a chip to see its conditions · price-based scenarios live in the Desk cross-market tab  — _cad/index.html_

### ALERTS (6)

- liquidity: central_bank.net_liquidity_wow_pct (<= band_low)  — _data/cad/alerts.json · alerts.[].message_
- fiscal: fiscal.fiscal_flow_zscore (abs >= 2)  — _data/cad/alerts.json · alerts.[].message_
- liquidity: central_bank.net_liquidity_wow_pct (<= risk_off)  — _data/cad/alerts.json · alerts.[].message_
- THRESHOLD FRAMEWORK (FROM CONFIG, RESOLVED TO NUMBERS)  — _cad/index.html_
- central_bank.reserves | absolute | — | range_low 50,000 · range_high 70,000 · ESTRÉS 40,000 · CRISIS 30,000 | 77,254 NORMAL p35  — _compuesto en el panel (HTML + JSON)_
- central_bank.sovereign_bonds_wow_pct | percentile | 156w (n=156) | VIGILANCIA -0.36 | 0.57 NORMAL p93  — _compuesto en el panel (HTML + JSON)_

### AGENT (1)

- DAILY_LOG — DATOS HASTA 2026-12-04 (BC (BANCO CENTRAL): AS-OF 2026-11-25, FRESCO; TESORO: AS-OF 2026-12-02, FRESCO; TIPOS: AS-OF 2026-12-04, FRESCO; …  — _compuesto en el panel (HTML + JSON)_

### CALENDAR (5)

- UPCOMING RELEASES & EVENTS (OPERATOR TZ AFRICA/MALABO · ET+5H IN SUMMER, ET+6H IN WINTER)  — _compuesto en el panel (HTML + JSON)_
- CORRA + benchmark yields (daily)  — _data/cad/agent.json · calendar_next.[].title_
- BoC weekly balance sheet (B2, data as of Wednesday)  — _data/cad/agent.json · calendar_next.[].title_
- Canada market holiday  — _data/cad/agent.json · calendar_next.[].title_
- Receiver General Daily Cash Balance (batch, ~weekly)  — _data/cad/calendar.json · upcoming.[].title_

### HISTORY (11)

- CENTRAL BANK — WEEKLY (52W)  — _cad/index.html_
- DATE | NET_LIQUIDITY | NET_LIQUIDITY_WOW_PCT | RESERVES | GOVERNMENT_ACCOUNT | TOTAL_ASSETS  — _compuesto en el panel (HTML + JSON)_
- DATE | OVERNIGHT_MINUS_DEPOSIT_BPS | OVERNIGHT_MINUS_POLICY_BPS | CURVE_10Y_2Y_BPS | POLICY_MINUS_3M_BPS | CORRA_DISPERSION_BPS  — _compuesto en el panel (HTML + JSON)_
- DATE | RG_CLOSING_BALANCE | RG_TERM_DEPOSITS  — _compuesto en el panel (HTML + JSON)_
- NetLiq BAND_HIGH · reserves NORMAL (out of range) · phase REPOSICIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq BAND_HIGH · reserves NORMAL (out of range) · phase NORMALIZACIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq BAND_LOW · reserves NORMAL (in range) · phase NORMALIZACIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq BAND_LOW · reserves NORMAL (out of range) · phase QE  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq NEUTRAL · reserves NORMAL (out of range) · phase NORMALIZACIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq NEUTRAL · reserves NORMAL (in range) · phase NORMALIZACIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_
- NetLiq RISK_OFF · reserves NORMAL (in range) · phase NORMALIZACIÓN  — _data/cad/central_bank.json · signal_log.[].detail_es_

### SYSTEM (35)

- above 90: 51 · below 70: 0 · lowest: central_bank.bills (85) · errors: none  — _compuesto en el panel (HTML + JSON)_
- central_bank.total_assets | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.reserves | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.government_account | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.reverse_repo | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.sovereign_bonds | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.bills | FRESCA | 2026-11-25 | 11 | 85 MEDIUM | ⚠ MAD  — _compuesto en el panel (HTML + JSON)_
- central_bank.mortgage_bonds | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.liquidity_repos | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.emergency_lending | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- central_bank.notes_in_circulation | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.rg_closing_balance | REFERENCIA | 2026-12-01 | 5 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.rg_term_deposits | REFERENCIA | 2026-12-01 | 5 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.rg_prudential_fund | REFERENCIA | 2026-12-01 | 5 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.government_account_cb | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.treasury_cash_outside_boc | FRESCA | 2026-12-02 | 4 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.debt_held_boc | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.debt_held_goc | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.debt_held_public | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- fiscal.treasury_cash_total | FRESCA | 2026-11-25 | 11 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- banking.deposits_public | REFERENCIA | 2026-09-01 | 96 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- rates.overnight_rate | FRESCA | 2026-12-03 | 3 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- rates.bank_rate | FRESCA | 2026-12-03 | 3 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- rates.corra_total_volume | FRESCA | 2026-12-03 | 3 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- rates.overnight_mm_financing | FRESCA | 2026-12-02 | 4 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- rates.band_high | FRESCA | 2026-10-29 | 38 | 100 HIGH  — _compuesto en el panel (HTML + JSON)_
- SOURCE HEALTH PER BLOCK  — _cad/index.html_
- BLOCK | STATUS | LOADED | EQUIVALENCE | AS OF | GENERATED  — _compuesto en el panel (HTML + JSON)_
- central_bank | FRESCA | 10/10 | high | 2026-11-25 | 2026-12-06T02:49  — _compuesto en el panel (HTML + JSON)_
- fiscal | FRESCA | 9/9 | medium-high | 2026-12-02 | 2026-12-06T02:49  — _compuesto en el panel (HTML + JSON)_
- Net Liquidity = Total assets (V36610) − GoC deposits (V36628) − Securities sold under repo (V1203435186). Currency is outside money: not subtracted, …  — _compuesto en el panel (HTML + JSON)_
- Reserves = Members of Payments Canada (V36636). Primary threshold = BoC target range 50–70B (Gravelle, 2025-01-16); percentiles secondary.  — _compuesto en el panel (HTML + JSON)_
- Stress spread = CORRA (AVG.INTWO) − deposit rate; deposit = target − 5 bp since 2025-01-30 (BoC notice 2025-01-29). CORRA − target is secondary. Band…  — _compuesto en el panel (HTML + JSON)_
- Thresholds rolling percentiles (3y flows, 750d daily) with Schmitt hysteresis; worst-of(primary, secondary); null is never NORMAL.  — _compuesto en el panel (HTML + JSON)_
- Regime weights CB 0.45 · rates 0.25 · fiscal 0.20 · banking 0.10; ESCASEZ DE LIQUIDEZ = reserves below range AND spread ≥ ESTRÉS; FRICCIÓN DE SUELO =…  — _compuesto en el panel (HTML + JSON)_

## 3 · Notas

- `rule_es` no cabe como campo hermano: `rules` es un dict de textos; se publica `rules_es` con las mismas claves.
- Claves de regla en negrita en REGIME (LIQUIDITY_SCARCITY…) son códigos de régimen; no se tocan.
- La tarjeta «Balance-sheet phase» y la marca «fase REPOSICION» de COMMAND muestran el código sin tilde; no estaban en la orden (solo las fases del histórico).
- `range_low` / `range_high` en los umbrales son identificadores en inglés; no se traducen.
- Test del panel: playwright/chromium sin interfaz; sin playwright imprime SKIP y sale 0 (con `T531U_REQUIRE_BROWSER=1` falla).
