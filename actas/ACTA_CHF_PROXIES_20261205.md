# Acta CHF · orden base de 5-dic-2026

Ejecución local de 7-dic-2026 con fuentes oficiales. Decisiones de t571u aplicadas a la orden base y a t569u.

## Diagnóstico y cambios

1. Los cinco tipos administrativos del SNB siguen la edición de su fuente. El cubo histórico semanal cierra el viernes y publica el lunes a las 10:00. El fichero vivo aporta el tipo administrativo del día y SARON con un día hábil de retraso. Las dos historias se combinan en memoria. [Histórico](https://data.snb.ch/api/cube/snbgwdzid/data/csv/en) · [Fichero vivo](https://www.snb.ch/public/rates/interestRates.xlsx).
2. `zirepo` publica una edición mensual con filas diarias. La edición comprobada de 23-nov-2026 llega al 13-nov. `rendoblid` y `rendoblim` quedaron fuera del universo de fuentes activas. La curva usada es NSS. `babilpobm` sigue publicando datos con perspectiva de la oficina nacional. [zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) · [NSS](https://data.snb.ch/en/topics/ziredev) · [Balance bancario](https://data.snb.ch/api/cube/babilpobm/data/csv/en).
3. Se archivaron en `history/chf/_retiradas/` los CSV de `snbbipo:GB`, base mensual histórica `snbmoba:N0` y `zimoma:EG3M`. N2 es la base de utilización; el histórico existente estaba bajo N0 por equivalencia verificada en el punto 0. La base semanal usa la media de GI del mes y los billetes publicados. GI es media semanal.
4. La serie filtrada de subastas de 80–100 días se comparte entre Tesoro y Tipos. El Excel publica fracciones de uno; el resultado se multiplica por 100. La última subasta del tramo observada fue la del 1-dic-2026, 91 días, −0,0237 %. Se guarda la liquidación por separado. [Resultados EFV](https://www.efv.admin.ch/en/data-publications).
5. La facilidad de escasez se identifica por el precio especial del SNB. La serie GD describe préstamos garantizados. La serie FRGSF usa sus ceros publicados; las ausencias de filas CP de `gmges` se retienen. GSGSF trae 94 observaciones explícitas de cero entre enero de 2019 y octubre de 2026. La última fila mensual con operaciones CP en el histórico termina en septiembre de 2022. [Balance SNB](https://data.snb.ch/api/cube/snbbipo/data/csv/en) · [gmges](https://www.snb.ch/dam/jcr:dd367aa2-9c2f-41c1-be62-9c50d61c52c1/gmges.en.xlsx).
6. El bloque de operaciones en CHF publica CT, CP, términos y precios. Los datos de Bills separan 28 días de vencimientos largos. La comprobación del 3-dic da −0,019 % frente a −0,04 % de SARON y +2,1 pb de diferencial. El calendario de vencimientos lleva fechas e ISIN. [Operaciones del SNB](https://marketoperations.snb.ch/en/documentation) · [Calendario de Bills](https://marketoperations.snb.ch/en/snb-bills).
7. Se eliminaron los indicadores y la bandera que atribuían compras de divisas a movimientos de GI. La referencia oficial trimestral procede de `snbfxtr`. Se retiró `net_liquidity`. UEB permanece como mezcla de Confederación, extranjeros y otros. [Depósitos a la vista](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) · [Operaciones en divisas](https://data.snb.ch/api/cube/snbfxtr/data/csv/en).
8. Se reprodujeron cinco validaciones y se activaron las aproximaciones. Los resultados, meses de fallo, reglas A+B y cortes propuestos constan en [CALIBRACION_CHF.md](../CALIBRACION_CHF.md). El test de holgura fija RP36 del interés de noviembre en 20-ago..19-sep.
9. Los escenarios L1 y L2 consultan el estado confirmado de la capa del banco central. L3 usa el diferencial diario frente al tipo, L4 usa el estado de financiación con todas sus puertas y L5 usa la confirmación fiscal B junto al régimen. L6 conserva la curva diaria. Las condiciones no consultan directamente observaciones mensuales ni trimestrales.
10. Calendarios de operaciones leídos de SNB y EFV. El comunicado de política del 10-dic figura a las 09:30 CET y la rueda de prensa a las 10:00 CET. [Agenda SNB](https://www.snb.ch/en/services-events/digital-services/event-schedule) · [Calendario EFV](https://www.efv.admin.ch/en/data-publications).

## Inventario de la ejecución

Las tablas muestran la fecha de publicación registrada en el JSON. Una celda «Pendiente» indica que la fuente no proporcionó esa fecha de forma comprobada al generador. El código conserva la fecha de observación.

### Banco central

| Serie | Código | Fuente | Frecuencia | Última observación | Publicación | Estado |
|---|---|---|---|---|---|---|
| sight_deposits_domestic_weekly | `snbgwdchfsgw:GI` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| sight_deposits_total_weekly | `snbgwdchfsgw:TG` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| other_sight_deposits_weekly | `snbgwdchfsgw:UEB` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| min_reserve_sight_deposits | `snbgwdmigirow:GU` | [SNB snbgwdmigirow](https://data.snb.ch/api/cube/snbgwdmigirow/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| min_reserve_requirement | `bamire:TB,GA` | [SNB bamire](https://data.snb.ch/api/cube/bamire/data/csv/en) | monthly | 2026-09-30 | 2026-11-23 | REFERENCIA |
| policy_rate | `snbrates:SNBLZ` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| rate_up_to_threshold | `snbrates:SNBGIRO1` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| rate_above_threshold | `snbrates:SNBGIRO2` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| threshold_factor | `snbrates:SNBFBF` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| special_rate | `snbrates:Sondersatz` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| fx_investments | `snbbipo:D` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| total_assets | `snbbipo:T0` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| banknotes | `snbbipo:N` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| sight_deposits_foreign | `snbbipo:GBI` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| snb_bills | `snbbipo:ES` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| absorbing_repos | `snbbipo:VRGSF` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| supplying_repos | `snbbipo:FRGSF` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| secured_loans | `snbbipo:GD` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| monetary_base | `snbgwdchfsgw:GI + snbbipo:N` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| fx_transactions_quarterly | `snbfxtr:T0` | [SNB snbfxtr](https://data.snb.ch/api/cube/snbfxtr/data/csv/en) | quarterly | 2026-06-30 | 2026-11-30 | REFERENCIA |
| bills_maturity_ladder | — | [publicación oficial](https://marketoperations.snb.ch/en/snb-bills) | event | — | Pendiente | REFERENCIA |
| mm_operations_absorbed_month | `gmges.xlsx: sum(Allocation) where SNB=CT` | Cálculo de capa | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| swap_balances_chf | `snbbipo:GSGSF` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| snb_bills_auction_month | `gmges.xlsx: SNB Bills rows (bids, allocation, yield)` | Cálculo de capa | monthly | 2026-10-22 | 2026-11-30 | REFERENCIA |
| reserve_compliance_monthly | `bamire:TB,EP` | [SNB bamire](https://data.snb.ch/api/cube/bamire/data/csv/en) | monthly | 2026-09-30 | 2026-11-23 | REFERENCIA |
| min_reserve_compliance_pct | `snbgwdmigirow:GU + bamire:TB\|GA` | [SNB snbgwdmigirow](https://data.snb.ch/api/cube/snbgwdmigirow/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| sight_deposits_wow | — | Cálculo de capa | weekly | 2026-12-04 | Pendiente | FRESCA |
| sight_deposits_4w_change | — | Cálculo de capa | weekly | 2026-12-04 | Pendiente | FRESCA |
| sight_deposits_13w_change_pct | — | Cálculo de capa | weekly | 2026-12-04 | Pendiente | FRESCA |
| excess_to_required_ratio | `snbgwdmigirow:GU + bamire:TB\|GA` | [SNB snbgwdmigirow](https://data.snb.ch/api/cube/snbgwdmigirow/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| threshold_utilisation | `snbgwdchfsgw:GI + snbgwdzid:FREI + bamire:TB\|GA` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| absorption_stock | — | Cálculo de capa | monthly | 2026-10-31 | Pendiente | FRESCA |
| bills_yield_minus_saron_bps | — | [publicación oficial](https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/snb_bills_res/publications0_en/snb_bills_res.n.pdf) | weekly | 2026-12-03 | Pendiente | FRESCA |
| balance_sheet_phase | — | Cálculo de capa | contexto | 2026-10-31 | Pendiente | REFERENCIA |
| snb_operations | — | [publicación oficial](https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/repo_conducted_operations/publications0_en/repo_conducted_operations.n.pdf) | daily | 2026-12-03 | 2026-12-04 | FRESCA |
| snb_bills_28d_yield | — | [publicación oficial](https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/snb_bills_res/publications0_en/snb_bills_res.n.pdf) | weekly | 2026-12-03 | 2026-12-04 | FRESCA |
| snb_bills_long_yield | — | [publicación oficial](https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/snb_bills_res/publications0_en/snb_bills_res.n.pdf) | weekly | 2026-12-03 | 2026-12-04 | FRESCA |
| direction_a | — | Cálculo de capa | contexto | 2026-12-04 | Pendiente | FRESCA |
| b_confirmation | — | Cálculo de capa | contexto | 2026-10-31 | Pendiente | REFERENCIA |
| mm_operations_supplied_month | `gmges.xlsx: sum(Allocation) where SNB=CP` | Cálculo de capa | — | 2022-09-30 | 2026-11-30 | RETENIDA: La edición mensual de gmges no contiene una fila CP para el mes publicado. |

### Tesoro

| Serie | Código | Fuente | Frecuencia | Última observación | Publicación | Estado |
|---|---|---|---|---|---|---|
| amounts_due_to_confederation | `snbbipo:VB` | [SNB snbbipo](https://data.snb.ch/api/cube/snbbipo/data/csv/en) | monthly | 2026-10-31 | 2026-11-30 | REFERENCIA |
| bond_auction_results | `resultate-anleihen.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | event | 2026-11-11 | 2026-11-11 | FRESCA |
| bonds_outstanding | `EFV:ausstehende-anleihen.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | monthly | 2026-11-30 | Pendiente | REFERENCIA |
| mmdrc_3m_auction_yield | — | [publicación oficial](https://www.efv.admin.ch/dam/en/sd-web/d9FElh8dV0db/resultate-gmbf.xlsx) | weekly | 2026-12-01 | 2026-12-01 | FRESCA |
| mmdrc_bid_to_cover | — | [publicación oficial](https://www.efv.admin.ch/dam/en/sd-web/d9FElh8dV0db/resultate-gmbf.xlsx) | weekly | 2026-12-01 | 2026-12-01 | FRESCA |
| bond_bid_to_cover | — | [EFV](https://www.efv.admin.ch/en/data-publications) | event | 2026-11-11 | 2026-11-11 | FRESCA |
| bond_own_holdings_share | — | [EFV](https://www.efv.admin.ch/en/data-publications) | event | 2026-11-11 | 2026-11-11 | FRESCA |
| fiscal_regime_score | — | Cálculo de capa | contexto | 2026-10-31 | Pendiente | FRESCA |
| mmt_note | — | Cálculo de capa | contexto | — | Pendiente | FRESCA |
| mmdrc_settled | `EFV:resultate-gmbf.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-03 | Pendiente | FRESCA |
| mmdrc_matured | `EFV:resultate-gmbf.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-03 | Pendiente | FRESCA |
| mmdrc_net_daily | `EFV:resultate-gmbf.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-07 | Pendiente | FRESCA |
| mmdrc_stock_daily | `EFV:resultate-gmbf.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-07 | Pendiente | FRESCA |
| bond_settled | `EFV:resultate-anleihen.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-11-25 | Pendiente | FRESCA |
| bond_own_retained | `EFV:resultate-anleihen.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-11-25 | Pendiente | FRESCA |
| coupons_market_paid | `EFV:ausstehende-anleihen.xlsx` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-10-26 | Pendiente | FRESCA |
| confed_issued_gross | `derived` | Cálculo de capa | daily | 2026-12-07 | Pendiente | FRESCA |
| confed_redeemed_gross | `derived` | Cálculo de capa | daily | 2026-12-07 | Pendiente | FRESCA |
| net_issuance_private_daily | `derived` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-07 | Pendiente | FRESCA |
| net_issuance_private_5d | `derived` | [EFV](https://www.efv.admin.ch/en/data-publications) | daily | 2026-12-07 | Pendiente | FRESCA |
| net_issuance_private_weekly | `EFV auction and outstanding workbooks` | [EFV](https://www.efv.admin.ch/en/data-publications) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| net_issuance_private_4w | `EFV auction and outstanding workbooks` | [EFV](https://www.efv.admin.ch/en/data-publications) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| net_issuance_private_13w | `EFV auction and outstanding workbooks` | [EFV](https://www.efv.admin.ch/en/data-publications) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| direction_a | — | Cálculo de capa | contexto | 2026-12-01 | Pendiente | FRESCA |
| b_confirmation | — | Cálculo de capa | contexto | 2026-10-31 | Pendiente | REFERENCIA |

### Transmisión bancaria

| Serie | Código | Fuente | Frecuencia | Última observación | Publicación | Estado |
|---|---|---|---|---|---|---|
| loans_domestic_total | `bakredinausbm:AV1,I,T1,F` | [SNB bakredinausbm](https://data.snb.ch/api/cube/bakredinausbm/data/csv/en) | monthly | 2026-09-30 | 2026-11-23 | REFERENCIA |
| mortgages_domestic | `bakredinausbm:AV1,I,H,F` | [SNB bakredinausbm](https://data.snb.ch/api/cube/bakredinausbm/data/csv/en) | monthly | 2026-09-30 | 2026-11-23 | REFERENCIA |
| other_loans_domestic | `bakredinausbm:AV1,I,T2,F` | [SNB bakredinausbm](https://data.snb.ch/api/cube/bakredinausbm/data/csv/en) | monthly | 2026-09-30 | 2026-11-23 | REFERENCIA |
| customer_deposits | `babilpobm:A40,T,T,PAS(VKE)` | [SNB babilpobm](https://data.snb.ch/api/cube/babilpobm/data/csv/en) | monthly | 2026-09-30 | Pendiente | REFERENCIA |
| bank_liquid_assets | `babilpobm:A40,T,T,AKT(FMI)` | [SNB babilpobm](https://data.snb.ch/api/cube/babilpobm/data/csv/en) | monthly | 2026-09-30 | Pendiente | REFERENCIA |
| due_to_banks | `babilpobm:A40,T,T,PAS(VBA)` | [SNB babilpobm](https://data.snb.ch/api/cube/babilpobm/data/csv/en) | monthly | 2026-09-30 | Pendiente | REFERENCIA |
| m1 | `snbmonagg:B,GM1` | [SNB snbmonagg](https://data.snb.ch/api/cube/snbmonagg/data/csv/en) | monthly | 2026-10-31 | 2026-11-23 | REFERENCIA |
| m2 | `snbmonagg:B,GM2` | [SNB snbmonagg](https://data.snb.ch/api/cube/snbmonagg/data/csv/en) | monthly | 2026-10-31 | 2026-11-23 | REFERENCIA |
| m3 | `snbmonagg:B,GM3` | [SNB snbmonagg](https://data.snb.ch/api/cube/snbmonagg/data/csv/en) | monthly | 2026-10-31 | 2026-11-23 | REFERENCIA |
| mortgage_rate_fixed_5y | `zikrepro:05Q,50` | [SNB zikrepro](https://data.snb.ch/api/cube/zikrepro/data/csv/en) | monthly | 2026-10-31 | 2026-12-01 | REFERENCIA |
| mortgage_rate_fixed_10y | `zikrepro:05Q,10` | [SNB zikrepro](https://data.snb.ch/api/cube/zikrepro/data/csv/en) | monthly | 2026-10-31 | 2026-12-01 | REFERENCIA |
| mortgage_rate_variable | `zikrepro:05Q,MV` | [SNB zikrepro](https://data.snb.ch/api/cube/zikrepro/data/csv/en) | monthly | 2026-10-31 | 2026-12-01 | REFERENCIA |
| mortgage_fixed_5y | `nss:J05M0 + zikrepro:05Q\|50` | [SNB NSS](https://data.snb.ch/en/topics/ziredev) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| mortgage_fixed_10y | `nss:J10M0 + zikrepro:05Q\|10` | [SNB NSS](https://data.snb.ch/en/topics/ziredev) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| domestic_bank_reserves | `snbgwdchfsgw:GI` | [SNB snbgwdchfsgw](https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en) | weekly | 2026-12-04 | 2026-12-07 | FRESCA |
| direction_a | — | Cálculo de capa | contexto | 2026-12-04 | Pendiente | FRESCA |
| b_confirmation | — | Cálculo de capa | contexto | 2026-10-31 | Pendiente | REFERENCIA |

### Tipos y mercado monetario

| Serie | Código | Fuente | Frecuencia | Última observación | Publicación | Estado |
|---|---|---|---|---|---|---|
| saron | `snbgwdzid:SARON` | [SNB snbgwdzid](https://data.snb.ch/api/cube/snbgwdzid/data/csv/en) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| policy_rate | `snbrates:SNBLZ` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| rate_above_threshold | `snbrates:SNBGIRO2` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| special_rate | `snbrates:Sondersatz` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| sar1w | `zirepo:H2` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| sar1m | `zirepo:H4` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| sar3m | `zirepo:H5` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| saron_1m_compound | `zirepo:H6` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| saron_3m_compound | `zirepo:H7` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| confed_1y | `SNB1A.SNB.NSS.KZS.EID:J01M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_2y | `SNB1A.SNB.NSS.KZS.EID:J02M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_5y | `SNB1A.SNB.NSS.KZS.EID:J05M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_10y | `SNB1A.SNB.NSS.KZS.EID:J10M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_20y | `SNB1A.SNB.NSS.KZS.EID:J20M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_30y | `SNB1A.SNB.NSS.KZS.EID:J30M0` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | Pendiente | FRESCA |
| mmdrc_3m_yield | — | [publicación oficial](https://www.efv.admin.ch/dam/en/sd-web/d9FElh8dV0db/resultate-gmbf.xlsx) | weekly | 2026-12-01 | 2026-12-01 | FRESCA |
| saron_minus_policy_bps | `SNB SARON + SNBLZ` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| band_position | — | Cálculo de capa | daily | 2026-12-04 | Pendiente | FRESCA |
| sar3m_minus_saron_bps | `zirepo:H5 + SARON` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| confed_2y_minus_policy_bps | — | Cálculo de capa | daily | 2026-12-04 | Pendiente | FRESCA |
| curve_10y_2y_bps | — | Cálculo de capa | daily | 2026-12-04 | Pendiente | FRESCA |
| curve_30y_10y_bps | — | Cálculo de capa | daily | 2026-12-04 | Pendiente | FRESCA |
| confed_10y_5d_change_bps | — | Cálculo de capa | daily | 2026-12-04 | Pendiente | FRESCA |
| sar1w_minus_saron_bps | `zirepo:H2 + SARON` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| sar1m_minus_saron_bps | `zirepo:H4 + SARON` | [SNB zirepo](https://data.snb.ch/api/cube/zirepo/data/csv/en) | daily | 2026-11-13 | 2026-11-23 | REFERENCIA |
| funding_stress | `SNB SARON + SNBLZ` | [SNB tipos](https://www.snb.ch/public/rates/interestRates.xlsx) | daily | 2026-12-04 | 2026-12-07 | FRESCA |
| direction_a | — | Cálculo de capa | contexto | 2026-12-04 | Pendiente | FRESCA |
| b_confirmation | — | Cálculo de capa | contexto | 2026-11-13 | Pendiente | REFERENCIA |

## Gráficas y pendientes

La lista explícita `charts.event_series` de `config/chf.json` identifica subastas, liquidaciones, vencimientos y cupones. Se conservan los huecos en observaciones ausentes. Las tarjetas de calendario dibujan barras de eventos. Las marcas de la gráfica de financiación enlazan al anuncio o al fichero de origen.

Quedan pendientes la fuente separada de uso diario de la facilidad de escasez, una fecha de fase para billetes y el criterio independiente de CRISIS. La calibración histórica de fechas de publicación usa la regla documentada cuando falta la edición original. El refresco posterior a la fusión y el cotejo con GitHub raw y Claude forman parte del cierre publicado.

## Festivos suizos (t571u punto 5) · verificado el 7-dic-2026

Calendario oficial de días de compensación SIC de SIX (servicio PCR_P, SIC CHF production). Fichero legible por máquina: https://api.six-group.com/api/epcd/clearingday/v1/calendar.csv (sello 2026-12-07T12:15+01:00; solo fechas futuras, 2026-12-07..2028-01-04; día laborable sin compensación = «Clearing day» distinto de «Calendar day»). Programa en PDF: https://www.six-group.com/dam/download/banking-services/interbank-clearing/en/payment_services/sic/banking-holidays.pdf (Schedule of clearing days 2027, documento «C1 Public»). Las fechas pasadas de 2026 ya no figuran en el fichero; se comprueban como días laborables sin fijación SARON en interestRates.xlsx y snbgwdzid:SARON. Licencia: documentos públicos sin registro, con descargo de responsabilidad de SIX; solo se usan las fechas, no se redistribuye el fichero.

- 2026: 1-ene, 2-ene, 3-abr, 6-abr, 1-may, 14-may, 25-may, 25-dic (24-dic y 31-dic son días de compensación).
- 2027: 1-ene, 26-mar, 29-mar, 6-may, 17-may.
- Lista estática en config/chf.json (calendar.ch_holidays_2026/2027, fuente en calendar.ch_holidays_source, válida hasta 31-dic-2027). Alerta CHF_HOLIDAYS_EXPIRING en quality.json cuando falten menos de 60 días.

## t572u · Decisiones y verificación del 7-dic-2026

- Sander aprobó el suelo absoluto de STRESS de +12,5 pb y los cuatro cortes de capa p20/p80 de la era iniciada el 20-jun-2025. CRISIS exige tres sesiones hábiles consecutivas en el tipo especial del SNB o por encima. El diferencial Sondersatz − SNBLZ del fichero de tipos es +25 pb en la última lectura. El SNB no publica el uso diario de la facilidad de escasez. La actuación discrecional para STRESS se toma de los repos CP diarios y de los avisos del SNB que anuncian aportación de CHF. [Fichero de tipos del SNB](https://www.snb.ch/public/rates/interestRates.xlsx) · [Avisos del SNB](https://marketoperations.snb.ch/en/adhoc).
- La edición de octubre de gmges, publicada el 30-nov-2026, contiene 28 filas CT y ninguna CP. `mm_operations_supplied_month` publica 0 millones de CHF, fecha 31-oct-2026 y estado FRESCA. El mismo criterio rige el total CT. La tarjeta SNB Bills conserva su cociente de cobertura de subasta. [gmges](https://www.snb.ch/dam/jcr:dd367aa2-9c2f-41c1-be62-9c50d61c52c1/gmges.en.xlsx).
- Fase ESTABLE (`STEADY`, bandera `PHASE_STEADY`) al 31-oct-2026. El 30-nov se publicaron compras netas de 1.437 millones de CHF para 2T-2026 y un aumento de ES + VRGSF de 6.132,611 millones en octubre. La implementación usa las medianas de magnitudes anteriores como cortes de relevancia y estabilidad, respectivamente 5.058 y 9.668,064 millones de CHF en esta lectura. La edición diaria del 4-dic y los avisos del SNB tampoco aportan un CP posterior a octubre. [snbfxtr](https://data.snb.ch/en/topics/snb/cube/snbfxtr) · [snbbipo](https://data.snb.ch/en/topics/snb/cube/snbbipo) · [Operaciones del SNB](https://marketoperations.snb.ch/en/documentation).
- El calendario toma las ediciones de `bamire`, `snbbipo` y `zikrepro` de los feeds oficiales. El 7-dic se verificaron 24 fechas por cubo, 12 en 2026 y 12 en 2027. Se prioriza `PublishingDate` para la edición observada y se conservan las fechas verificadas en config para respaldo. La alerta de calidad se activa cuando queden menos de 60 días de cobertura. Las fechas anteriores a los feeds se estiman con la cadencia mensual publicada. [Calendario del SNB](https://data.snb.ch/en/calendar) · [iCalendar 2026](https://data.snb.ch/calendar/data_snb_ch_calendar_2026.en.ics) · [iCalendar 2027](https://data.snb.ch/calendar/data_snb_ch_calendar_2027.en.ics).
- Se refrescó CHF. F6 publica NORMAL en ambos idiomas y conserva SAFE en el campo de nivel interno. Validación, gate, refresh gate y panel de CHF pasaron. Smoke con navegador obligatorio dio 69 de 70 a cero y las siete pestañas pasaron en CAD, AUD, NZD y CHF. La comparación congelada t548u detectó cambios de texto en seis salidas y sus hashes. Las referencias congeladas siguen como estaban. Git rechazó la escritura del índice por ser de solo lectura y los cambios quedan en el árbol.

## t576u · Suelo de STRESS a +5 pb y banda de `band_position` (7-dic-2026)

- Sander cambia el suelo absoluto de STRESS de +12,5 pb (t572u) a +5 pb sobre el tipo oficial. La premisa de t572u era errónea: el suelo que ancla el SARON no es el tramo sobre umbral (−25 pb) sino el repo a una semana del SNB a tipo oficial − 5 pb, tipo fijo y adjudicación completa (SNB Economic Note 2026-04, CHF_05). Por debajo hay un suelo duro a −10 pb (ajuste fino a un día). La regla común de la mesa (el overnight sube sobre el tipo oficial al menos lo que el suelo queda por debajo) da +5 pb, igual que CAD.
- Verificación con datos de la fuente (`history/chf/snbgwdzid:SARON.csv` y `snbgwdzid:LZ.csv`): 681 sesiones del 22-mar-2024 al 4-dic-2026, SARON − tipo oficial mínimo −8 pb, máximo −3 pb, ninguna sesión ≥ 0.
- `band_position` pasa a `(saron − (policy_rate − 0.05)) / (special_rate − (policy_rate − 0.05))`: con tipo oficial 0 % la banda va de −5 a +25 pb (30 pb de ancho). 0 = ancla de absorción (repo a plazo, tipo oficial − 5 pb); 1 = techo del tipo especial. El corte de STRESS equivalente se calcula de `stress_floor_bps`: (5 + 5) / 30 = 0,3333; no se escribe a mano. Es coherente con `saron_minus_absorption_rate_bps` (+10 pb STRESS).
- Sin cambios en el resto de la regla: p97 sin look-ahead, día > p80, actuación discrecional del SNB, salida con media < p90 o día ≤ p80, `crisis_trigger` de tres sesiones y era desde el 20-jun-2025.
- Resultado: 0 días de la era cumplen la entrada de STRESS a +5 pb (359 medias admisibles hasta el 4-dic-2026, todas NORMAL; media máxima −3,8 pb, dato diario máximo −3,0 pb).

## t577u · Cortes de `band_position` derivados de offsets (7-dic-2026)

- Los cuatro cortes de `band_position` se calculan en ejecución desde offsets en pb sobre el tipo oficial (`config/chf.json`, `blocks.rates.thresholds.band_position.offsets_bps`, cada uno con su origen) y del Sondersatz: corte = (offset + 5) / (Sondersatz − (tipo − 5 pb)) en pb. Banda = [tipo − 5, Sondersatz], 30 pb hoy.
- Offsets: `stress_above` = `stress_floor_bps` (+5, t576u) → 0,3333; `watch_above` = 0 (el SARON llega al tipo oficial) → 0,1667; `watch_below` = −5 (repo a una semana, CHF_05) → 0; `stress_below` = −10 (ajuste fino a un día, suelo duro, CHF_05) → −0,1667. Si el SNB cambia el tipo especial, los cortes se recalculan.
- El lado alto es tensión de financiación. El lado bajo es floor leak (exceso de liquidez que se escapa del ancla, FLOOR_LEAK); los textos lo dicen así, sin «stress» para el lado bajo.
- Control sobre `history/chf/snbgwdzid:SARON.csv` y `LZ.csv`, era desde el 20-jun-2025 (371 sesiones): 41 días de WATCH bajo (SARON entre −6 y −8 pb), 0 de STRESS bajo, 0 de WATCH alto, 0 de STRESS alto. El 4-dic (−4 pb, 0,0333) queda SAFE.

## t578u · Cierre del CHF: floor leak en el gráfico, signo fiscal único, capa fiscal A de flujo y calendario EFV (7-dic-2026)

- Regla común de la mesa: **Un neto de flujo fiscal se publica con una sola convención de signo en todo el panel. Ninguna capa de flujo vota con una variable de demanda o de precio.**
- Gráfico de `band_position`: además de WATCH/STRESS del lado alto se pintan las líneas del lado bajo «FLOOR LEAK WATCH 0.00» y «FLOOR LEAK −0.17», leídas en ejecución de los cortes derivados de t577u (`watch_below`, `stress_below`), con el mismo estándar de gráfico.
- Signo: F3 y F4 publican el neto con la convención de mesa (neto al sector privado, − = drena). F4 pasa a «net −0.1 bn CHF (drain)» / «neta −0,1 mm CHF (drena)». Un test exige el mismo signo en F3 y F4.
- Capa fiscal A = `net_issuance_private_weekly` (semanas completas, − = drena; la semana en curso lleva `partial_week` y `sessions` y no vota). Cortes p20/p80 de la era desde el 20-jun-2025 sin la observación corriente, mismo método que t572u: −245,63 / +123,15 millones de CHF al 4-dic. Origen: la emisión neta **sustituye a la cobertura de letras (t572u) porque no es un flujo; t578u**. La cobertura de las subastas GMBF queda como tarjeta de contexto (demanda) y no vota. B sigue siendo la cuenta de la Confederación en el SNB (CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO).
- Conciliación de la semana al 4-dic (30-nov a 4-dic, cinco sesiones): bruta liquidada −447,15; vencimientos + cupones +335,40; total explicado −111,75; neto −111,75; residuo no explicado 0. Acumulados: 4 semanas −237,81; 13 semanas −951,26 millones de CHF.
- Estado al 4-dic: A −111,75 → ESTABLE (entre p20 y p80); B (saldos de la Confederación −3,6 mm CHF en octubre) → INYECTA, SIN CONTRADICCIÓN; mezcla 0,85/0,15 = +0,15; sin FISCAL_DIVERGENTE. Régimen del Tesoro NEUTRAL; régimen general NEUTRAL (sin cambio).
- **Regla común (reloj del régimen), aprobada por Sander en t579u:** cuando cambia el método de voto de una capa, su reloj se reinicia en esa capa. El reloj empieza en el último cambio de marco; una lectura hecha con el método viejo no puede votar en la media del nuevo. Implementación: etiqueta `method_tag` en la config de la capa; si la etiqueta del estado previo difiere, se descarta `recent` y se conserva el régimen confirmado. Vale para todas las monedas, cada una en su turno. En el CHF fiscal (t578u): sin el reinicio la media mezclaba la lectura de cobertura del 1-dic (+1,0) con la nueva (+0,15) = 0,272 y confirmaba INYECCIÓN; con el reinicio queda 0,15 y NEUTRAL.
- Calendario EFV: todas las subastas GMBF entran en el calendario (incluida la de 364 días del 22-dic, liquidación 24-dic); el filtro de 80–100 días queda solo en `mmdrc_3m_auction_yield`. Horas: subastas de letras de la Confederación «10:30–11:00 Zurich», SNB Bills «11:00–11:30 Zurich». El horizonte llega al final del mes siguiente, con los calendarios EFV 2027 (enero ya no queda vacío).
- Fechas opcionales EFV (nota 1 del PDF): se publican como «Confederation bond auction — optional date, EFV confirms the day before». Con el anuncio de la víspera (bonos y fecha de liquidación) pasan a confirmadas; si a las 08:00 Zurich de la víspera no hay anuncio, se retiran. Rige para todas las fechas opcionales: 9-dic-2026, 13-oct-2027 y 8-dic-2027. Una fecha opcional no entra en el calendario de resultados esperados hasta que se confirma.

## t579u · method_tag como regla común y fechas de SNB Bills de fuente oficial (7-dic-2026)

- `method_tag`: pasa de propuesta a regla común de la mesa (ver t578u, regla del reloj del régimen).
- Fechas de SNB Bills: solo se publican las que programa el calendario oficial del SNB (marketoperations.snb.ch/en/snb-bills; documento CAL-202600006-1, publicado el 3-dic-2026 16:00 CET; feed Atom `snb-bills-calendar/en.atom.xml`). Ninguna sale de la regla «todos los jueves». El SNB lista diciembre (10, 17, 24 y 31, 11:00–11:30 Zurich, plazos 28 d y el segundo plazo de cada semana) y enero (7, 14, 21 y 28), así que las del 24 y el 31-dic se quedan, con esa fuente (`source` en cada evento del calendario, `t569u.calendar_sources` en config). Si el SNB retira o no lista una fecha, no se publica. Misma regla que las fechas opcionales de la EFV: en el panel solo aparece lo que una fuente oficial programa. Test con las fechas de diciembre y enero según el documento oficial.
