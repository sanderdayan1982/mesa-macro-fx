# Series CAD retiradas (t510u · orden de Sander 5-dic-2026)

Los CSV se conservan aquí; no se borran. Ya no se descargan ni se muestran.

| Serie | Clave(s) anterior(es) | Motivo | Sustituta |
|---|---|---|---|
| V36811 | fiscal.government_deposits_banks · banking.deposits_government | Mensual (C2, depósitos del Gobierno en los bancos) | GOCCADDEPAP «Caja del Tesoro fuera del BoC» y GOCCADDEPTOT «Caja total del Tesoro» (semanales, GOCCADDEP_WEEKLY) + repos RG diarios |
| V36691 | banking.reserves_on_bank_books | Mensual (C1, depósitos en el BoC en los libros de los bancos) | TOTAL_SETTLEMENT_BALANCES diaria con desglose ACTUAL (Lynx) y REAL_TIME_RAIL_AMOUNT (RTR); V36636 semanal sigue como control |
| V36875 | banking.borrowings_interbank | **Error de identificación.** Se usaba como «interbancario en CAD», pero en la tabla C2 V36875 es «Deposits of banks» dentro del negocio **en moneda extranjera** con residentes. No mide la tensión de financiación en CAD. | rates.overnight_minus_policy_bps (CORRA − objetivo) y rates.corra_dispersion_bps (P95 − P5), con CORRA_TOTAL_VOLUME: «Presión repo CAD overnight» |
| TARGET (settlement_target) | central_bank.series_v04.settlement_target | **Muerta desde 2020** (el objetivo de saldos de liquidación del BoC dejó de publicarse el 2020-03-20; vacía en el régimen actual). Retirada por orden t511u. `settlement_target.csv` = columna extraída de `market_ops_indicators.csv`. | — |
