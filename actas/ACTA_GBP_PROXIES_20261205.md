# Acta GBP PROXIES · orden del 5-dic y apertura t597u del 8-dic-2026

Las órdenes de Sander conservan los pesos BC 0,45, tipos 0,35, fiscal 0,10 y banca 0,10. La referencia B vigente pesa 0,15 y A pesa 0,85. Fuera de calendario A pesa 1. La mayoría de B usa el cambio de cada lectura y un signo coherente con su capa. Una contradicción reduce la confianza un nivel y conserva la dirección de A. La capa de tipos carece de B por orden. El fragmento incompleto de §1.5 se dejó sin reconstruir. Para la banda se aplicó t580u §2 regla 3.

## Relojes y verificación

- El BoE fecha SONIA y los percentiles y el volumen por el día de las transacciones. Se publica a las 09:00 de Londres en T+1 y está disponible gratis en IADB antes de las 10:00 de T+2. Cada diferencial hace una intersección exacta con IUDBEDR, sin trasladar el tipo de otra fecha. El 3-dic SONIA fue 3,986%, el Bank Rate del mismo día fue 4,00%, el spread −1,40 pb y la dispersión 5 pb. El siguiente dato se esperaba el 8-dic a las 10:00 de Londres. [BoE SONIA](https://www.bankofengland.co.uk/markets/sonia-benchmark)
- La edición Weekly Report del 2-dic salió el jueves 3. El motor pidió IADB el 3 a las 15:30Z y el 4 a las 08:45Z, cuando la última edición disponible en la base era la del 25-nov. El carril daily repite ahora el lote semanal una vez por ejecución y aplica un día hábil de margen de IADB. En el refresco real el saldo fue £656,074 bn al 2-dic y el informe de frescura quedó CURRENT. [Weekly Report del 2-dic](https://www.bankofengland.co.uk/weekly-report/2026/2-december-2026)
- Los datos de esta acta proceden del refresco real del 8-dic a las 03:45:33 UTC, más una reproducción local de esos datos para aplicar los ajustes de salida y las traducciones. En las tablas, «—» en publicación indica que no se acreditó el día exacto de publicación de la serie. Las fechas T+2 y T+1 marcadas por regla son plazos de publicación.

## Programa del APF y financiación

Desde octubre de 2026 el objetivo de política monetaria es reducir los £368bn de gilts de política monetaria a cero al cierre de 2034. La senda media es £46bn anuales, de los cuales £20bn corresponderían a ventas anuales una vez iniciadas. Los £120bn más largos respaldarán billetes. La subasta del 14-sep liquidó el 15-sep. El Market Notice del 17-sep pausó las subastas de mercado mientras se estudian ventas al Gobierno. YWWZOG2 registra 0 en la semana del 2-dic y YWWB9T9 £482,442bn en coste de compra. [Decisión del MPC](https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/2026/september-2026) · [Pausa del 17-sep](https://www.bankofengland.co.uk/markets/market-notices/2026/asset-purchase-facility-gilt-sales-market-notice-17-september-2026) · [Calendario de ventas Q3](https://www.bankofengland.co.uk/markets/market-notices/2026/june/apf-gilt-sales-market-notice-19-june-2026)

El Bank Rate remunera las reservas y el STR a una semana se adjudica íntegramente al Bank Rate. El ILTR aporta seis meses mediante subasta competitiva. El escalón de ±25 a ±15 pb del OSF entró en vigor el 8-dic-2025 y delimita la era. El suelo operativo que ancla la banda es la remuneración de reservas al Bank Rate. Con Bank Rate de 4%, el préstamo OSF es 4,15% y su depósito 3,85%. El saldo de STR puede subir por demanda ordinaria de reservas. El criterio propuesto de tensión combina un salto de STR o ILTR con SONIA o su percentil 90 por encima del Bank Rate. [Herramientas SMF](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/our-tools) · [Market Notice del 8-dic-2025](https://www.bankofengland.co.uk/markets/market-notices/2025/december/update-to-lending-and-deposit-spread-of-operational-standing-facility-market-notice-8-dec-2025)

| Tramo IADB | Sesiones | Mínimo | Mediana | Máximo |
|---|---:|---:|---:|---:|
| 2022-09 a 2023-12 | 335 | −7,41 | −7,02 | −5,81 |
| 2024 | 254 | −6,37 | −5,00 | −4,97 |
| 2025-01-01 a 2025-12-07 | 237 | −5,00 | −3,34 | −2,59 |
| 2025-12-08 a 2026-12-03 | 251 | −2,69 | −1,99 | −1,39 |

La media de cinco sesiones de la nueva era va de −2,574 a −1,426 pb. Hay 0 días ≥0 pb, 0 días ≥+1 pb, 0 FRICTION y 0 STRESS incluso en la reproducción del suelo propuesto. Los percentiles de la regla usan exclusivamente medias anteriores de la era. Con menos de 120 sesiones aparece ERA_THIN. FRICTION requiere media por encima de p80 y 0 pb. La entrada en STRESS requiere media >p97, suelo absoluto, dato diario >p80 e intervención discrecional documentada dentro de las cinco sesiones. Sale con media <p90 o dato diario ≤p80. La prueba sintética verifica el filtro de intervención. Solo se conoce el uso OSF por periodo de mantenimiento. Su fecha de referencia no identifica un uso discrecional dentro de las cinco sesiones. [Validación del histórico](../validation/gbp_funding_stress.csv) · [Distribuciones y recuentos](../validation/gbp_t597u_era.json)

| Corte propuesto | Offset | Posición con techo actual de +15 pb | Origen |
|---|---:|---:|---|
| STRESS alto | +0 pb | 0 | Geometría de reservas remuneradas al Bank Rate. +1,99 pb sería simétrico a la mediana observada |
| WATCH alto | −0,995 pb | −0,0663 | Mitad del recorrido desde la mediana −1,99 pb hasta el Bank Rate |
| FLOOR LEAK WATCH | <−2,69 pb | <−0,1793 | Mínimo observado de la era |
| FLOOR LEAK | ≤−3,98 pb | ≤−0,2653 | Doble de la mediana de la era |

Los cuatro offsets están **PENDIENTES DE DECISIÓN DE SANDER**. La banda los expone como contexto. El suelo STRESS pendiente no activa STRESS en la lectura que vota. Los saltos semanales propuestos de STR (£8,31264bn) e ILTR (£3,65442bn) son sus p97 de cambios semanales en la era, 52 observaciones al 2-dic. También esperan decisión.

## Las tres piezas del Tesoro

1. El residuo semanal mide el saldo restante de la identidad del Weekly Report. Incluye flujos de contrapartes no observadas. Los cupones de gilts son intereses, por eso se etiquetan aparte del principal. La serie histórica de cupones privados se muestra como estimación de pagos programados. Los intereses sobre reservas son un cálculo propio semanal en M£, RPWB56A × IUDBEDR / 52 / 100.
2. Financiación neta por liquidación, con signo de reservas. Emitir drena y amortizar añade reservas. D2.2D trae nominal y AVERAGE_PRICE_GBP por £100 de principal. Ambos producen el efectivo de adjudicación de las letras. D2.1E solo trae precio limpio y nominal de gilts. Los importes de efectivo al cierre siguen sin verificar. La semana queda retenida aunque consten cinco sesiones. D1A aporta TOTAL_AMOUNT_IN_ISSUE al stock de deuda negociable. Se suman las letras vivas. D5I y el calendario futuro de subastas siguen pendientes por CAPTCHA o falta de anuncios en los informes permitidos.
3. Los vencimientos de gilts que tiene el APF se presentan como contexto sin voto. Son un movimiento Tesoro–BoE. La última lectura heredada está fechada 21-oct y el BoE anunció 22-oct. Se retuvo esa serie al vencer el margen del evento. La pausa se refiere a ventas de mercado, que sí drenan en BC. [Vencimientos y QT, Ramsden 28-sep](https://www.bankofengland.co.uk/speech/2026/september/dave-ramsden-speech-on-quantitative-tightening) · [Perfil APF](https://www.bankofengland.co.uk/-/media/boe/files/markets/asset-purchase-facility/table-for-website.xlsx)

Conciliación del Weekly Report. Semana fija del jueves 26-nov al miércoles 2-dic, en M£.

| Pierna de la identidad | Aporte a Δ reservas |
|---|---:|
| Δ STR | +3.908 |
| Δ LTR | +2.767 |
| Δ préstamo APF | 0 |
| Δ TFSME | −250 |
| Δ Ways and Means | 0 |
| −Δ billetes | −417 |
| Estimación residual del Exchequer | −210 |
| Δ reservas reconstruido / publicado | 5.798 / 5.798 |
| Diferencia de la identidad | **0** |

La cuenta de letras de esa semana se compone de −5.419,838388 M£ de emisión liquidada y +5.499,995 M£ de devolución, con neto parcial +80,156612 M£. Falta el efectivo de gilts del 2-dic. Propuesta **Fiscal flow ex financing** = residuo − financiación neta. La propuesta queda vacía en el CSV para esa semana, pues la conciliación del banco central sí cierra a cero, pero falta una pierna del Tesoro. Solo aparece en esta acta y en [el CSV de validación](../validation/gbp_t597u_fiscal_ex_financing.csv). [D1A](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D1A) · [D2.2D](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D2.2D) · [D2.1E](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D2.1E)

## Eventos y calendario

| Serie | Regla y evidencia | Resultado |
|---|---|---|
| apf_gilt_sales_by_bucket | Hoja de resultados por gilt y Market Notice de pausa | Último total liquidado el 15-sep en el sector corto. La tabla une los sectores anunciados de Q3 a sus liquidaciones observadas. |
| apf_sales_daily | Hoja de resultados, por liquidación. Pausa oficial | Historial disperso. Última venta 15-sep. |
| apf_sales_5d | Suma del archivo de ventas por sesiones UK con cobertura de la lista de resultados | Mismo cierre de observación. Las sesiones sin venta dentro de esa ventana aportan cero. |
| osf_lending_usage, osf_deposit_usage | IADB YWMB84C/YWMB85C. Tercer miércoles del siguiente periodo SMF | Referencia 17-sep, publicación 25-nov, siguiente 6-ene. |
| ctrf_net_daily | Activación por Market Notice. IADB RPWZ4TK confirma 0 semanal al 2-dic. | Saldo semanal observado, sin imputar al fichero diario. CTRF_ACTIVA cuando RPWZ4TK > 0. |
| gilt_redeemed_apf | Anuncio del BoE y perfil de vencimientos | Retenida por discrepancia 21/22-oct. Sin perfil futuro legible, calendar_unknown. |

El 17-dic el MPC publica decisión, Summary y acta. Las 12:00 Londres / 13:00 WAT son tentativas. El 4-feb queda fuera del horizonte. El calendario STR confirma 10, 17 y 22-dic. Enero se muestra tentativo. ILTR confirmado 8 y 15-dic y 5, 12, 19 y 26-ene. El Weekly Report se programa los jueves, con 24 y 31-dic tentativos. Publicaciones ONS PSF 22-dic y 22-ene a las 07:00 Londres confirmadas. SONIA T+1 y IADB T+2 excluyen los festivos del 25, 28-dic y 1-ene. El calendario hasta 31-ene se publica con fuentes por evento en `data/gbp/calendar.json`. [MPC](https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates) · [Operaciones BoE 2026](https://www.bankofengland.co.uk/-/media/boe/files/markets/sterling-monetary-framework/calendar-of-open-market-operations.pdf) · [ILTR 2027](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/information-for-participants) · [PSF diciembre](https://www.ons.gov.uk/releases/publicsectorfinancesuknovember2026) · [PSF enero](https://www.ons.gov.uk/releases/publicsectorfinancesukdecember2026) · [Festivos](https://www.gov.uk/bank-holidays)

## Series comprobadas el 8-dic-2026

Se comprobaron los códigos diarios, semanales y mensuales en los lotes reales IADB. La comprobación CSVF=TT de CFMBJ95 y CFMBJ82 fue una petición separada de validación del código. El BoE documenta sus tipos efectivos en Bankstats G1.4. IUMB482, IUMB479, IUMBX67 e IUMHPTL son cotizaciones y se excluyen. Los OIS de 2 y 5 años se leen de la hoja spot y de las columnas en años. La última fila del 4-dic da 4,7030795% y 4,6108935%. El gilt IADB 5y seguía fechado el 3-dic. [Bankstats G1.4](https://www.bankofengland.co.uk/statistics/details/further-details-about-effective-interest-rates-data) · [Curvas BoE](https://www.bankofengland.co.uk/statistics/yield-curves)

RPWB72A (370 M£ fijos) queda fuera como lectura del Tesoro. RPWB57A, RPWB65A, RPWB66A e IUDGRON quedan fuera por series vacías o discontinuadas. DWF no registra observación diaria o semanal pública. YWQZ5H4 se verificó como histórico trimestral sin voto. ONS PUSF permanece en el endpoint de series. Su [conjunto de datos descargable](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/datasets/publicsectorfinances/current) contiene una ruta de respaldo si el endpoint deja de responder.


### Banco central

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación o plazo | Estado |
|---|---|---|---|---|---|---|
| Reservas bancarias | RPWB56A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWB56A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 656074 GBP millions | 2026-12-03 | FRESCA |
| Notes in circulation | RPWB55A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWB55A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 101528 GBP millions | 2026-12-03 | FRESCA |
| Short-term repo (STR) — one-week reverse repos | RPWB67A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWB67A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 146887 GBP millions | 2026-12-03 | FRESCA |
| Long-term operations total (ILTR + CTRF) | RPWB69A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWB69A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 94764 GBP millions | 2026-12-03 | FRESCA |
| Loan to Asset Purchase Facility | RPWZ4TM | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZ4TM&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 488149 GBP millions | 2026-12-03 | FRESCA |
| TFSME aggregate drawings (financed by reserve creation) | RPWZOQ4 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZOQ4&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 34063 GBP millions | 2026-12-03 | FRESCA |
| Sterling-denominated bond holdings | RPWZ4TL | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZ4TL&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 12540 GBP millions | 2026-12-03 | FRESCA |
| Uso del préstamo OSF por periodo de mantenimiento | YWMB84C | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=YWMB84C&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | event | 2026-09-17 · 0 GBP_mn | 2026-11-25 | REFERENCIA |
| APF gilt sales settled (− reserves, proceeds) | BoE:gilt-sales-time-series.xlsx | BoE o derivada de observaciones publicadas | event | 2026-09-15 · -724.902 GBP millions | — | FRESCA |
| Indexed long-term repo (ILTR) | RPWZ4TJ | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZ4TJ&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 94764 GBP_mn | 2026-12-03 | FRESCA |
| Contingent Term Repo Facility (CTRF) | RPWZ4TK | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZ4TK&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 0 GBP_mn | 2026-12-03 | FRESCA |
| Foreign currency reserve assets (sterling equivalent) | RPWZ4TN | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWZ4TN&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 25803 GBP_mn | 2026-12-03 | FRESCA |
| Foreign currency public securities issued (liability) | RPWB59A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPWB59A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 26482 GBP millions | 2026-12-03 | FRESCA |
| Saldo de gilts del APF | YWWB9T9 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=YWWB9T9&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 482442 GBP millions | 2026-12-03 | FRESCA |
| Ventas semanales de gilts del APF | YWWZOG2 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=YWWZOG2&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | weekly | 2026-12-02 · 0 GBP millions | 2026-12-03 | FRESCA |
| Uso del depósito OSF por periodo de mantenimiento | YWMB85C | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=YWMB85C&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | event | 2026-09-17 · 0 GBP_mn | 2026-11-25 | REFERENCIA |
| Policy Balance Sheet (assets) = STR + LTR + TFSME + APF loan + £ bonds | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 776403 GBP millions | 2026-12-03 | FRESCA |
| Policy Balance Sheet Δ% w/w | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 0.8458 % | 2026-12-03 | FRESCA |
| alias of policy_balance_sheet_wow_pct (alert/scenario key) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 0.8458 % | 2026-12-03 | FRESCA |
| Reserve balances Δ% w/w | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 0.8916 % | 2026-12-03 | FRESCA |
| Repo offset = STR + long-term ops (demand-driven) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 241651 GBP millions | 2026-12-03 | FRESCA |
| Repo dependence = (STR + LTR) / reserves | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 0.3683 ratio | 2026-12-03 | FRESCA |
| QT pace = Δ APF loan, 26-week average per week (negative = sales + maturities) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · -1528.8 GBP millions | 2026-12-03 | FRESCA |
| Δ APF loan w/w (raw) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 0 GBP millions | 2026-12-03 | FRESCA |
| Currency drain (−Δ notes in circulation, autonomous) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · -417 GBP millions | 2026-12-03 | FRESCA |
| Reserves − PMRR ceiling (515 bn) | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 141074 GBP millions | 2026-12-03 | FRESCA |
| STR net flow (+ allocated, − matured; by operation) | BoE:short-term-repo-omos-by-operation.xlsx | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · 7343 GBP millions | — | FRESCA |
| ILTR net flow (+ allocated, − matured) | BoE:indexed-long-term-repo-omos-by-operation.xlsx | BoE o derivada de observaciones publicadas | daily | 2026-12-01 · 4184 GBP millions | — | FRESCA |
| CTRF net flow | BoE:contingent-term-repo-operations-results.xlsx | BoE o derivada de observaciones publicadas | event | 2020-08-28 · 0 GBP millions | — | FRESCA |
| STR + ILTR + CTRF net flow (daily) | derived | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · 7343 GBP millions | — | FRESCA |
| ILTR cover (total bids / allocated) | BoE:ILTR by operation | BoE o derivada de observaciones publicadas | daily | 2026-12-01 · 1 ratio | — | FRESCA |
| APF gilt sales settled (− reserves, proceeds) | BoE:gilt-sales-time-series.xlsx | BoE o derivada de observaciones publicadas | event | 2026-09-15 · -724.902 GBP millions | — | FRESCA |
| STR/ILTR/CTRF maturing in the next 4 weeks (scheduled drain) | Cálculo | BoE o derivada de observaciones publicadas | — | 2026-12-08 · -162055 GBP millions | — | FRESCA |
| APF gilt redemptions in the next 12 months (HMT → BoE, no reserve effect; refinancing need) | Cálculo | BoE o derivada de observaciones publicadas | — | 2026-12-08 · 40340 GBP millions | — | FRESCA |
| APF sales, 5 sessions | BoE:gilt-sales-time-series.xlsx | BoE o derivada de observaciones publicadas | event | 2026-09-15 · -724.902 GBP millions | — | FRESCA |
| Repo net flow, 5 sessions | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · 17805 GBP millions | — | FRESCA |
| Estimación del flujo del Exchequer (residuo) | derived:IADB | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · -210 GBP millions | 2026-12-03 | FRESCA |
| Exchequer residual, 4 weeks | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 1681 GBP millions | 2026-12-03 | FRESCA |
| Variación semanal del STR vivo | derived:RPWB67A | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 3908 GBP millions | 2026-12-03 | FRESCA |
| Variación semanal del ILTR vivo | derived:RPWZ4TJ | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 2767 GBP millions | 2026-12-03 | FRESCA |
| Neto semanal de STR, ILTR y ventas APF | derived:RPWB67A,RPWZ4TJ,YWWZOG2 | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 6675 GBP millions | 2026-12-03 | FRESCA |
| SONIA menos Bank Rate | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -1.4 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 90th percentile − Bank Rate | derived:IUDZLS9-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 0 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 10th percentile − Bank Rate | derived:IUDZLS6-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -5 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 25th percentile − Bank Rate | derived:IUDZLS7-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -3 bps | 2026-12-07 (plazo) | FRESCA |

### Tesoro

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación o plazo | Estado |
|---|---|---|---|---|---|---|
| CG: Net cash requirement £m CPNSA | RUUW | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/ruuw/pusf/data) | monthly | 2026-10-31 · 15458 GBP millions | 2026-11-20 | REFERENCIA |
| CG: Total expenditure £m CPNSA | MF6U | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/mf6u/pusf/data) | monthly | 2026-10-31 · 118722 GBP millions | 2026-11-20 | REFERENCIA |
| CG: Total current receipts £m CPNSA | ANBV | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/anbv/pusf/data) | monthly | 2026-10-31 · 93594 GBP millions | 2026-11-20 | REFERENCIA |
| PS: Net borrowing excl. PS banks £m CPNSA | J5II | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/j5ii/pusf/data) | monthly | 2026-10-31 · -17036 GBP millions | 2026-11-20 | REFERENCIA |
| PS: interest & dividends paid to private sector & RoW £m | JW2P | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/jw2p/pusf/data) | monthly | 2026-10-31 · 13600 GBP millions | 2026-11-20 | REFERENCIA |
| Public sector net debt excluding public sector banks | HF6W | [ONS PUSF](https://www.ons.gov.uk/economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/hf6w/pusf/data) | monthly | 2026-10-31 · 3058.3 GBP billions | 2026-11-20 | REFERENCIA |
| DMO gilt issuance settled (Δ amount in issue, D1A archive) | DMO:D1A archive | DMO, informes de liquidación | daily | 2026-12-04 · 1250 GBP millions | — | FRESCA |
| Gilts issued (Δ amount in issue, by settlement; D1A daily archive) | DMO:D1A archive | DMO, informes de liquidación | daily | 2026-12-04 · 1250 GBP millions | — | FRESCA |
| Private-held gilt redemptions (+ reserves) | DMO:D1A archive − APF profile | DMO, informes de liquidación | daily | 2026-10-21 · 33660.6 GBP millions | — | FRESCA |
| Treasury bills issued (settlement cash) | DMO:D2.2D | DMO, informes de liquidación | event | 2026-12-07 · -6901.87 GBP millions | — | FRESCA |
| Treasury bills redeemed (settlement cash) | DMO:D2.2D | DMO, informes de liquidación | event | 2026-12-07 · 5500 GBP millions | — | FRESCA |
| T-bill tender cover | DMO:D2.2D | DMO, informes de liquidación | daily | 2026-12-04 · 3.513 ratio | — | FRESCA |
| Gilt coupons to private holders (scheduled, estimate) | DMO:D1A × APF profile | DMO, informes de liquidación | daily | 2026-12-07 · 375.017 GBP millions | — | FRESCA |
| Private-held gilt redemptions, next 4 weeks | Cálculo | BoE o derivada de observaciones publicadas | — | 2026-12-08 · 0 GBP millions | — | FRESCA |
| Coupons to private holders, next 4 weeks | Cálculo | BoE o derivada de observaciones publicadas | — | 2026-12-08 · 0 GBP millions | — | FRESCA |
| T-bill maturities, next 4 weeks | Cálculo | BoE o derivada de observaciones publicadas | — | 2026-12-08 · 23500 GBP millions | — | FRESCA |
| Estimación del flujo del Exchequer (residuo) | derived:IADB | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · -210 GBP millions | — | FRESCA |
| Exchequer flow estimate (residual) · four weeks | Cálculo | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 1681 GBP millions | — | FRESCA |
| Deuda bruta negociable | DMO:D1A TOTAL_AMOUNT_IN_ISSUE + live D2.2D bills | DMO, informes de liquidación | daily | 2026-12-07 · 2.77323e+06 GBP millions | — | FRESCA |
| Intereses sobre reservas (estimación, cálculo propio) | derived:RPWB56A*IUDBEDR/52/100 | BoE o derivada de observaciones publicadas | weekly | 2026-12-02 · 504.672 GBP millions | — | FRESCA |
| APF-held gilt redemptions (HMT → BoE, no reserve effect) | DMO:D1A archive × APF profile | Latest expected publication is overdue. | — | 2026-10-21 | 2026-10-22 | STALE / retenida |
| Net Treasury financing | DMO:D2.1E,D2.2D,D1A | DMO settlement cash or end-of-day coverage incomplete | — | — | — | STALE / retenida |

### Transmisión

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación o plazo | Estado |
|---|---|---|---|---|---|---|
| M4 excluding intermediate OFCs — amounts outstanding SA | RPMB53Q | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPMB53Q&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 3.07922e+06 GBP_mn | 2026-11-30 | REFERENCIA |
| M4ex — monthly change SA | RPMB54Q | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPMB54Q&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 8665 GBP_mn | 2026-11-30 | REFERENCIA |
| M4 lending excluding intermediate OFCs (M4Lex) — amounts outstanding SA | RPMB57Q | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPMB57Q&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 2.58443e+06 GBP_mn | 2026-11-30 | REFERENCIA |
| M4Lex — monthly change SA (loans create deposits: primary MMT transmission flow) | RPMB58Q | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=RPMB58Q&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 4048 GBP_mn | 2026-11-30 | REFERENCIA |
| Net lending to individuals ex SLC — amounts outstanding SA | LPMBZ2A | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMBZ2A&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 2.00124e+06 GBP_mn | 2026-11-30 | REFERENCIA |
| Net lending to individuals — monthly change SA | LPMBZ2C | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMBZ2C&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 5904 GBP_mn | 2026-11-30 | REFERENCIA |
| Net secured lending on dwellings — monthly change SA | LPMVTVJ | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMVTVJ&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 3987 GBP_mn | 2026-11-30 | REFERENCIA |
| Mortgage approvals for house purchase — number SA (leading indicator) | LPMVTVX | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMVTVX&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 54419 count | 2026-11-30 | REFERENCIA |
| Consumer credit ex SLC — monthly net change SA | LPMB3PS | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMB3PS&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 1917 GBP_mn | 2026-11-30 | REFERENCIA |
| MFI sterling net lending to PNFCs — amounts outstanding SA | LPMBC57 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMBC57&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 541685 GBP_mn | 2026-11-30 | REFERENCIA |
| Net lending to PNFCs — monthly change SA | LPMVWNQ | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMVWNQ&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 5493 GBP_mn | 2026-11-30 | REFERENCIA |
| Household sector M4 holdings (deposits) — amounts outstanding SA | LPMVVHR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMVVHR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 2.07476e+06 GBP_mn | 2026-11-30 | REFERENCIA |
| M4 total — amounts outstanding SA (context) | LPMAUYN | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=LPMAUYN&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 3.31492e+06 GBP_mn | 2026-11-30 | REFERENCIA |
| Tipo efectivo de las hipotecas nuevas | CFMBJ95 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=CFMBJ95&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 4.71 % | 2026-11-30 | REFERENCIA |
| Tipo efectivo de los nuevos préstamos a sociedades no financieras | CFMBJ82 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=CFMBJ82&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | monthly | 2026-10-31 · 5.48 % | 2026-11-30 | REFERENCIA |
| Curva OIS de la libra a dos años | ois_2y | [BoE](https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/latest-yield-curve-data.zip) | daily | 2026-12-04 · 4.70308 % | 2026-12-07 (plazo) | FRESCA |
| Curva OIS de la libra a cinco años | ois_5y | [BoE](https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/latest-yield-curve-data.zip) | daily | 2026-12-04 · 4.61089 % | 2026-12-07 (plazo) | FRESCA |
| SONIA menos Bank Rate | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -1.4 bps | 2026-12-07 (plazo) | FRESCA |
| 5Y nominal par yield | IUDSNPY | Latest expected publication is overdue. | — | 2026-12-03 | 2026-12-07 | STALE / retenida |
| Price transmission | derived:SONIA spread, OIS 2y, OIS 5y, IUDSNPY | A dated source price is unavailable | — | 2026-12-03 | 2026-12-08 | STALE / retenida |

### Tipos y mercado monetario

| Serie | Código | Fuente | Frecuencia | Último dato | Publicación o plazo | Estado |
|---|---|---|---|---|---|---|
| Tipo oficial del Banco de Inglaterra | IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-04 · 4 % | — | FRESCA |
| SONIA | IUDSOIA | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 3.986 % | 2026-12-07 (plazo) | FRESCA |
| Remuneración de reservas al tipo oficial | derived:IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-04 · 4 % | — | FRESCA |
| 10Y nominal par yield | IUDMNPY | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDMNPY&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 5.2402 % | — | FRESCA |
| 5Y nominal par yield | IUDSNPY | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSNPY&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 4.9085 % | — | FRESCA |
| 20Y nominal par yield | IUDLNPY | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDLNPY&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 5.5274 % | — | FRESCA |
| Percentil 10 de SONIA | IUDZLS6 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDZLS6&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 3.95 % | 2026-12-07 (plazo) | FRESCA |
| Percentil 25 de SONIA | IUDZLS7 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDZLS7&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 3.97 % | 2026-12-07 (plazo) | FRESCA |
| Percentil 75 de SONIA | IUDZLS8 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDZLS8&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 4 % | 2026-12-07 (plazo) | FRESCA |
| Percentil 90 de SONIA | IUDZLS9 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDZLS9&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 4 % | 2026-12-07 (plazo) | FRESCA |
| Volumen de transacciones SONIA | IUDZLT2 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDZLT2&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 53686 GBP millions | 2026-12-07 (plazo) | FRESCA |
| Tipo de préstamo del OSF | derived:IUDBEDR+OSF | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-04 · 4.15 % | — | FRESCA |
| Tipo de depósito del OSF | derived:IUDBEDR−OSF | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-04 · 3.85 % | — | FRESCA |
| SONIA 10th percentile − Bank Rate | derived:IUDZLS6-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -5 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 25th percentile − Bank Rate | derived:IUDZLS7-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -3 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 75th percentile − Bank Rate | derived:IUDZLS8-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 0 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA 90th percentile − Bank Rate | derived:IUDZLS9-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 0 bps | 2026-12-07 (plazo) | FRESCA |
| Dispersión de SONIA | derived:IUDZLS9-IUDZLS6 | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · 5 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA menos Bank Rate | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -1.4 bps | 2026-12-07 (plazo) | FRESCA |
| Media de cinco sesiones de SONIA menos Bank Rate | derived:IUDSOIA-IUDBEDR | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -1.426 bps | 2026-12-07 (plazo) | FRESCA |
| Posición de SONIA en la banda | derived:IUDSOIA-IUDBEDR/OSF_WIDTH | [BoE IADB](https://www.bankofengland.co.uk/boeapps/database/_iadb-FromShowColumns.asp?csv.x=yes&Datefrom=01%2FOct%2F2026&Dateto=08%2FDec%2F2026&SeriesCodes=IUDSOIA%2CIUDBEDR&CSVF=TT&UsingCodes=Y&VPD=Y&VFD=N) | daily | 2026-12-03 · -0.0933 ratio | 2026-12-07 (plazo) | FRESCA |
| alias (deposit rate = Bank Rate) | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -1.4 bps | 2026-12-07 (plazo) | FRESCA |
| SONIA − OSF ceiling | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -16.4 bps | 2026-12-07 (plazo) | FRESCA |
| 10Y − 5Y gilt par (bps) | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · 33.17 bps | — | FRESCA |
| 20Y − 10Y gilt par (bps; long-end supply/term premium) | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · 28.72 bps | — | FRESCA |
| Bank Rate − 5Y (bps; > 0 = market prices cuts) | Cálculo | BoE o derivada de observaciones publicadas | daily | 2026-12-03 · -90.85 bps | — | FRESCA |

## Resultado de las cuatro capas

| Capa | Señal | Puntuación | Último dato de capa | Referencia B |
|---|---|---:|---|---|
| Banco central | INJECTION | 0.85 | 2026-12-02 | SIN CONTRADICCIÓN |
| Tesoro | NO NEW DATA | — | 2026-12-07 | SIN DATO NUEVO |
| Transmisión | NO NEW DATA | — | 2026-12-04 | SIN DATO NUEVO |
| Tipos y mercado monetario | FLOOR INTACT | 0.5 | 2026-12-04 | SIN DATO NUEVO |

El gilt 5y retrasado retira la votación de transmisión. La falta de efectivo de liquidación retira la votación fiscal. Los detalles de la ejecución real están en `notes/quality_real.json`.
