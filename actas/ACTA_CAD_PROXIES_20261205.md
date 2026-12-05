# ACTA CAD PROXIES — t510u · 5-dic-2026

**Orden:** t510u · Sander (propietario) · 5-dic-2026. Esta orden es el OK expreso que exige el CLAUDE.md del repo para el cambio de metodología.
**Rama:** `t510u-cad-proxies` · repo mesa-macro-fx · PR sin fusionar. Coste cero (Valet y StatCan). Pesos del régimen sin cambios (BC 0,45 · tipos 0,25 · fiscal 0,20 · banca 0,10).
**Refresco:** `--lane all --backfill` con datos reales y sin fixtures el 5-dic-2026 (WAT), y después `--lane all`. `data/mesa` no se toca.

## 1. Series añadidas

| Capa | Serie | Código | Frecuencia | Calendario real |
|---|---|---|---|---|
| 1 | Saldos de liquidación totales (Lynx + RTR) | TOTAL_SETTLEMENT_BALANCES | diaria | boc_settlement_t0 |
| 1 | Saldos en Lynx | ACTUAL | diaria | boc_settlement_t0 |
| 1 | Saldos en RTR | REAL_TIME_RAIL_AMOUNT | diaria | boc_settlement_t0 |
| 1 | OR / ORR (ya descargadas, ahora visibles) | SPRA_OUT / SRA_OUT | diaria | boc_settlement_t0 |
| 2 | Caja del Tesoro fuera del BoC | GOCCADDEPAP | semanal (mié, pub. +2 d) | boc_weekly_goccaddep_ap |
| 2 | Caja total del Tesoro | GOCCADDEPTOT | semanal | boc_weekly_b2 |
| 2 | Deuda en manos del BoC / cuentas del Gobierno / público | DTBOCTOTUAW / DTGOCTOTUAW / DTGPTOTUAW (G4_WEEKLY) | semanal | boc_weekly_b2 |
| 2 | Repos RG vivos; variación neta diaria = colocado − vencido | rg_am_outstanding / rg_am_net_daily (AUC_RGAM_RESULTS) | diaria | derivadas, no votan |
| 3-A | Prime; hipotecas 1/3/5 años; depósito 5 años; GIC 1/3/5 años | V80691311 · V80691333/34/35 · V80691336 · V80691339/40/41 | semanal | boc_weekly_posted_rates |
| 4 | Letras 1, 6 y 12 meses | TB.CDN.30D.MID · TB.CDN.180D.MID · TB.CDN.1Y.MID | diaria | boc_daily_t1 |
| 4 | Tipo de financiación overnight (contraste de CORRA) | CL.CDN.MOST.1DL (V39050) | diaria | boc_daily_t2 |
| 4 | Banda operativa | OPERATING.BAND.LO (V39076) / HI (V39077) | escalón | boc_step_band |
| 4 | «Presión repo CAD overnight» | CORRA − objetivo (pb), dispersión p95 − p5 (pb), CORRA_TOTAL_VOLUME | diaria | derivadas |

