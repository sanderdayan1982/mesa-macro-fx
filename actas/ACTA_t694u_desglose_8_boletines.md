# ACTA t694u · Línea «Desglose» en los 8 boletines y decisión BoJ «Loans» (13-dic-2026)

Órdenes de Sander: t677u punto 3, t686u (LGFA), steering del 13-dic 13:44 y t694u.

## Desglose (ingest/desglose.py y ingest/liquidity_reporter.py)

- **Formato:** «saldo fiscal puro · gestión de deuda (= −Δcaja) · QT del banco central, aparte».
  - Va al final del mensaje del Tesoro en los 8 boletines.
  - La versión en inglés existe donde hay boletín en inglés: CAD, AUD y GBP.
- **Identidad, tolerancia 0:**
  - La pieza 1 se escribe como −Δcaja − pieza 2, en centésimas de la unidad mostrada. La suma del texto cuadra exacta.
  - Donde la pieza 1 se publica como serie propia (USD net_treasury_flow, JPY treasury_ex_issuance_daily, AUD components_weekly, GBP piece1), se comprueba en todo el histórico común, a la precisión guardada de esa serie.
  - Si no cuadra, la divisa se detiene: «Desglose detenido…» y no se muestran piezas.
  - Estado al 13-dic:
    - USD: 1 fecha común, OK.
    - JPY: 159 fechas, OK.
    - AUD: 52 fechas, OK.
    - GBP: 1 fecha, OK.
    - CAD y CHF: OK por construcción.
    - NZD: −Δcaja implícita (la cuenta de la Corona no se publica a diario).
    - EUR: no aplica (no hay Tesoro único).
- **Piezas por divisa:**

| Divisa | Pieza 1 / pieza 2 | Pieza 3 |
|---|---|---|
| USD | DTS diario: −ΔTGA y amortizaciones − emisiones de deuda en efectivo | «no separable: el H.4.1 no separa vencimientos de compras» (propuesta de metodología) |
| EUR | pieza 1 no aplica; pieza 2 = emisión neta privada semanal | monpol_runoff_13w |
| GBP | exchequer_residual_provisional (piece1 / piece2; provisional) | ventas APF semanales («ventas en pausa» si el dato oficial es 0) y gilt_redeemed_apf |
| JPY | fiscal_flow_daily y net_issuance_private_daily | boj_jgb_runoff_daily |
| CAD | fiscal_flow_weekly_valet y net_issuance_principal_5d de la misma semana | Δ de boc_holdings_bonds_total; «sin dato» mientras haya una sola observación |
| AUD | components_weekly (t592u, sustituye la línea antigua) | rba_ags_holdings_change_month |
| NZD | govt_cash_influence_residual y net_issuance_private_5d | lsap_sales_nzdm |
| CHF | Δ amounts_due_to_confederation (mensual) y emisión neta del mes | «no aplica (el SNB absorbe con repos y SNB Bills)» |

- **LGFA del NZD (t686u):** va en la línea del banco central: «Ventas LGFA del RBNZ (aparte, sin voto)». Nunca entra en la pieza 3.
- **Sin dato:** una pieza sin dato dice «sin dato» con su fecha o su motivo. Nunca un 0 inventado. Un 0 solo aparece si es el valor oficial publicado.
- **Votos:** no hay votos nuevos ni cambia ninguno. Solo cambia el texto del boletín.
- **Goldens:** t548u py311 y py313 actualizados con tools/t677u_update_bulletin_golden.py. Solo cambian los 8 liquidity_bulletin.json; el resto es idéntico.
- **Tests:** ingest/tests_t694u_desglose.py.

## BoJ «Loans» en blanco (t686u; escalera t687u, paso 1)

- **Fuente oficial:** https://www.boj.or.jp/en/statistics/outline/note/hanrei.htm. Dice: «"0": nil or less than a unit. Blanks in the time series: no figures or figures not available».
- **Decisión:** el blanco NO significa saldo cero, así que la celda vacía es «sin dato» (None), nunca 0.
  - CLF_USED y LIQUIDITY_SCARCITY no cambian.
  - Comentario con la URL en ingest/providers_jpy.py (BojDailyCabProvider.extract).