- GOCCADDEPBOC ≡ V36628 (nota 1 de https://www.bankofcanada.ca/?p=194262 y valores idénticos el 11, 18 y 25-nov: 28 671 · 24 991 · 23 256). No se descarga; la equivalencia queda anotada en `config/cad.json` (`government_account_cb.equivalent_ids`).
- **Antidoble conteo:** en el régimen fiscal solo vota V36628. GOCCADDEPAP, GOCCADDEPTOT, G4 y las subastas RG llevan `regime_vote=false`.
- **Ruptura RTR:** el total incluye RTR desde 2026-11-04 (primera observación de REAL_TIME_RAIL_AMOUNT). Está marcada en `central_bank.json` (`series_v04.settlement_total.break`, `history_daily.break`), en el panel y en el archivo `history/cad/TOTAL_SETTLEMENT_BALANCES.csv` (columna `composition`: lynx | lynx+rtr). No se empalma con la serie antigua de solo Lynx.
- **Preliminar → definitivo:** el dato del día se guarda como `preliminary`; el primer refresco de un día posterior lo sustituye por el definitivo y deja el registro en `revisions.json` (`kind: preliminar→definitivo`, también cuando se confirma sin cambio).

## 2. Series retiradas (CSV en `history/cad/_retiradas/`, no se borran)

| Serie | Claves | Motivo |
|---|---|---|
| V36811 | fiscal.government_deposits_banks · banking.deposits_government | mensual; la sustituyen GOCCADDEPAP / GOCCADDEPTOT y los repos RG |
| V36691 | banking.reserves_on_bank_books | mensual; la sustituye TOTAL_SETTLEMENT_BALANCES; V36636 semanal se queda como control |
| V36875 | banking.borrowings_interbank | **mal identificada:** en C2 es «Deposits of banks» dentro del negocio en moneda extranjera con residentes, no el interbancario en CAD. La sustituyen CORRA − objetivo y la dispersión de CORRA |

V36811 también sale de `ingest/calibrate.py`.

## 3. Mantenidas como referencia mensual (bloque B; desde el t511u votan con 0,15 dentro de la capa)

V36852 (activos de la banca) · V41552773 (depósitos del público) · v1304432223 (crédito a empresas) · v1231415582 (crédito a hogares) · V36717 (préstamos personales). Se muestran con su fecha real (sep-2026), la etiqueta «mensual · referencia» y la fecha de publicación real (`releaseTime` de StatCan WDS). Nunca se repiten ni se interpolan.
Estado de volumen publicado en `data/cad/banking.json` (`derived.volume_confirmation`) y en `data/cad/agent.json` (`banking_volume_confirmation`): ver punto 11 (con las 4 series y los 4 estados del t511u).

**Estado actual (t511u):** SIN CONTRADICCIÓN (precio ESTABLE; volumen ESTABLE, 2 ACELERA / 2 FRENA de 4). **Nota sobre TRANSMISION_DIVERGENTE:** la bandera se publica en `banking.signals.flags` (y la confianza en `banking.signals.confidence`). La entrada de `orthogonal_flags` en la config es solo descriptiva: el motor no lee `orthogonal_flags`.

## 4. Reglas del bloque A y del bloque B (decididas por Sander, t511u 5-dic-2026)

1. **Regla de precio del bloque A: APROBADA.** Cada uno de los 8 tipos publicados frente a su valor de hace 28 días; mayoría estricta de los válidos (mínimo 4) → RELAJA (verde, +1,0), ENDURECE (rojo, −1,5) o ESTABLE (amarillo, 0). Escrita en `config/cad.json` (`blocks.banking.derived.transmission_signal.rule`), en `ingest/blocks.py` (`TRANSMISSION_PRICE_RULE`) y en CALIBRACION_CAD.md. Ya no lleva marca de pendiente. La capa banca pasa de GREEN a YELLOW: Sander lo da por correcto.
2. **Cuatro estados** (`confirm_state`, para todas las divisas): CONFIRMA solo si precio y volumen van en el mismo sentido (RELAJA + ACELERA o ENDURECE + FRENA) · SIN CONTRADICCIÓN si uno de los dos es ESTABLE (sin bandera ni bajada de confianza, no se presenta como confirmación) · CONTRADICE (sentido opuesto → `TRANSMISION_DIVERGENTE` y confianza −1 nivel, sin cambiar la dirección) · SIN DATO NUEVO.
3. **Volumen del bloque B con 4 series:** crédito a empresas, crédito a hogares, préstamos personales y depósitos del público; mayoría 3 de 4. V36852 se muestra con su fecha y la nota «anomalía en la fuente (StatCan/Valet), no entra en el cálculo».
4. **Mezcla dentro de la capa (punto 8):** banca = 0,85 × bloque A + 0,15 × bloque B (ACELERA +1 · FRENA −1 · ESTABLE 0); B vota solo si sus 4 series están al día con su calendario StatCan/Valet, si no su 0,15 vuelve a A. `config/cad.json` `blocks.banking.layer_mix`.

L6: ver punto 11.

## 5. Verificación de series (fuente primaria, 5-dic-2026)

| Series | URL | Resultado el 5-dic-2026 |
|---|---|---|
| GOCCADDEPAP / TOT / BOC | https://www.bankofcanada.ca/valet/observations/group/GOCCADDEP_WEEKLY/json | AP hasta 2-dic (6 000) · BOC hasta 25-nov · TOT hasta 18-nov (40 491) |
| G4_WEEKLY | https://www.bankofcanada.ca/valet/observations/group/G4_WEEKLY/json | las 3 series con dato del 25-nov |
| TOTAL_SETTLEMENT_BALANCES, ACTUAL, REAL_TIME_RAIL_AMOUNT | https://www.bankofcanada.ca/valet/observations/group/SETTLEMENT_BALANCES/json | total del 4-dic = 86 382 (coincide con el dato citado en la orden) |
| V80691311, V80691333-36, V80691339-41 | https://www.bankofcanada.ca/valet/observations/group/CHARTERED_BANK_INTEREST/json | dato del 2-dic, publicado el 3-dic |
| TB.CDN.30D/180D/1Y.MID | https://www.bankofcanada.ca/valet/observations/TB.CDN.30D.MID/json (y 180D, 1Y) | dato del 3-dic |
| CL.CDN.MOST.1DL | https://www.bankofcanada.ca/valet/observations/CL.CDN.MOST.1DL/json?recent=4 | último dato 2-dic (2,5393); descripción: tipo overnight colateralizado, encuesta del BoC (V39050) |
| OPERATING.BAND.LO / HI | https://www.bankofcanada.ca/valet/observations/OPERATING.BAND.LO/json | 2,45 / 2,75 vigentes desde 2026-10-29 (V39076 / V39077); coinciden con el corredor calculado |
| V36852 y bloque B | https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods | dato sep-2026, publicado 2026-11-20 (créditos 19-nov) |
| Receiver General | https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/sqt-dcb/sqt-dcb.csv y https://open.canada.ca/data/api/action/package_show?id=477bf61b-e764-4f24-8a8a-687a5755002e | Last-Modified 3-dic-2026; llega al 1-dic; frecuencia declarada P1M |

## 6. Tablas por capa (estado a 5-dic-2026, tras el refresco completo y las decisiones t511u)

### Capa 1 · Banco central

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación | Estado |
|---|---|---|---|---|---|---|
| total_assets | V36610 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| reserves | V36636 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| government_account | V36628 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| reverse_repo | V1203435186 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| sovereign_bonds | V36613 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| bills | V36612 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| mortgage_bonds | V1038114416 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| liquidity_repos | V44201362 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| emergency_lending | V36634 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| notes_in_circulation | V36625 | BoC Valet | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| settlement_actual | BoC:market-operations-indicators:settlement_actual | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| ind_term_repos | BoC:market-operations-indicators:ind_term_repos | BoC Valet | daily | 2026-12-07 | 2026-12-07 | FRESCA |
| ind_securities_lending | BoC:market-operations-indicators:ind_securities_lending | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| settlement_total | TOTAL_SETTLEMENT_BALANCES | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| settlement_rtr | REAL_TIME_RAIL_AMOUNT | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| ind_or | SPRA_OUT | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| ind_orr | SRA_OUT | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |

### Capa 2 · Tesoro / fiscal

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación | Estado |
|---|---|---|---|---|---|---|
| rg_closing_balance | RG:Closing-Cash-Balance | BoC Valet / PSPC open.canada.ca | monthly batch (PSPC) | 2026-12-01 | — | REFERENCIA (mensual) |
| rg_term_deposits | RG:Term-Deposit-Outstanding | BoC Valet / PSPC open.canada.ca | monthly batch (PSPC) | 2026-12-01 | — | REFERENCIA (mensual) |
| rg_prudential_fund | RG:Prudential-Liquidity-Fund | BoC Valet / PSPC open.canada.ca | monthly batch (PSPC) | 2026-12-01 | — | REFERENCIA (mensual) |
| government_account_cb | V36628 | BoC Valet / PSPC open.canada.ca | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| treasury_cash_outside_boc | GOCCADDEPAP | BoC Valet / PSPC open.canada.ca | weekly | 2026-12-02 | 2026-12-04 | FRESCA |
| treasury_cash_total | GOCCADDEPTOT | BoC Valet / PSPC open.canada.ca | weekly | 2026-11-18 | 2026-11-27 | STALE |
| debt_held_boc | DTBOCTOTUAW | BoC Valet / PSPC open.canada.ca | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| debt_held_goc | DTGOCTOTUAW | BoC Valet / PSPC open.canada.ca | weekly | 2026-11-25 | 2026-12-04 | FRESCA |
| debt_held_public | DTGPTOTUAW | BoC Valet / PSPC open.canada.ca | weekly | 2026-11-25 | 2026-12-04 | FRESCA |

### Capa 3 · Transmisión y crédito bancario

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación | Estado |
|---|---|---|---|---|---|---|
| prime | V80691311 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| mortgage_1y | V80691333 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| mortgage_3y | V80691334 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| mortgage_5y | V80691335 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| deposit_5y | V80691336 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| gic_1y | V80691339 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| gic_3y | V80691340 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| gic_5y | V80691341 | BoC Valet (A) / StatCan WDS (B) | weekly | 2026-12-02 | 2026-12-03 | FRESCA |
| bank_assets | V36852 | BoC Valet (A) / StatCan WDS (B) | monthly | 2026-09-01 | 2026-11-20 | REFERENCIA (anomalía en la fuente, no entra en el cálculo) |
| deposits_public | V41552773 | BoC Valet (A) / StatCan WDS (B) | monthly | 2026-09-01 | 2026-11-20 | REFERENCIA (mensual) |
| business_loans | v1304432223 | BoC Valet (A) / StatCan WDS (B) | monthly | 2026-09-01 | 2026-11-19 | REFERENCIA (mensual) |
| household_credit | v1231415582 | BoC Valet (A) / StatCan WDS (B) | monthly | 2026-09-01 | 2026-11-19 | REFERENCIA (mensual) |
| household_loans_banks | V36717 | BoC Valet (A) / StatCan WDS (B) | monthly | 2026-09-01 | 2026-11-20 | REFERENCIA (mensual) |

### Capa 4 · Tipos y mercado monetario

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación | Estado |
|---|---|---|---|---|---|---|
| policy_rate | V39079 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| overnight_rate | AVG.INTWO | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bill_3m | TB.CDN.90D.MID | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bond_2y | BD.CDN.2YR.DQ.YLD | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bond_10y | BD.CDN.10YR.DQ.YLD | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_volume | CORRA_TRIMMED_VOLUME | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_p95 | CORRA_RATE_AT_PERCENTILE_95 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bank_rate | V39078 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bond_5y | BD.CDN.5YR.DQ.YLD | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_total_volume | CORRA_TOTAL_VOLUME | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_p5 | CORRA_RATE_AT_PERCENTILE_5 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_p25 | CORRA_RATE_AT_PERCENTILE_25 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_p75 | CORRA_RATE_AT_PERCENTILE_75 | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| corra_compounded_index | CORRA.COMPOUNDED.INDEX | BoC Valet | daily | 2026-12-04 | 2026-12-04 | FRESCA |
| bill_1m | TB.CDN.30D.MID | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bill_6m | TB.CDN.180D.MID | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| bill_1y | TB.CDN.1Y.MID | BoC Valet | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| overnight_mm_financing | CL.CDN.MOST.1DL | BoC Valet | daily | 2026-12-02 | 2026-12-04 | FRESCA |
| band_low | OPERATING.BAND.LO | BoC Valet | daily | 2026-10-29 | 2026-10-29 | FRESCA |
| band_high | OPERATING.BAND.HI | BoC Valet | daily | 2026-10-29 | 2026-10-29 | FRESCA |
| deposit_rate | derived:V39079−0.05 | BoC Valet | daily | 2026-12-03 | — | DERIVADA |

### STALE y causas

| Serie | Causa | Arreglo |
|---|---|---|
| fiscal.treasury_cash_total (GOCCADDEPTOT) | **La fuente aún no ha publicado.** Valet tiene hasta el 18-nov mientras GOCCADDEPBOC y GOCCADDEPAP ya tienen el 25-nov: esta serie sale una semana más tarde. | No se rellena ni se reconstruye con BOC + AP. Se refresca sola cuando Valet publique. Anotado en config. |

CL.CDN.MOST.1DL queda **FRESCA** con `boc_daily_t2`: dato 2-dic, publicado el 4-dic, próxima el 7-dic. Valet la publica a T+2 hábiles (el viernes 4-dic el último dato era el 2-dic); con el calendario genérico T+1 salía STALE.
`ind_term_repos` lleva fecha 7-dic porque es una operación programada; ya venía así de antes.

## 7. Diagnósticos del punto 6 (solo diagnóstico, nada aplicado)

### 6.1 Daily Cash Balance del Receiver General
- El catálogo de open.canada.ca declara hoy frecuencia **P1M** (mensual), no trimestral. El CSV actual tuvo Last-Modified el 3-dic-2026 y llega al 1-dic. La tanda anterior (commit del 4-nov) llegaba al 2-nov. Conclusión: se publica en **tanda mensual**, no en cadencia diaria ni semanal fiable.
- **Causa del salto del 25-nov:** el saldo a plazo del CSV (23 000 M) coincide día a día con el stock vivo reconstruido de las subastas RG (`rg_am_outstanding`). El 23 000 = 7 000 (colocados el 24-nov, vencen el 26) + 9 000 + 7 000 (colocados el 25-nov). GOCCADDEPAP (7 000) deja fuera los 16 000 colocados el 25-nov. El 18-nov y el 2-dic las dos fuentes coinciden. La diferencia está en el lado de Valet y la causa no puede confirmarse con datos públicos.
- **Propuesta (sin aplicar, a decidir por Sander):** alimentar `rg_term_deposits` con el stock vivo de AUC_RGAM (diario y verificable) y dejar el CSV mensual como referencia con su fecha real.

### 6.2 V36852 (−35 % de ago a sep)
- No es revisión: los valores son idénticos en los archivos del 4-nov y del 22-nov. No es cambio de definición: StatCan 10-10-0109, miembro 93 «Canadian dollar assets, total», publicado el 2026-11-20.
- Oscila ±25–35 % durante todo el año (may 3 965 745 · jun 3 501 706 · jul 4 370 481 · ago 5 293 478 · sep 3 444 670) mientras los depósitos del público suben un 0,35 % m/m. Apunta a una anomalía de la propia fuente.
- **Propuesta (sin aplicar):** marcar la flag `degradada` de V36852 en el bloque B y excluirla del voto de volumen; hoy empuja el voto a FRENA (3 de 5 votan FRENA). **No aplicada.**

### Diagnóstico adicional
- **rates.deposit_rate:** es una serie derivada (`V39079 − 0,05`, tipo de depósito = objetivo − 5 pb desde 2025-01-30). Equivale a OPERATING.BAND.LO (V39076), una serie de escalón: cambia solo en fechas de decisión, no tiene frecuencia propia.
- **fiscal.rg_closing_balance / rg_term_deposits / rg_prudential_fund:** CSV de PSPC en tanda mensual (6.1), estado `source_current`, sin fecha de publicación por observación.

## 8. Propuestas del t510u y su resolución (t511u)

1. Punto 6.1 (RG): **decidido** → el CSV RG pasa a «mensual · referencia» con voto 0,15 (punto 11).
2. Punto 6.2 (V36852): **decidido** → solo informativa, fuera del cálculo de volumen.
3. Tarjeta TARGET: **decidido** → retirada (punto 11).
4. `orthogonal_flags` no lo lee el motor: `TRANSMISION_DIVERGENTE` se publica en `banking.signals.flags`. Sigue como propuesta.

## 9. Tests

| Test | Líneas | Cambio | Motivo |
|---|---|---|---|
| `ingest/tests_cad_deposits_government_next_pub.py` | 1-10 (docstring), 27-60 (los tres tests) | Se comprueba que V36811 ya no está en fiscal ni en banking ni en el panel, y que la próxima publicación oficial (26-dic) y la fecha 2026-09-01 están en `deposits_public` (V41552773, mismo calendario StatCan/C2) | `government_deposits_banks` y `deposits_government` se retiran por la orden. Se mantienen las mismas comprobaciones de fecha y de pintado. |
| `ingest/tests_cad_source_current_schema.py` | 40 y 44 | `government_deposits_banks` → `rg_closing_balance` | V36811 retirada; sigue validando el esquema con estado `source_current`. |
| `ingest/tests_cad_t510u_proxies.py` (nuevo) | — | 83 comprobaciones: retiradas, series nuevas, calendarios, reglas A/B, CONTRADICE → bandera y confianza, vintages, ruptura RTR, pesos | Cobertura nueva. |

Ningún otro test existente se modificó. `bash tools/smoke.sh`: mismas 26 comprobaciones que main; solo falla `tests_v04` (preexistente en main, "maturity calendar is strictly ahead"), sin empeorar nada.

Cambios del t511u en tests:

| Test | Líneas | Cambio | Motivo |
|---|---|---|---|
| `ingest/tests_cad_deposits_government_next_pub.py` | 39-41 | `regime_vote is False` → `regime_vote == "bloque B (0.15)"` | Decisión 8: lo mensual vota con poco peso, solo agregado en el bloque B |
| `ingest/tests_cad_t510u_proxies.py` (nuevo en este PR) | test_config, test_price_volume_rules, test_contradice_lowers_confidence, test_outputs, test_l6_condition (nuevo) | 4 estados, mezcla 0,85/0,15, V36852 fuera, TARGET retirada, L1/L2/L6, RG mensual, derivados que no votan | Decisiones t511u |

**Test que dependa de L6:** ningún test existente lo referencia. La cobertura de L6 está en `tests_cad_t510u_proxies.py`: `test_config` (condiciones y `min: 2`) y `test_l6_condition` (evaluación de `banking.volume_confirmation == CONTRADICE`).
`tests_v04` no se arregla en este PR (orden t511u); queda como tarea aparte con su diagnóstico.

## 10. Fuera de alcance / sin tocar
`run.py` de la raíz, pesos del régimen, `data/mesa`, FORECAST_SETTLEMENT_BALANCES, TARGET, LVTS, F11–F14, B3_WEEKLY, CDOR y los tipos efectivos semanales (no usados).

## 11. Decisiones de Sander t511u (5-dic-2026), aplicadas en la misma rama

**Autoriza:** Sander, propietario. Revisado por Claude.

1. **Regla de precio A aprobada:** ver punto 4.
2. **Cuatro estados:** CONFIRMA · SIN CONTRADICCIÓN · CONTRADICE · SIN DATO NUEVO. Hoy en banca: **SIN CONTRADICCIÓN**, texto «volumen de crédito (referencia mensual de septiembre de 2026): SIN CONTRADICCIÓN con la transmisión por precio (no es confirmación)». Publicado en `banking.json` y `agent.json`.
3. **CSV del Receiver General → «mensual · referencia»:** `rg_closing_balance`, `rg_term_deposits` y `rg_prudential_fund`; estado de 4 estados frente a la lectura semanal de V36628 (`fiscal.derived.rg_monthly_confirmation`). Hoy: **CONFIRMA** (V36628 semanal INYECTA; saldos RG −5 517 M en 28 días = INYECTA).
   - **Derivados diarios que votaban y se han quitado:**
     - (a) La puntuación de la capa fiscal (`fiscal.signals.score`, que entra en la puntuación compuesta con peso 0,20) salía del z del derivado diario `fiscal_flow_proxy_daily` = −diff(rg_closing_balance + rg_term_deposits). Ahora sale de V36628 + RG mensual.
     - (b) Los escenarios **L1** «CAD Liquidity Tightening» y **L2** «Silent Fiscal Easing» tenían la condición `fiscal.fiscal_flow_7d_cum` (derivado diario del CSV). Se quitó: L1 queda con `rates.overnight_minus_policy_bps level >= WATCH` (requerida) y `central_bank.reserves_wow_pct <= p20`, `min: 2`. L2 queda con `regime.fiscal == INJECTION` (requerida), `rates.overnight_minus_policy_bps <= 0` y `central_bank.reserves level == SAFE`, `min: 2`.
   - `reserve_impact_daily`, `fiscal_flow_proxy_daily`, `fiscal_flow_zscore`, `fiscal_flow_7d_cum` y `fiscal_regime` se siguen mostrando con `regime_vote=false`.
   - El z del CSV se conserva solo como componente de la sombra v0.4 (`components_v04.fiscal_flow_z`), que no vota.
   - El régimen fiscal confirmado del motor ya era v0.4 `govt_delta` (V36628) y no cambia.
   - Los repos RG vivos siguen como complemento diario a la vista.
   - **Salto del 25-nov:** el saldo a plazo del CSV (23 000 M) coincide con el stock de las subastas RG; **GOCCADDEPAP (7 000 M) deja fuera los 16 000 M colocados ese día** (9 000 + 7 000). El 18-nov y el 2-dic coinciden.
4. **V36852 solo informativa:** fuera del cálculo de volumen. Mayoría 3 de 4 con las otras 4 series; nota visible «anomalía en la fuente (StatCan/Valet), no entra en el cálculo». Si StatCan la corrige, se avisa a Sander.
5. **TARGET retirada:** `central_bank.series_v04.settlement_target` fuera de config, del panel y de la lista de STALE. Su columna de `market_ops_indicators.csv` (vacía en todo el archivo, 0 de 64 filas con dato) está en `history/cad/_retiradas/settlement_target.csv`, con la nota «muerta desde 2020» en el README de `_retiradas/`.
6. **L6 «Transmission Break»:** la tercera condición `banking.deposits_public mom_pct zscore <= -1` pasa a `banking.volume_confirmation == CONTRADICE`. Las otras dos condiciones y `min: 2` no cambian. El motor (`engine._resolve_condition`) evalúa ahora `<ruta> == CONFIRMA|CONTRADICE` sobre `state` (SIN DATO NUEVO = sin dato).
7. **Verificación directa** (consulta aparte del refresco, 5-dic-2026 21:58 WAT):

| URL | HTTP | Último dato |
|---|---|---|
| https://www.bankofcanada.ca/valet/observations/group/G4_WEEKLY/json?recent=3 | 200 | 2026-11-25 · DTBOCTOTUAW 149 626 · DTGOCTOTUAW 1 000 · DTGPTOTUAW 1 489 008 |
| https://www.bankofcanada.ca/valet/observations/group/SETTLEMENT_BALANCES/json?recent=3 | 200 | 2026-12-04 · TOTAL_SETTLEMENT_BALANCES 86 382 · ACTUAL 86 379 · REAL_TIME_RAIL_AMOUNT 3 (fila 2026-12-07 solo TERMREPOS 0,0, operación programada) |

   **Dónde corre el refresco automático del CAD** (inspección de solo lectura en el VPS con enzo-ops, sin sudo y sin cambiar nada):
   - **Solo en GitHub Actions**, workflow `refresh.yml` («refresh-cad»), con cuatro crons en UTC:
     - semanal, viernes 19:00;
     - diario, lunes a viernes 21:30;
     - mensual, lunes 06:00;
     - backfill, el día 1 a las 05:00.
   - **En el VPS no hay ningún cron ni timer que refresque el CAD.**
     - Los timers g8-* del VPS son de otros feeds, del pipeline y de la operación.
     - `g8-repo-sync` (cada hora en :50) sincroniza solo g8-macro-pipeline, no mesa-macro-fx.
     - El único CAD presente en el VPS es la copia de trabajo de `g8-mesa-digest` (`<srv>/`…/mesa-digest/data/cad, lunes a sábado 06:00; `regime.json` generado el 2026-12-05 a las 03:00 UTC).
     - No se encontró en el VPS ningún servidor web que sirva el dashboard Mesa Macro.
   - **Conclusión:** tras fusionar, el refresco llega al dashboard que sale del repo en GitHub. **No está comprobado que llegue a un dashboard del VPS:** hoy no existe en el VPS ninguna vía de refresco ni de sincronización de mesa-macro-fx. Queda avisado a Sander antes de fusionar.
8. **Lo mensual vota con poco peso:**
   - Banca = 0,85 × A + 0,15 × B; fiscal = 0,85 × V36628 + 0,15 × CSV RG. En los dos casos el componente mensual vota solo si está al día con su calendario; si no, su 0,15 vuelve al semanal. Está en `config/cad.json` (`layer_mix`) y en CALIBRACION_CAD.md.
   - Lectura semanal de V36628 = z de −Δ s/s (±2); ≥ 0,5 INYECTA, ≤ −0,5 DRENA (umbral de bloque ±0,5).
   - Lectura mensual RG = Δ a 28 días de saldo en el BoC + depósitos a plazo: baja = +1, sube = −1, |Δ| < 2 % del nivel = 0. Umbrales aprobados por Sander en el t513u (`FISCAL_DIR_Z`, `FISCAL_RG_STABLE_PCT`).
   - Pesos entre capas sin cambios (0,45 · 0,25 · 0,20 · 0,10).

**Resultados que cambian con el t511u** (refresco del 5-dic):

| | Antes (t510u) | Ahora (t511u) |
|---|---|---|
| Banca | YELLOW 0,0 · CONFIRMA (5 series, FRENA) | YELLOW 0,0 = 0,85 × 0 + 0,15 × 0 · SIN CONTRADICCIÓN (4 series: 2 ACELERA / 2 FRENA → ESTABLE) |
| Fiscal (puntuación de capa) | 2,0 (z del CSV diario) | 0,8725 = 0,85 × 0,85 (V36628) + 0,15 × 1 (RG INYECTA) · INJECTION · RG CONFIRMA |
| Compuesta (weighted_score) | 0,78 | 0,554 |
| Régimen general | FLOOR_FRICTION | FLOOR_FRICTION (sin cambio); fiscal v0.4 INJECTION y BC INJECTION sin cambio |
| Escenarios | — | L2 activo; L1 y L6 inactivos |

## 12. Decisiones de Sander t513u (5-dic-2026)

**Autoriza:** Sander, propietario. Revisado por Claude.

1. **Umbrales fiscales aprobados:**
   - V36628: z de −Δ semanal ≥ 0,5 → INYECTA; ≤ −0,5 → DRENA; si no, ESTABLE. El signo es correcto: si baja la caja del Gobierno en el BoC, entra liquidez.
   - CSV RG: |Δ 28 días| < 2 % del nivel → ESTABLE.
   - Están en `config/cad.json` (`blocks.fiscal.thresholds_t513u`), en `ingest/blocks.py` (`FISCAL_DIR_Z`, `FISCAL_RG_STABLE_PCT`) y en CALIBRACION_CAD.md.
2. **CONTRADICE fiscal lleva bandera.** Regla general `<CAPA>_DIVERGENTE` para cualquier capa con referencia B. `FISCAL_DIVERGENTE` va en `fiscal.signals.flags` y en `fiscal.derived.rg_monthly_confirmation.flag`, y baja un nivel la confianza de la capa (`confidence_base` → `confidence`) sin cambiar su dirección. Cubierto en `ingest/tests_cad_t510u_proxies.py` (`test_fiscal_divergente`).
3. **Derivados diarios del CSV fuera del voto** (fiscal y L1/L2): aprobado.
4. **PR #18** (tests_v04) fusionado en main como `9f1ac284`. Se trae a esta rama con un merge normal, sin rebase. Pendientes anotados sin tocar: el `FileNotFoundError` del test GBP (`fixtures/gbp/boe_str_by_operation.csv`, ya en main) y `tests_eu_esm` en rc 1 (igual que en main).
5. **VPS:** el refresco sigue en GitHub Actions y el dashboard se publica desde ahí. Los bots del VPS leerán la web y los JSON publicados. No se monta nada en el VPS.
