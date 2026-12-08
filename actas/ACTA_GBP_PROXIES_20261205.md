# Acta GBP PROXIES · orden del 5-dic y apertura t597u/t598u del 8-dic-2026

Las órdenes de Sander conservan los pesos BC 0,45, tipos 0,35, fiscal 0,10 y banca 0,10. La referencia B vigente pesa 0,15 y A pesa 0,85. Fuera de calendario A pesa 1. La mayoría de B usa el cambio de cada lectura y un signo coherente con su capa. Una contradicción reduce la confianza un nivel y conserva la dirección de A. La capa de tipos carece de B por orden. El fragmento incompleto de §1.5 se dejó sin reconstruir. Para la banda se aplicó t580u §2 regla 3.

## Relojes y verificación

- El BoE fecha SONIA y los percentiles y el volumen por el día de las transacciones. Se publica a las 09:00 de Londres en T+1 y está disponible gratis en IADB antes de las 10:00 de T+2. Cada diferencial hace una intersección exacta con IUDBEDR, sin trasladar el tipo de otra fecha. El 3-dic SONIA fue 3,986%, el Bank Rate del mismo día fue 4,00%, el spread −1,40 pb y la dispersión 5 pb. El siguiente dato se esperaba el 8-dic a las 10:00 de Londres. [BoE SONIA](https://www.bankofengland.co.uk/markets/sonia-benchmark)
- La edición Weekly Report del 2-dic salió el jueves 3. El motor pidió IADB el 3 a las 15:30Z y el 4 a las 08:45Z, cuando la última edición disponible en la base era la del 25-nov. El carril daily repite ahora el lote semanal una vez por ejecución y aplica un día hábil de margen de IADB. En el refresco real el saldo fue £656,074 bn al 2-dic y el informe de frescura quedó CURRENT. [Weekly Report del 2-dic](https://www.bankofengland.co.uk/weekly-report/2026/2-december-2026)
- Los datos de esta acta proceden del refresco real del 8-dic a las 03:45:33 UTC, más una reproducción local de esos datos para aplicar los ajustes de salida y las traducciones. En las tablas, «—» en publicación indica que no se acreditó el día exacto de publicación de la serie. Las fechas T+2 y T+1 marcadas por regla son plazos de publicación.

## Programa del APF y financiación

Desde octubre de 2026 el objetivo de política monetaria es reducir los £368bn de gilts de política monetaria a cero al cierre de 2034. La senda media es £46bn anuales, de los cuales £20bn corresponderían a ventas anuales una vez iniciadas. Los £120bn más largos respaldarán billetes. La subasta del 14-sep liquidó el 15-sep. El Market Notice del 17-sep pausó las subastas de mercado mientras se estudian ventas al Gobierno. YWWZOG2 registra 0 en la semana del 2-dic y YWWB9T9 £482,442bn en coste de compra. [Decisión del MPC](https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/2026/september-2026) · [Pausa del 17-sep](https://www.bankofengland.co.uk/markets/market-notices/2026/asset-purchase-facility-gilt-sales-market-notice-17-september-2026) · [Calendario de ventas Q3](https://www.bankofengland.co.uk/markets/market-notices/2026/june/apf-gilt-sales-market-notice-19-june-2026)

El Bank Rate remunera las reservas y el STR a una semana se adjudica íntegramente al Bank Rate. El ILTR aporta seis meses mediante subasta competitiva. El escalón de ±25 a ±15 pb del OSF entró en vigor el 8-dic-2025 y delimita la era. El suelo operativo que ancla la banda es la remuneración de reservas al Bank Rate. Con Bank Rate de 4%, el préstamo OSF es 4,15% y su depósito 3,85%. El saldo de STR puede subir por demanda ordinaria de reservas. El indicador de tensión de repos combina un salto de STR o ILTR con SONIA o su percentil 90 por encima del Bank Rate. [Herramientas SMF](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/our-tools) · [Market Notice del 8-dic-2025](https://www.bankofengland.co.uk/markets/market-notices/2025/december/update-to-lending-and-deposit-spread-of-operational-standing-facility-market-notice-8-dec-2025)

| Tramo IADB | Sesiones | Mínimo | Mediana | Máximo |
|---|---:|---:|---:|---:|
| 2022-09 a 2023-12 | 335 | −7,41 | −7,02 | −5,81 |
| 2024 | 254 | −6,37 | −5,00 | −4,97 |
| 2025-01-01 a 2025-12-07 | 237 | −5,00 | −3,34 | −2,59 |
| 2025-12-08 a 2026-12-03 | 251 | −2,69 | −1,99 | −1,39 |

La media de cinco sesiones de la nueva era va de −2,574 a −1,426 pb. Hay 0 días ≥0 pb, 0 días ≥+1 pb, 0 FRICTION y 0 STRESS con el suelo aprobado en t598u. Los percentiles de la regla usan exclusivamente medias anteriores de la era. Con menos de 120 sesiones aparece ERA_THIN. FRICTION requiere media por encima de p80 y 0 pb. La entrada en STRESS requiere media >p97, suelo absoluto, dato diario >p80 e intervención discrecional documentada dentro de las cinco sesiones. Sale con media <p90 o dato diario ≤p80. La prueba sintética verifica el filtro de intervención. Solo se conoce el uso OSF por periodo de mantenimiento. Su fecha de referencia no identifica un uso discrecional dentro de las cinco sesiones. [Validación del histórico](../validation/gbp_funding_stress.csv) · [Distribuciones y recuentos](../validation/gbp_t597u_era.json)

| Corte aprobado | Offset | Posición con techo actual de +15 pb | Origen |
|---|---:|---:|---|
| STRESS alto | +0 pb | 0 | Geometría de reservas remuneradas al Bank Rate. +1,99 pb sería simétrico a la mediana observada |
| WATCH alto | −0,995 pb | −0,0663 | Mitad del recorrido desde la mediana −1,99 pb hasta el Bank Rate |
| FLOOR LEAK WATCH | <−2,69 pb | <−0,1793 | Mínimo observado de la era |
| FLOOR LEAK | ≤−3,98 pb | ≤−0,2653 | Doble de la mediana de la era |

Los cuatro offsets y los saltos semanales de STR (£8,31264bn) e ILTR (£3,65442bn) llevan el origen «Decisión de Sander del 8-dic-2026 (t598u)» y estado aprobado. El suelo STRESS está activo en la lectura que vota. La sección t598u recoge el control de los seis cortes y la reproducción de los saltos.

## Las tres piezas del Tesoro · registro t597u

La sección t598u al final del acta actualiza el cálculo y la verificación de los vencimientos del APF.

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

## Eventos y calendario · registro t597u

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

## Resultado de las cuatro capas · captura t597u

| Capa | Señal | Puntuación | Último dato de capa | Referencia B |
|---|---|---:|---|---|
| Banco central | INJECTION | 0.85 | 2026-12-02 | SIN CONTRADICCIÓN |
| Tesoro | NO NEW DATA | — | 2026-12-07 | SIN DATO NUEVO |
| Transmisión | NO NEW DATA | — | 2026-12-04 | SIN DATO NUEVO |
| Tipos y mercado monetario | FLOOR INTACT | 0.5 | 2026-12-04 | SIN DATO NUEVO |

El gilt 5y retrasado retira la votación de transmisión. La falta de efectivo de liquidación retira la votación fiscal. Los detalles de la ejecución real están en `notes/quality_real.json`.

## t598u · decisión del 8-dic-2026

### Constantes y control histórico

| Constante aprobada | Condición | Corte de la banda |
|---|---|---:|
| Suelo STRESS | SONIA publicada IUDSOIA menos Bank Rate del mismo día ≥ +0 pb | 0 ÷ 15 |
| WATCH alto | ≥ −0,995 pb antes de STRESS | −0,995 ÷ 15 |
| FLOOR LEAK WATCH | < −2,69 pb y > −3,98 pb | −2,69 ÷ 15 |
| FLOOR LEAK | ≤ −3,98 pb | −3,98 ÷ 15 |
| Salto semanal STR | Δ RPWB67A > £8,31264bn | — |
| Salto semanal ILTR | Δ RPWZ4TJ > £3,65442bn | — |

El origen de las seis constantes es «Decisión de Sander del 8-dic-2026 (t598u)». La entrada en STRESS aplica el suelo a la SONIA publicada del día y a su media de cinco sesiones, con p97 de medias previas, dato diario por encima de p80 previo y apoyo discrecional documentado. Los percentiles de la distribución de transacciones SONIA quedan como contexto en tipos. El techo de +15 pb se toma del marco OSF y los cortes de la banda se dividen por esa distancia. Los tests cubren el valor exacto y ambos lados de cada corte. [Market Notice del 8-dic-2025](https://www.bankofengland.co.uk/markets/market-notices/2025/december/update-to-lending-and-deposit-spread-of-operational-standing-facility-market-notice-8-dec-2025) · [Herramientas SMF](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/our-tools)

| Sesiones de la era 8-dic-2025 a 3-dic-2026 | ≥ suelo STRESS | STRESS | FRICTION | WATCH alto | FLOOR LEAK WATCH | FLOOR LEAK |
|---:|---:|---:|---:|---:|---:|---:|
| 251 | 0 | 0 | 0 | 0 | 0 | 0 |

El p97 fijado para cada facilidad sale de 52 variaciones semanales al 2-dic. El primer saldo de apertura es el del 3-dic-2025. En la reproducción, el p97 que se compara en cada semana usa solo observaciones anteriores. La comparación con las constantes aprobadas queda como contraste retrospectivo. [Recuentos de SONIA](../validation/gbp_t597u_era.json) · [Reproducción de saltos](../validation/gbp_t598u_repo_jumps.md)

### Financiación neta y conciliación semanal

Se calcula cada operación por ISIN y fecha de liquidación de D2.1E. Para un gilt convencional el efectivo es nominal × (precio limpio + interés corrido) ÷ 100. D1A aporta el cupón y sus fechas semestrales. El corrido se obtiene con días naturales transcurridos sobre días naturales del periodo por cupón/2. En la ventana ex-dividendo de la orden el numerador es la diferencia negativa hasta el siguiente cupón, con siete días hábiles de Londres. El prospecto de GB00BWBR1P52 confirma el primer cupón corto del 22-nov, con corrido desde la emisión inicial y denominador del periodo completo. El registro conserva los términos de D1A por ISIN cuando vence un gilt. [D2.1E](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D2.1E) · [D1A](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D1A) · [Convenciones del DMO](https://www.dmo.gov.uk/publications/gilt-market/formulae-and-examples/) · [Primer cupón de GB00BWBR1P52](https://www.dmo.gov.uk/media/mh2pkmjz/prosp030926.pdf)

Para indexados se aplica el ratio oficial de la fecha de liquidación al precio limpio real y al corrido real. Se acreditaron GB00BT7HZZ68 el 7-oct a 1,07343, GB00BNNGP551 el 23-oct a 1,43348 y GB00BT7J0134 el 25-nov a 1,07665. En este último se usa el precio limpio 88,799 de su resultado oficial. Si el ratio o las fechas de pago faltan, la fecha queda retenida. Las letras usan nominal × AVERAGE_PRICE_GBP ÷ 100 en la emisión y principal a la par en el vencimiento. Una emisión drena reservas (−) y amortizar o recomprar las añade (+). Del vencimiento convencional del 22-oct se excluyen £5.742,8m de nominal en poder del APF. Los pagos de cupón como flujo fiscal se mantienen aparte. [Ratio 7-oct](https://www.dmo.gov.uk/media/rp0pl2s2/pr290926.pdf) · [Ratio 23-oct](https://www.dmo.gov.uk/media/f5metidf/pr151026.pdf) · [Ratio 25-nov](https://www.dmo.gov.uk/media/a25fpqeh/prosp251126.pdf#page=5) · [Resultado 25-nov](https://www.dmo.gov.uk/media/2axe4sdp/pr241126.pdf) · [D2.2D](https://www.dmo.gov.uk/data/XmlDataReport?reportCode=D2.2D)

Cada semana se identifica por su miércoles de cierre. Se suma el efectivo DMO desde el jueves hasta el miércoles, usando el huso y las sesiones hábiles de Londres. Se exige una captura D1A por sesión y cobertura de ambos informes de liquidación. Se compara la suma, redondeada al millón de libras más cercano con los empates alejándose de cero, con el residuo reconstruido a partir de saldos publicados al millón en dos miércoles consecutivos. Fórmula del residuo: Δ reservas − Δ STR − Δ ILTR − Δ préstamo APF − Δ TFSME − Δ Ways and Means + Δ billetes. El cuadro registra residuo menos neto redondeado. El Weekly Report agrega el resto de contrapartes dentro del residuo, por lo que un cierre contable de reservas no acredita por sí mismo la financiación del Tesoro. Ninguna semana comparable cierra y falta una línea oficial separada para verificar cuatro cierres consecutivos. [Weekly Report del BoE](https://www.bankofengland.co.uk/weekly-report/balance-sheet-and-weekly-report) · [Conciliación completa y piernas](../validation/gbp_t598u_net_financing_reconciliation.csv)

| Semana jueves–miércoles | Sesiones D1A | Financiación DMO, M£ | Residuo BoE, M£ | Diferencia a M£ | Comparación |
|---|---:|---:|---:|---:|---|
| 2026-09-03 a 2026-09-09 | 1/5 | — | −1.478 | — | Incompleta |
| 2026-09-10 a 2026-09-16 | 5/5 | −6.199,465393 | −4.422 | 1.777 | Difiere |
| 2026-09-17 a 2026-09-23 | 5/5 | −4.919,047084 | 3.260 | 8.179 | Difiere |
| 2026-09-24 a 2026-09-30 | 5/5 | −4.588,061070 | 3.354 | 7.942 | Difiere |
| 2026-10-01 a 2026-10-07 | 5/5 | −2.190,899737 | −803 | 1.388 | Difiere |
| 2026-10-08 a 2026-10-14 | 5/5 | −3.515,222645 | −1.417 | 2.098 | Difiere |
| 2026-10-15 a 2026-10-21 | 5/5 | — | −16.734 | — | Incompleta |
| 2026-10-22 a 2026-10-28 | 5/5 | 21.072,624164 | 39.549 | 18.476 | Difiere |
| 2026-10-29 a 2026-11-04 | 5/5 | −2.850,061683 | 367 | 3.217 | Difiere |
| 2026-11-05 a 2026-11-11 | 5/5 | −913,975609 | 2.112 | 3.026 | Difiere |
| 2026-11-12 a 2026-11-18 | 5/5 | −7.911,226085 | −189 | 7.722 | Difiere |
| 2026-11-19 a 2026-11-25 | 5/5 | −4.661,839840 | −32 | 4.630 | Difiere |
| 2026-11-26 a 2026-12-02 | 5/5 | −4.651,734341 | −210 | 4.442 | Difiere |

La semana del 9-sep es parcial porque el archivo D1A comienza ese miércoles. El 21-oct se retiene por una caída de £0,096m de nominal de GB00BSQNRC93 en D1A sin operación correspondiente en D2.1E. El resto de fechas de la tabla con efectivo tiene sus piernas completas con las fuentes disponibles. Para la semana del 2-dic se publican **−£4.651,734341m** como **Net Treasury financing (approximation: clean + accrued)**, contexto sin voto. Fiscal flow ex financing queda diferido. Los cortes de precios que trae D2.1E limitan la precisión respecto de los avisos de adjudicación.

### Horarios y retenidas

IADB se actualiza con objetivo de 10:00 Londres en días hábiles y publica las series de tipos entre T+1 y T+2 según el código. Las preguntas de Estadísticas describen las 09:30 Londres como hora ordinaria de Interest & Exchange rates. Se usa en config el límite IADB de 10:00 para T+1 de IUDSNPY conforme a la orden y un día hábil de margen. El BoE publica los ficheros de curvas, incluido OIS, con objetivo de mediodía Londres en T+1. La capa de banca utiliza las cuatro series en la misma fecha de referencia y verifica los plazos por fuente. El cron daily corre a las 10:30 UTC (11:30 WAT, 10:30 Londres en invierno), después del objetivo IADB y antes del objetivo de los ficheros de curvas ese día. El cron weekly corre el jueves a las 15:30 UTC (16:30 WAT, 15:30 Londres en invierno). Los demás crons GBP son 09:00 UTC el día 22, 11:00 UTC el día 2 y 05:00 UTC el día 1 (10:00, 12:00 y 06:00 WAT, respectivamente). Se ajustó el calendario en config. El test del cron comprueba que la serie entra en retenidas al vencer el plazo más el margen. [Ayuda oficial IADB](https://www.bankofengland.co.uk/boeapps/database/Help.asp) · [FAQ de Estadísticas](https://www.bankofengland.co.uk/statistics/faqs) · [Publicación de curvas](https://www.bankofengland.co.uk/statistics/yield-curves) · [Workflow](../.github/workflows/refresh-gbp.yml)

`gilt_redeemed_apf` se comprueba contra la fecha de cada vencimiento del perfil oficial y se retiene cuando vence el margen de un día hábil UK sin observación del evento. El vencimiento del 22-oct se verifica con el perfil XLSX archivado al 9-sep y tras la última venta de septiembre, la fecha de amortización oficial DMO y el descenso del stock del APF de £488.149m a £482.442m entre 21 y 28-oct en coste de compra (−£5.707m), con ventas publicadas de cero; el nominal del perfil son £5.742,8m. El próximo vencimiento del perfil vivo es el 22-jul-2027. [Perfil XLSX del APF](https://www.bankofengland.co.uk/-/media/boe/files/markets/asset-purchase-facility/table-for-website.xlsx) · [Anuncio público del vencimiento](https://www.bankofengland.co.uk/speech/2026/september/dave-ramsden-speech-on-quantitative-tightening) · [Series de operaciones del BoE](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/results-and-usage-data)

bond_2y, bond_30y, gilt_gc_repo y gc_minus_policy_bps: sin fuente oficial gratuita.

La lista final de series retenidas contiene la cobertura y cola de subastas de gilts (`dmo_gilt_auction`), con causa «fuente bloqueada por captcha (DMO)» y gemelo «source blocked by CAPTCHA (DMO)». Es contexto. El gilt a cinco años, la transmisión, el vencimiento del APF y la financiación semanal tienen un dato publicable en esta captura.

### Capas y comprobaciones

| Capa | Estado | Puntuación | Último dato de capa | Series que votan |
|---|---|---:|---|---|
| Banco central | INJECTION | 0,85 | 2-dic-2026 | A 0,85 · Δ STR + Δ ILTR − ventas semanales APF. B 0,15 · uso OSF de depósito y préstamo, periodo de mantenimiento 17-sep, estable. |
| Tesoro | NO NEW DATA | — | 7-dic-2026, deuda negociable como contexto | Sin serie A autorizada mientras se concilia la financiación. Referencias B con peso efectivo 0. |
| Banca | INJECTION | 1,00 | 4-dic-2026 | A 0,85 · cambios de SONIA−Bank Rate, OIS 2 y 5 años e IUDSNPY. B 0,15 · referencias vigentes de Money & Credit y tipos efectivos al 31-oct, por mayoría. |
| Tipos | FLOOR INTACT | 0,50 | 7-dic-2026, Bank Rate; SONIA al 4-dic | A 1,00 · media SONIA−Bank Rate a cinco sesiones y componentes de curvas 10Y−5Y y Bank Rate−5Y. |

Las referencias B que participaron en banca fueron `m4_ex`, `m4_ex_change`, `m4_lending_ex`, `m4_lending_ex_change`, `lending_to_individuals`, `lending_to_individuals_change`, `secured_lending_change`, `mortgage_approvals`, `consumer_credit_change`, `pnfc_lending`, `pnfc_lending_change`, `household_m4`, `m4_total`, `new_lending_effective_rate` y `new_pnfc_effective_rate`.

Se regeneraron los tres fixtures de repo y los dos del APF desde XLSX oficiales. D1A se obtuvo de la captura XML oficial a 9-sep y D2.2D del XML oficial a 8-dic. Los siete CSV respetan las cabeceras de c87d52fc2. `python -m ingest.tests_v04 --ccy gbp` pasa 15 de 16 comprobaciones. La restante presupone £4.500m de letras el 7-sep, mientras que el nominal total del XML oficial es £4.499,997m. Se conserva la precisión de la fuente. Se requiere decisión sobre el redondeo del test inmutable.

Se efectuó una sola descarga en vivo por el carril daily. La captura se cerró localmente sobre los datos adquiridos tras corregir la evaluación de la alerta de banca. El replay también preservó la traducción explícita de la causa de retención DMO. Los plazos del esquema y el log se verifican sobre la emisión resultante.

## t599u · Decisión del 8-dic-2026

### Voto fiscal y semana al 2-dic

La entrada A es `exchequer_residual_weekly`, **Exchequer flow to reserves (weekly identity, approximation)** / **Flujo del Exchequer a las reservas (identidad semanal, aproximación)**. La fórmula de `ingest/ops_gbp.py` es **ΔR − ΔSTR − ΔLTR − ΔAPF − ΔTFSME − ΔW&M + ΔNotes**, con RPWB55A para billetes. En la ecuación de reservas, la emisión de billetes entra como −ΔNotes. Al despejar el flujo del Exchequer, +ΔNotes ya corrige ese drenaje y se aplica una sola vez. Para el 2-dic, Δ billetes fue +417 M£ y el flujo residual fue −210 M£. El signo negativo indica drenaje. [Weekly Report del 2-dic](https://www.bankofengland.co.uk/weekly-report/2026/2-december-2026)

Cada dato se fecha por el miércoles de cierre. La semana fija jueves–miércoles exige las siete observaciones de saldo en ese miércoles y en el miércoles anterior. Si falta una pierna o un cierre, esa semana queda fuera del voto y de las bandas. La era comienza el 8-dic-2025 y se aplica a la fecha de referencia de cada cierre. Para cada semana, p20 y p80 son las observaciones ordenadas de rango ⌈0,20 × n⌉ y ⌈0,80 × n⌉ entre las semanas completas anteriores de la era. Se conserva el mínimo de **20** de la banda bilateral de `ingest.thresholds.signal_band`. A vale −1 si el flujo es negativo y alcanza p20 por abajo, +1 si es positivo y alcanza p80 por arriba, y 0 en el resto de la banda. El peso fiscal es 0,10. Con una referencia B vigente se aplica la mezcla A 0,85 / B 0,15. El `method_tag` **gbp_t599u_exchequer_weekly** reinicia el reloj de la capa en la primera lectura del método. [Configuración GBP](../config/gbp.json)

| Cierre | Flujo, M£ | p20, M£ | p80, M£ | Semanas previas | A | B vigente | Estado | Puntuación |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| 2-dic-2026 | −210 | −2.716 | +2.181 | 51 | 0 | +1 | NEUTRAL | +0,15 |

En la captura del 8-dic, el motor da NEUTRAL con la capa fiscal vacía y con la capa nueva. La puntuación ponderada pasa de 0,731 a 0,672. El CSV conserva las bandas semanales y el resultado verificable de esa captura. **PARADA** para contar los días de variación en la era. El archivo de régimen contiene 14 cortes semanales y el replay v0.4 reproduce una metodología anterior en otra malla. Faltan los datos diarios as-of de las otras capas para verificar el recuento. [Reproducción fiscal y resultado de la captura](../validation/gbp_t599u_fiscal_regime_replay.csv)

### Conciliación con el DMO

El seguimiento público del remit 2026–27 da estas ventas acumuladas de gilts del 1-abr al 3-dic-2026, en M£. El total incluye subastas, opciones posteriores a subasta, sindicaciones y tenders. [DMO, Progress against the current remit](https://www.dmo.gov.uk/dmo_static_reports/currentremit.pdf)

| Convencional corto | Convencional medio, incluidos verdes | Convencional largo | Indexados | Total |
|---:|---:|---:|---:|---:|
| 91.345 | 65.235 | 5.687 | 21.806 | 184.073 |

La serie propia aporta 62.638,463975 M£ de efectivo de 23 liquidaciones observadas entre el 9-sep y el 2-dic, en signo positivo de ventas. **PARADA** para conciliar el mismo ejercicio por sector. La cobertura D1A empieza el 9-sep y el DMO incluye en el remit el tender del 3-dic, cuyo registro D2.1E está fechado por su liquidación el 4-dic. La diferencia queda vacía en el CSV. **Net Treasury financing (approximation: clean + accrued)** sigue publicada como contexto sin voto. [Conciliación del remit](../validation/gbp_t599u_remit_reconciliation.csv) · [Resultado DMO del tender del 3-dic](https://www.dmo.gov.uk/media/fhkjonwn/031226conventional.pdf)

### D1A y comprobaciones

La semana del 15 al 21-oct se publica con −10.015,755598 M£ de financiación neta y la nota «unexplained −0,096 M£ in D1A amount in issue (GB00BSQNRC93), immaterial». El importe sin explicar no se imputa a ninguna pierna de efectivo. Hasta 1 M£ por gilt y semana, inclusive, se anotan las diferencias D1A sin explicar. Por encima se retiene la semana. Para aplicar el límite se suman las magnitudes de los movimientos sin explicar de cada gilt. El origen en config es «Decisión de Sander del 8-dic-2026 (t599u)». Posibles causas a comprobar cuando se pueda, compra o venta de la cartera del DMO, recompra o cancelación, conversión. [Conciliación D1A](../validation/gbp_t599u_d1a_reconciliation.csv)

`python -m ingest.tests_v04 --ccy gbp` pasa 16/16. La única aserción existente editada admite ±0,01 M£ por operación para las tres licitaciones del 4-sep liquidadas el 7-sep, con el motivo «redondeo del precio medio en D2.2D». El test comprueba 500,000, 2.000,000 y 1.999,997 M£ frente a 500, 2.000 y 2.000 M£. Las nuevas pruebas cubren cronología de bandas, signo, semana incompleta, reinicio del reloj y ambos lados del umbral D1A. La emisión de esta acta procede de la reproducción local de las capturas existentes.

| Capa | Peso | Estado | Puntuación | Fecha de capa | Series que votan |
|---|---:|---|---:|---|---|
| Banco central | 0,45 | INJECTION | 0,85 | 2-dic | A · Δ semanal STR RPWB67A + Δ ILTR RPWZ4TJ − ventas APF YWWZOG2. B · OSF préstamo YWMB84C y depósito YWMB85C del 17-sep, estable. |
| Tesoro | 0,10 | NEUTRAL | 0,15 | 2-dic | A · `exchequer_residual_weekly`. B · `cgncr`, `cg_expenditure`, `cg_receipts`, `psnb_ex`, `interest_paid_private` y `psnd` al 31-oct, mayoría inyecta. |
| Banca | 0,10 | INJECTION | 1,00 | 4-dic | A · cambios de SONIA−Bank Rate, OIS 2y y 5y, e IUDSNPY. B · las trece series Money & Credit del cuadro t598u y los tipos efectivos CFMBJ95 y CFMBJ82 al 31-oct. |
| Tipos | 0,35 | FLOOR INTACT | 0,50 | 7-dic Bank Rate, SONIA al 4-dic | A · `funding_stress_5d`, `curve_10y_5y_bps` y `policy_minus_5y_bps`. |

## t600u · Decisión del 8-dic-2026

sin historial diario con el motor t598u; recuento pendiente

Cuando haya cuatro semanas de historial diario con el motor nuevo, se entregará el recuento de días en que el régimen general habría cambiado con la capa fiscal nueva frente a la capa vacía. Los 14 cierres semanales quedan fuera del recuento.

La financiación neta del Tesoro sigue como contexto sin voto.

### (b) Efectivo de liquidación frente a los avisos del DMO

**PARADA.** El aviso de la subasta corta del 14-oct publica el precio limpio medio redondeado (98,959 £ por £100 nominal). Los avisos de la emisión inicial del 10-sep del mismo gilt y de la subasta del 1-dic del gilt 2032 también publican precios limpios. El informe D2.1A presenta 4.947,96 M£ para el 14-oct en su columna de efectivo, frente a 4.968,865489 M£ con el corrido. La cifra del informe corresponde al precio limpio dentro de la precisión del precio medio publicado. El desglose deja pendiente el contraste del efectivo de liquidación para el corto. [Aviso 10-sep](https://www.dmo.gov.uk/media/04kp4vcs/100926conventional.pdf) · [Aviso 1-dic](https://www.dmo.gov.uk/media/fd1oj3cz/011226conventional.pdf) · [DMO D2.1A](https://dmo.gov.uk/umbraco/surface/PDFReport/GetDataExport?reportCode=D2.1A)

El efectivo propio se obtiene de `ingest.fiscal_gbp.gilt_cash` con D2.1E, D1A y la configuración GBP, en signo positivo de ventas. El precio limpio y el corrido se expresan por £100 nominal. Para las dos sindicaciones, los avisos dan proceeds aproximados con un decimal en miles de M£. Se aplica media unidad publicada (±50 M£). Para el gilt largo D2.1E da 93,80 y el aviso da 93,806. La comparación de proceeds solo acredita la precisión de la cifra publicada. [CSV de validación](../validation/gbp_t600u_auction_validation.csv)

| Categoría · gilt | ISIN | Subasta o sindicación | Liquidación | Nominal (M£) | Limpio usado | Corrido | Ratio | Efectivo propio (M£) | Efectivo de liquidación DMO (M£) | Propio − DMO (M£) | Tolerancia (M£) | Aviso DMO |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Corto · 4⅝% Treasury Gilt 2030 | GB00BWBR1P52 | 2026-10-14 | 2026-10-15 | 5.000 | 98,95 | 0,427309782609 | 1 | 4.968,865489 | — | — | — | [Resultado de subasta](https://www.dmo.gov.uk/media/vlqppg5j/141026conventional.pdf) |
| Largo · 5⅜% Treasury Gilt 2056 | GB00BT7J0241 | 2026-09-08 | 2026-09-09 | 4.250 | 93,80 | 0,584239130435 | 1 | 4.011,330163 | ≈4.000 | +11,330163 | 50 | [Resultado de sindicación](https://www.dmo.gov.uk/media/a0sirgel/pr080926.pdf) |
| Indexado · 1⅞% Index-linked Treasury Gilt 2049 | GB00BT7J0134 | 2026-11-24 | 2026-11-25 | 3.750 | 88,799 | 0,331491712707 | 1,07665 | 3.598,587896 | ≈3.600 | −1,412104 | 50 | [Resultado de sindicación](https://www.dmo.gov.uk/media/2axe4sdp/pr241126.pdf) |

### (a) Conciliación entre remits

El remit archivado del 12-ago registra 111.142 M£ acumulados y el del 3-dic registra 184.073 M£. La diferencia de 72.931 M£ incluye tres operaciones previas al 9-sep. D2.1A publica 3.985,67 M£ para el 18-ago, 4.823,21 M£ para el 25-ago y 853,22 M£ para el 3-sep, con las PAOF que se ejercieron. Descontados esos 9.662,10 M£, el tramo comparable del remit queda en 63.268,90 M£. [Remit archivado del 12-ago](https://web.archive.org/web/20260812170545id_/https://dmo.gov.uk/dmo_static_reports/currentremit.pdf) · [Remit del 3-dic](https://www.dmo.gov.uk/dmo_static_reports/currentremit.pdf) · [DMO D2.1A](https://dmo.gov.uk/umbraco/surface/PDFReport/GetDataExport?reportCode=D2.1A)

Las 24 operaciones propias suman 63.657,158948 M£ en signo de ventas. Incluyen 1.018,694973 M£ del tender del 3-dic liquidado el 4-dic. La diferencia al restar el efectivo propio del remit ajustado es −388,258948 M£. En la base del DMO, los resultados de subastas y tenders suman 55.711,22 M£ en el tramo. Al añadir 7.557 M£ de sindicaciones según la diferencia de acumulados se obtienen 63.268,22 M£, a 0,68 M£ del remit ajustado. Los remits expresan los acumulados al millón. El efectivo propio incorpora corrido y utiliza la precisión de los precios disponibles en el motor. En el tender final D2.1PROF9 publica 1.017,72 M£ a un precio medio de 81,418 y el remit muestra 1.018 M£. [Resultados de tenders del DMO](https://dmo.gov.uk/umbraco/surface/PDFReport/GetDataExport?reportCode=D2.1PROF9) · [Aviso del 3-dic](https://www.dmo.gov.uk/media/fhkjonwn/031226conventional.pdf)

## t601u · Parte limpia de la financiación GBP

**PARADA en el punto 1.** Las 22 subastas y tenders cumplen el redondeo operación por operación. Las dos sindicaciones exceden sus tolerancias, y el total limpio supera en **14,939651535300 M£** los resultados de la tarea D y en **14,259651535300 M£** el remit ajustado. El límite del tramo es 1 M£ en ambas comparaciones. [CSV de las 24 operaciones](../validation/gbp_t601u_clean_part.csv)

Se reproduce el tramo de la tarea D desde la liquidación del 9-sep hasta el tender negociado el 3-dic y liquidado el 4-dic. La primera sindicación se negoció el 8-sep y se liquidó el 9-sep. Se usa el nominal de D2.1E, incluidas las adjudicaciones vía PAOF, y el precio de aceptación o emisión a tres decimales, disponible para los 24 casos. El efectivo limpio es nominal × precio / 100, multiplicado por el ratio de liquidación en los tres indexados. La tolerancia de precio es nominal × 0,0005 / 100 con el mismo ratio para compararla en efectivo. Una fila cumple si la diferencia cabe en esa tolerancia o en la del importe. El CSV registra ambas tolerancias y el limpio previo a la indexación. [D2.1E archivado](../logs/gbp/raw/dmo_d21e.xml) · [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf)

| Operación | Liquidación | ISIN | Nominal (M£) | Precio limpio | Ratio | Limpio (M£) | DMO (M£) | Diferencia (M£) | Tolerancia (M£) | Fuente |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-09-08 | 2026-09-09 | GB00BT7J0241 | 4250 | 93,806 | 1 | 3986,755 | 3979 | **+7,755** | 0,5 | [Aviso 8-sep](../ingest/fixtures/t600u/pr080926.pdf) · [Resumen 6-nov](../ingest/fixtures/t601u/pr061126.pdf) |
| 2026-09-10 | 2026-09-11 | GB00BWBR1P52 | 5000 | 99,466 | 1 | 4973,3 | 4973,30 | 0,00 | 0,025 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-09-15 | 2026-09-16 | GB00B6460505 | 750 | 86,516 | 1 | 648,87 | 648,87 | 0,00 | 0,005 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-09-15 | 2026-09-16 | GB00BLPK7227 | 1250 | 90,427 | 1 | 1130,3375 | 1130,34 | −0,0025 | 0,00625 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-09-22 | 2026-09-23 | GB00BWGDRG14 | 5527,749 | 98,953 | 1 | 5469,87346797 | 5469,86 | +0,01346797 | 0,027638745 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-09-29 | 2026-09-30 | GB00BWBR1N39 | 5312,5 | 96,154 | 1 | 5108,18125 | 5108,18 | +0,00125 | 0,0265625 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-10-06 | 2026-10-07 | GB00BT7HZZ68 | 1250 | 93,960 | 1,07343 | 1260,7435350 | 1260,74 | +0,0035350 | 0,0067089375 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [Ratio de liquidación](../ingest/fixtures/t601u/pr290926.pdf) |
| 2026-10-07 | 2026-10-08 | GB00BMBL1G81 | 1500 | 94,761 | 1 | 1421,415 | 1421,42 | −0,005 | 0,0075 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-10-07 | 2026-10-08 | GB00BMGR2809 | 1000 | 80,497 | 1 | 804,97 | 804,97 | 0,00 | 0,005 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-10-13 | 2026-10-14 | GB00BMF9LF76 | 500 | 72,676 | 1 | 363,38 | 363,38 | 0,00 | 0,005 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-10-14 | 2026-10-15 | GB00BWBR1P52 | 5000 | 98,959 | 1 | 4947,95 | 4947,96 | −0,01 | 0,025 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-10-20 | 2026-10-21 | GB00BWBR1N39 | 4250 | 95,914 | 1 | 4076,345 | 4076,34 | +0,005 | 0,02125 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-10-22 | 2026-10-23 | GB00BNNGP551 | 1082,425 | 95,270 | 1,43348 | 1478,242272940300 | 1478,24 | +0,002272940300 | 0,00775817294500 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [Ratio de liquidación](../ingest/fixtures/t601u/pr151026.pdf) |
| 2026-10-27 | 2026-10-28 | GB00BWGDRG14 | 4500 | 98,077 | 1 | 4413,465 | 4413,47 | −0,005 | 0,0225 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-10-29 | 2026-10-30 | GB00BMGR2809 | 1000 | 80,691 | 1 | 806,91 | 806,91 | 0,00 | 0,005 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-11-03 | 2026-11-04 | GB00BVP99905 | 3250 | 94,919 | 1 | 3084,8675 | 3084,88 | −0,0125 | 0,01625 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-11-10 | 2026-11-11 | GB00BT7J0241 | 1000 | 97,618 | 1 | 976,18 | 976,18 | 0,00 | 0,005 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-11-11 | 2026-11-12 | GB00BMBL1G81 | 1000 | 95,230 | 1 | 952,3 | 952,30 | 0,00 | 0,005 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-11-12 | 2026-11-13 | GB00BVP99780 | 4000 | 95,341 | 1 | 3813,64 | 3813,64 | 0,00 | 0,02 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-11-17 | 2026-11-18 | GB00BVP99897 | 3250 | 96,684 | 1 | 3142,23 | 3142,23 | 0,00 | 0,01625 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-11-19 | 2026-11-20 | GB00BLPK7227 | 1250 | 91,227 | 1 | 1140,3375 | 1140,34 | −0,0025 | 0,00625 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |
| 2026-11-24 | 2026-11-25 | GB00BT7J0134 | 3750 | 88,799 | 1,07665 | 3585,204125625 | 3578 | **+7,204125625** | 1 | [Aviso 24-nov](../ingest/fixtures/t600u/pr241126.pdf) · [Remit 12-ago](../ingest/fixtures/t601u/remit_2026-08-12.pdf) · [Remit 3-dic](../ingest/fixtures/t601u/remit_2026-12-03.pdf) · [Ratio de liquidación](../ingest/fixtures/t601u/prosp251126.pdf) |
| 2026-12-01 | 2026-12-02 | GB00BWGDRG14 | 4750 | 98,525 | 1 | 4679,9375 | 4679,95 | −0,0125 | 0,02375 | [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) |
| 2026-12-03 | 2026-12-04 | GB00BMGR2809 | 1250 | 81,418 | 1 | 1017,725 | 1017,72 | +0,005 | 0,00625 | [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) |

| Comparación | Limpio (M£) | Referencia DMO (M£) | Diferencia (M£) |
|---|---:|---:|---:|
| Subastas y tenders | 55.711,200525910300 | 55.711,22 | −0,019474089700 |
| Sindicaciones | 7.571,959125625 | 7.557 | +14,959125625 |
| Total frente a resultados | 63.283,159651535300 | 63.268,22 | +14,939651535300 |
| Total frente al remit ajustado | 63.283,159651535300 | 63.268,90 | +14,259651535300 |

El DMO cuantifica los ingresos del 8-sep en 3.979 M£ en el resumen del 6-nov, redondeado al millón. Al precio de 93,806 el cálculo limpio da 3.986,755 M£, con un exceso de 7,755 M£ sobre 0,5 M£ de tolerancia. Para el 24-nov, los acumulados indexados de los dos remits dan 8.352 − 4.774 = 3.578 M£, con hasta 1 M£ de tolerancia por diferencia de cifras redondeadas. El precio de 88,799 y el ratio de 1,07665 dan 3.585,204125625 M£, con un exceso de 7,204125625 M£. Los avisos redondean los ingresos a 4,0 y 3,6 miles de M£. Se usan las cifras al millón que componen exactamente la referencia de la tarea D. [Resumen del 6-nov](https://www.dmo.gov.uk/media/ulidjxuz/pr061126.pdf) · [Aviso del 8-sep](../ingest/fixtures/t600u/pr080926.pdf) · [Aviso del 24-nov](../ingest/fixtures/t600u/pr241126.pdf)

Las dos circulares prevén el pago de una comisión a los colocadores y remiten su importe al contrato de suscripción. El National Loans Fund documenta la deducción de estas comisiones del producto bruto al contabilizar el coste amortizado. Las fuentes consultadas no publican la comisión de cada operación ni un puente exacto de los precios de emisión a los importes del remit. Los 14,959125625 M£ de diferencia en las sindicaciones quedan sin imputar. [Circular del 8-sep, §§26–28](../ingest/fixtures/t601u/prosp080926b.pdf) · [Circular del 25-nov, §§36–38](../ingest/fixtures/t601u/prosp251126.pdf) · [Nota 10 de las cuentas del National Loans Fund](https://assets.publishing.service.gov.uk/media/6af5ecc6b237843d9987424e/National_Loans_Fund_Account_2025-26.pdf#page=45)

| Conciliación vía (a) | Importe (M£) |
|---|---:|
| Remit del 3-dic | 184.073 |
| Remit archivado del 12-ago | 111.142 |
| Incremento entre cortes | 72.931 |
| Resta de la subasta del 18-ago | −3.985,67 |
| Resta de la subasta del 25-ago | −4.823,21 |
| Resta de la subasta del 3-sep | −853,22 |
| Remit ajustado del tramo | 63.268,90 |

Los dos cortes y los tres importes del puente constan en las fuentes de la tarea D. Para el tender final, el aviso confirma 81,418 y liquidación el 4-dic. [Remit del 12-ago](../ingest/fixtures/t601u/remit_2026-08-12.pdf) · [Remit del 3-dic](../ingest/fixtures/t601u/remit_2026-12-03.pdf) · [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [Aviso del tender](../ingest/fixtures/t601u/031226conventional.pdf)

En E, la parada se registró antes de cambiar el motor. E2 continúa ese trabajo y mantiene la conciliación de las dos sindicaciones en PARADA. Los PDF de fórmulas y ejemplos se localizaron en el DMO y sus copias de Wayback coinciden byte a byte. La financiación neta sigue como contexto sin voto. [GBP_21](../ingest/fixtures/t601u/GBP_21.pdf) · [GBP_22](../ingest/fixtures/t601u/GBP_22.pdf) · [Índice de fórmulas y ejemplos del DMO](https://dmo.gov.uk/publications/gilt-market/formulae-and-examples/)

## t601u · E2 · Corrido y efectivo de liquidación

El motor aplica los 24 precios de la tabla de parte limpia, con clave de fecha de liquidación e ISIN. Las subastas usan el precio medio aceptado de D2.1A, los tenders el de D2.1PROF9 y las sindicaciones los precios de reoferta de sus avisos. D2.1E aporta el nominal, incluida la PAOF, y queda como fuente de precio de respaldo fuera de las operaciones con precio publicado incorporado a la configuración. [Configuración GBP](../config/gbp.json) · [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) · [Aviso del 8-sep](../ingest/fixtures/t600u/pr080926.pdf) · [Aviso del 24-nov](../ingest/fixtures/t600u/pr241126.pdf)

GBP_21 §2 y nota 8 definen el corrido actual/actual por £100. Se multiplica el dividendo por `t/s` hasta la fecha de registro inclusive, y por `(t/s) − 1` después. `t` cuenta días naturales desde el cupón anterior y `s` es la duración del periodo. El motor pasa a corrido negativo después del séptimo día hábil anterior al cupón. Para un primer cupón corto, el cómputo arranca en la emisión. Para uno largo, se acumula la fracción de cada periodo teórico hasta el primer pago y, en el tramo ex-dividendo, se calcula el saldo hasta el pago con signo negativo. Para los indexados a tres meses, el ratio oficial de la fecha de liquidación se aplica al limpio y al corrido reales. [GBP_21, §2 y nota 8](../ingest/fixtures/t601u/GBP_21.pdf#page=18) · [Cambios de convenciones, apéndice III](https://www.dmo.gov.uk/media/cp1linix/convention_changes.pdf#page=12) · [DMO, fórmulas e indexación](https://www.dmo.gov.uk/media/334d05fo/yldeqns_v4.pdf#page=18)

Se reproducen los tres ejemplos y las 214 filas diarias de GBP_22 a los decimales publicados. Estos valores son £ por £100 nominal. [GBP_22, pág. 5](../ingest/fixtures/t601u/GBP_22.pdf#page=5)

| Liquidación del ejemplo | Convención | Corrido DMO | Corrido del motor |
|---|---|---:|---:|
| 1999-05-29 | Primer periodo teórico | 0,362637 | 0,362637 |
| 1999-09-07 | Segundo periodo teórico | 2,019186 | 2,019186 |
| 1999-11-26 | Fecha de registro | 3,330661 | 3,330661 |
| 1999-11-27 | Primer día ex-dividendo | −0,16393 | −0,16393 |
| 1999-12-06 | Ex-dividendo | −0,016393 | −0,016393 |
| 1999-12-07 | Pago del cupón | 0 | 0 |

La tabla muestra el efectivo en M£ con signo de venta, liquidaciones del 9-sep al 4-dic. Los totales se calculan antes de redondear las cifras de la tabla. [CSV del corrido](../validation/gbp_t601u_accrued_part.csv)

| Operación | Liquidación | ISIN | Limpio (M£) | Corrido (M£) | Total (M£) | Estado de la parte limpia |
|---|---|---|---:|---:|---:|---|
| 2026-09-08 | 2026-09-09 | GB00BT7J0241 | 3.986,755000 | 24,830163 | 4.011,585163 | **PARADA** |
| 2026-09-10 | 2026-09-11 | GB00BWBR1P52 | 4.973,300000 | 0,000000 | 4.973,300000 | OK |
| 2026-09-15 | 2026-09-16 | GB00B6460505 | 648,870000 | 8,796107 | 657,666107 | OK |
| 2026-09-15 | 2026-09-16 | GB00BLPK7227 | 1.130,337500 | 0,798234 | 1.131,135734 | OK |
| 2026-09-22 | 2026-09-23 | GB00BWGDRG14 | 5.469,873468 | 11,299818 | 5.481,173286 | OK |
| 2026-09-29 | 2026-09-30 | GB00BWBR1N39 | 5.108,181250 | 42,929475 | 5.151,110725 | OK |
| 2026-10-06 | 2026-10-07 | GB00BT7HZZ68 | 1.260,743535 | 0,625488 | 1.261,369023 | OK |
| 2026-10-07 | 2026-10-08 | GB00BMBL1G81 | 1.421,415000 | 0,351562 | 1.421,766562 | OK |
| 2026-10-07 | 2026-10-08 | GB00BMGR2809 | 804,970000 | 0,468750 | 805,438750 | OK |
| 2026-10-13 | 2026-10-14 | GB00BMF9LF76 | 363,380000 | −0,437158 | 362,942842 | OK |
| 2026-10-14 | 2026-10-15 | GB00BWBR1P52 | 4.947,950000 | 21,365489 | 4.969,315489 | OK |
| 2026-10-20 | 2026-10-21 | GB00BWBR1N39 | 4.076,345000 | 46,166780 | 4.122,511780 | OK |
| 2026-10-22 | 2026-10-23 | GB00BNNGP551 | 1.478,242273 | 0,390017 | 1.478,632290 | OK |
| 2026-10-27 | 2026-10-28 | GB00BWGDRG14 | 4.413,465000 | 29,321478 | 4.442,786478 | OK |
| 2026-10-29 | 2026-10-30 | GB00BMGR2809 | 806,910000 | 0,618207 | 807,528207 | OK |
| 2026-11-03 | 2026-11-04 | GB00BVP99905 | 3.084,867500 | 24,083218 | 3.108,950718 | OK |
| 2026-11-10 | 2026-11-11 | GB00BT7J0241 | 976,180000 | 15,044158 | 991,224158 | OK |
| 2026-11-11 | 2026-11-12 | GB00BMBL1G81 | 952,300000 | 0,353261 | 952,653261 | OK |
| 2026-11-12 | 2026-11-13 | GB00BVP99780 | 3.813,640000 | 30,538674 | 3.844,178674 | OK |
| 2026-11-17 | 2026-11-18 | GB00BVP99897 | 3.142,230000 | 51,002038 | 3.193,232038 | OK |
| 2026-11-19 | 2026-11-20 | GB00BLPK7227 | 1.140,337500 | 1,902174 | 1.142,239674 | OK |
| 2026-11-24 | 2026-11-25 | GB00BT7J0134 | 3.585,204126 | 13,383771 | 3.598,587896 | **PARADA** |
| 2026-12-01 | 2026-12-02 | GB00BWGDRG14 | 4.679,937500 | 52,190953 | 4.732,128453 | OK |
| 2026-12-03 | 2026-12-04 | GB00BMGR2809 | 1.017,725000 | 1,069973 | 1.018,794973 | OK |

| Grupo | Limpio (M£) | Corrido (M£) | Total (M£) | Resultados DMO (M£) | Limpio menos DMO (M£) |
|---|---:|---:|---:|---:|---:|
| 22 subastas y tenders | 55.711,200526 | 338,878695 | 56.050,079221 | 55.711,22 | −0,019474 |
| 2 sindicaciones en PARADA | 7.571,959126 | 38,213934 | 7.610,173059 | 7.557,00 | +14,959126 |
| Total | 63.283,159652 | 377,092628 | 63.660,252280 | 63.268,22 | +14,939652 |

El corrido de **377,092628 M£** cubre el **96,95 %** de los 388,938948 M£ de la comparación original. El residual original de 11,846319 M£ era la suma de −2,857807 M£ en la parte limpia de subastas y tenders y +14,704126 M£ en la de sindicaciones. Los precios corregidos aumentan el limpio en 3,093332 M£. El nuevo total con corrido supera al DMO en 392,032280 M£. Después del corrido, quedan **14,939652 M£** de diferencia limpia, con −0,019474 M£ del redondeo de las 22 subastas y tenders y +14,959126 M£ de las dos sindicaciones. El corrido de estas últimas es 24,830163 M£ el 9-sep y 13,383771 M£ el 25-nov. Sus diferencias limpias de +7,755 y +7,204126 M£ siguen en PARADA para Sander, sin imputación.

La prueba de la vía (a) reproduce 184.073 − 111.142 − 9.662,10 = **63.268,90 M£**, frente a **63.268,22 M£** por resultados y acumulados del DMO. Los 0,68 M£ caben en el redondeo de los remits. Las dos sindicaciones entran en esta comparación por las cifras de los remits. [Remit 12-ago](../ingest/fixtures/t601u/remit_2026-08-12.pdf) · [Remit 3-dic](../ingest/fixtures/t601u/remit_2026-12-03.pdf) · [Tests de t601u](../ingest/tests_gbp_t601u.py)

La reproducción local de la captura del 8-dic deja la financiación neta de la semana al 2-dic en −4.651,971841 M£. La financiación neta sigue como contexto sin voto.

`validate` y los gates narrativo y de publicación pasan en Python 3.13 y 3.11. El único `CHECK` en 1 de cada smoke es `tests_gbp_t598u`. Su aserción del 11-sep-2026 espera corrido negativo en la fecha de registro, donde la fórmula del DMO da +1,8804347826 £ por £100. El test existente se conservó y los tests de identidad de copias congeladas pasan. [Aserción de t598u](../ingest/tests_gbp_t598u.py#L128) · [Convención del DMO](https://www.dmo.gov.uk/responsibilities/gilt-market/about-gilts/)

## t602u v2 · Control de financiación GBP

La serie usa el efectivo de liquidación calculado como `nominal × (precio limpio + corrido) / 100 × ratio`. El precio y el corrido se expresan por £100 y el ratio de la fecha de liquidación vale 1 para los gilts convencionales. Se verificaron los precios medios aceptados a tres decimales de las subastas y los precios publicados de los tenders y las sindicaciones. Las ventas drenan reservas en la serie. Las tablas siguientes expresan sus importes con signo de venta positivo. [Orden t602u v2](ORDEN_ENZO_GBP_t602u_v2.md) · [GBP_21](https://www.dmo.gov.uk/media/gxraurqc/yldeqns_v1.pdf)

La diferencia firmada compara `nominal × precio limpio / 100 × ratio` con los ingresos publicados por el DMO. El corrido queda en una columna propia y se incorpora al efectivo de la serie. El límite por subasta o tender es 1 M£. Para cada sindicación se divide la diferencia absoluta por el efectivo limpio calculado y se aplica el límite del 0,25 %. Los límites son inclusivos. Los importes oficiales se incorporan a `dmo_controls` por fecha de liquidación e ISIN, con su fuente. Si se rebasa un límite, `GBP_FINANCING_CONTROL_BREACH` registra la operación y la diferencia en `quality.json` y `fiscal.json`, y la serie conserva el cálculo propio. [Configuración](../config/gbp.json) · [JSON fiscal](../data/gbp/fiscal.json) · [Calidad](../data/gbp/quality.json)

| Operaciones del tramo 9-sep → 3-dic | Limpio propio (M£) | Control DMO (M£) | Diferencia limpia (M£) | Corrido (M£) | Liquidación propia (M£) |
|---|---:|---:|---:|---:|---:|
| 13 subastas | 47.424,955526 | 47.424,97 | −0,014474 | 324,957586 | 47.749,913112 |
| 9 tenders | 8.286,245000 | 8.286,25 | −0,005000 | 13,921108 | 8.300,166108 |
| 2 sindicaciones | 7.571,959126 | 7.557,00 | +14,959126 | 38,213934 | 7.610,173059 |
| **Total** | **63.283,159652** | **63.268,22** | **+14,939652** | **377,092628** | **63.660,252280** |

| Sindicación (liquidación) | ISIN | Liquidación propia (M£) | Limpio propio (M£) | Control DMO (M£) | Diferencia limpia (M£) | Diferencia / limpio | Límite |
|---|---|---:|---:|---:|---:|---:|---:|
| 9-sep · convencional | GB00BT7J0241 | 4.011,585163 | 3.986,755000 | 3.979,00 | +7,755000 | 0,19452 % | 0,25 % |
| 25-nov · indexada | GB00BT7J0134 | 3.598,587896 | 3.585,204126 | 3.578,00 | +7,204126 | 0,20094 % | 0,25 % |

Las 24 operaciones cumplen. La mayor diferencia absoluta en subastas y tenders es 0,013468 M£. Las dos sindicaciones explican el exceso de +14,94 M£ sobre los resultados del DMO, con un ajuste de −0,019474 M£ por redondeo de subastas y tenders. El DMO recoge 3.979 M£ para septiembre en el resumen de noviembre. Para noviembre, la diferencia de acumulados indexados de los remits da 8.352 − 4.774 = 3.578 M£. La diferencia sistemática de aproximadamente el 0,2 % se atribuye a una probable comisión de colocación. Su importe queda sin imputar. El tramo incluye el tender del 3-dic liquidado el 4-dic. La subasta del 8-dic, con liquidación el 9-dic, queda fuera del tramo y su precio y control ya figuran en la configuración. [D2.1A](../ingest/fixtures/t601u/D2.1A.pdf) · [D2.1PROF9](../ingest/fixtures/t601u/D2.1PROF9.pdf) · [Resumen del 6-nov](../ingest/fixtures/t601u/pr061126.pdf)

El limpio calculado de 63.283,16 M£ supera en 14,26 M£ el remit ajustado de 63.268,90 M£. El efectivo de liquidación de 63.660,25 M£ supera los resultados en 392,03 M£ y el remit ajustado en 391,35 M£, incluido el corrido en ambas diferencias. En la vía (a), el remit ajustado supera en 0,68 M£ los resultados DMO de 63.268,22 M£ y cumple el margen de redondeo de 1 M£. [Remit 12-ago](../ingest/fixtures/t601u/remit_2026-08-12.pdf) · [Remit 3-dic](../ingest/fixtures/t601u/remit_2026-12-03.pdf)

La prueba de la fecha de registro toma como referencia GBP_22 y valida +1,8804347826 £ por £100 el 11-sep y corrido negativo el 14-sep. La subasta real liquidada el 11-sep fue la primera emisión de GB00BWBR1P52 y su corrido fue cero. El panel identifica el método GBP_21 en el efectivo por operación y en la serie semanal, y muestra el control y la diferencia también cuando esta es cero. [Test de corrido](../ingest/tests_gbp_t598u.py) · [Test de control](../ingest/tests_gbp_t602u.py) · [Panel GBP](../gbp/index.html)

## t603u · Calendario del Weekly Report, causa del retraso del 25-nov y página de captcha del DMO (8-dic-2026)

**Calendario.** Fecha esperada de la edición del miércoles W = día hábil de Inglaterra y Gales siguiente a W; excepciones de Navidad/Año Nuevo en `config/gbp.json` (`t597u.weekly_report_clock.exceptions`, verificadas en la web del BoE el 8-dic-2026: 18-dic-2024, 25-dic-2024 y 1-ene-2025 → 2-ene-2025; 24-dic-2025 y 31-dic-2025 → 8-ene-2026). Las ediciones del 23 y 30-dic-2026 aún no existen: sin excepción. Una serie semanal pasa a stale cuando hoy > fecha esperada + 1 día hábil sin dato. Una única función (`calendar_gbp.weekly_report_publication`) sirve a reservas, resto del Weekly Report y residuo del Exchequer. Festivos E&W 2025 y 2027 completados con la lista oficial de gov.uk.

**Por qué main seguía en 25-nov (causa).**
1. En main (126922ce0 y anteriores) el carril `daily` NO descargaba el Weekly Report: `fetch_gbp` tenía `if "weekly" in lanes:` para el bloque central_bank (el commit 5dbc2659c, de esta rama, lo cambió a `weekly or daily`). Solo el carril weekly (jueves 15:30 UTC) lo traía.
2. Los dos refrescos weekly posteriores a la publicación del 3-dic (run 47139303249, jueves 3-dic 15:30 UTC, commit 9b2d0f0cd; run 47300243640, viernes 4-dic 08:45 UTC, commit 37f7cee2b) recibieron de IADB una serie que terminaba en 25-nov (`logs/gbp/raw/iadb_RPWB56A_2026-12-03.csv` y `..._2026-12-04.csv`), sin error (oplog `errors: []`): la web del BoE publicó el 2-dic el 3-dic, pero el IADB aún no lo servía. Mismo patrón en semanas anteriores (raw del 19-nov termina en 11-nov; el del 26-nov en 18-nov).
3. Entre el 4-dic y el 8-dic no corrió ningún refresco weekly (el siguiente cron sería el jueves 10-dic); los diarios (p. ej. run 48040315894, commit 126922ce0, 8-dic 10:31 UTC) no pedían el Weekly Report. La tarjeta seguía «fresh» con 9 días porque el filtro de frescura antiguo era por edad semanal, sin calendario de publicación.
4. El dato del 2-dic entró por primera vez en el historial en eb3a4ba50 (8-dic 05:13 WAT), en la primera descarga posterior a 4-dic con el carril daily ya corregido.
No hubo descarga fallida ni fallo del filtro: fue código de carril (solo weekly) más el retraso del IADB frente a la web. Instante exacto en que el IADB empezó a servir el 2-dic: no determinable (sin descargas entre 4-dic 08:46 UTC y 8-dic 04:13 UTC).

**Captcha DMO.** El proveedor no guarda el HTML de rechazo: escribe una línea en `logs/gbp/dmo_rejections.log` (hora UTC, URL sin parámetros, HTTP, bytes, hash corto, REJECTED). Eliminados `dmo_d21e_rejected_0.txt` y `dmo_d22d_rejected_0.txt`.

## t604u v2 (8-dic-2026) · paso 0, cupones, Weekly Report web

Orden: `actas/ORDEN_ENZO_GBP_t604u_v2.md` (vigente, confirmada por Sander «la ultima es la buena»); v1 en `actas/ORDEN_ENZO_GBP_t604u.md` solo para el registro.

### Paso 0 · dónde vota hoy `fiscal.derived.net_issuance`

No vota en ningún sitio.

- `config/gbp.json` l. 1768-1770: `publish_rule.vote_inputs.fiscal = ["exchequer_residual_weekly"]`.
- `ingest/blocks_gbp_t597u.py` l. 155-166: `fiscal_flow` vota con `_vote(block, score, detail, "gbp_t599u_exchequer_weekly")` sobre el residuo semanal del Exchequer (bandas p20/p80 de era). l. 211-213: `net_issuance` y las previsiones a 4 semanas se marcan `display_only`.
- `ingest/blocks_gbp_v04.py` l. 175: `net_issuance_5d_pct` solo entra en `signals.components_v04`, con la nota «shadow: not in the live score until the v0.4 replay sets the cuts».
- `config/gbp.json` l. 940: `regime.dual.version = "0.3"`, sin clave `v04`, así que la sombra v0.4 no está activa.
- `data/gbp/fiscal.json` (main 48f798864): `signals.method_tag = gbp_t599u_exchequer_weekly`, score 0,15.

Consecuencia: el 1.4 («cambia su método de voto») y el 4.1 («sustituye a net_issuance en el hueco de la pieza 2 donde hoy vota») no tienen hueco. No se inventa uno: no hay method_tag nuevo y no se implementa el punto 4.

### Paso 0 · 4.6, la identidad del residuo

`ingest/ops_gbp.py` l. 675-703, en las fechas de miércoles del Weekly Report (£ mn):

    residuo = ΔR − ΔSTR − ΔLTR − ΔAPF − ΔTFSME − ΔW&M + ΔNotes

Lo que queda tras quitar las operaciones del banco central y los billetes son los movimientos entre las reservas de los bancos y las cuentas del Gobierno en el BoE.

- La liquidación de gilts y letras compradas por el sector privado drena reservas y entra en el residuo.
- Las amortizaciones al sector privado y los vencimientos de letras devuelven reservas.
- Los cupones también devuelven reservas.

Por identidad, el residuo ya contiene la financiación neta del Tesoro (gilts y letras) y los cupones. Si `net_treasury_financing` votara junto al residuo, contaría dos veces la financiación. Esto también es condición de parada: el punto 4 no se toca.

### Lo que sí se hace (puntos 1, 2 y 3 en la rama, sin merge)

1. **Cupones fuera de la emisión neta.**
   - `ops_gbp.net_issuance_private` = − gilts emitidos − letras emitidas + amortizaciones privadas + vencimientos de letras.
   - Los cupones tienen su propia serie `fiscal.derived.gilt_coupons_private_5d`, con la etiqueta «Cupones de gilts al sector privado (pieza 1, gasto en intereses; + = inyección)», signo + = inyección y `display_only`.
   - F4 cita los cupones aparte, nunca sumados, cuando hay cupones en la ventana de cinco sesiones.
   - Doble cuenta: solo vota el residuo. Este contiene los cupones por identidad, y la serie de cupones no vota.
   - Capa fiscal con los datos del 8-dic: antes NEUTRAL 0,15 (2-dic, gbp_t599u_exchequer_weekly); sin cupones, igual: NEUTRAL 0,15. No cambia, porque net_issuance no vota.
   - Emisión neta 5 sesiones a 7-dic: antes £−2,342 bn (con cupones), ahora £−7,500 bn. Cupones £5,158 bn.
2. **Weekly Report web como fuente primaria.**
   - Módulo `ingest/weekly_web_gbp.py`. Lee bankofengland.co.uk/weekly-report/<año>/<d-mes-año>, con una petición y pausa de 2,5 s.
   - Si la página pide captcha, se marca REJECTED y no se guarda.
   - Archiva los valores en `history/gbp/_weekly_report_web.json` y rellena las fechas que IADB aún no sirve.
   - IADB queda como control con tolerancia 0 M£ (`config t604u.weekly_report_web.tolerance_m`). Cualquier diferencia dispara GBP_WEEKLY_CONTROL_BREACH.
   - La página no publica Ways and Means (RPWB72A) ni las ventas o el stock de la APF. El residuo (fixed_weeks exige ΔW&M) y el voto del banco central (fechas comunes con YWWZOG2) siguen el ritmo de IADB, sin imputar nada.
   - El cron semanal `30 15 * * 4` (UTC) cae a las 15:30 de Londres en GMT y a las 16:30 en BST, siempre después de las 15:00 de Londres.
   - Control del 2-dic: 8 filas, diferencia 0 en todas.
3. Se eliminan con `git rm` `logs/gbp/raw/dmo_d1a_rejected_0.txt` y `dmo_d1c_rejected_0.txt`, sin reescribir la historia.

Tests: nuevo `ingest/tests_gbp_t604u.py` (fixture: solo la tabla de la edición del 2-dic más la fila IADB). No se modifica ningún test ni golden existente. No se toca ninguna otra divisa.

## t605u (8-dic-2026) · #48 fusionada y desglose del voto fiscal

Orden: `actas/ORDEN_ENZO_GBP_t605u_PR48.md` (recibida como t609u).

- **#48** fusionada sin cambios de voto. La financiación neta ya vota dentro del residuo del Exchequer, por identidad. No se añade ningún voto ni method_tag: `publish_rule.vote_inputs.fiscal` sigue siendo `["exchequer_residual_weekly"]`.
- **Desglose** (`ingest/blocks_gbp_t597u.fiscal_breakdown`, texto y etiquetas en `config/gbp.json` → `t605u`):
  - `fiscal.derived.fiscal_flow_ex_financing_weekly` = `exchequer_residual_weekly` − `net_treasury_financing_weekly`, misma semana jueves–miércoles, mismo signo (− = drena). Es la pieza 1: gasto − impuestos + cupones. Solo visualización.
  - `fiscal.vote_breakdown` con el texto «vota: residuo … = financiación neta del Tesoro … (pieza 2) + flujo fiscal sin financiación … (pieza 1)», los mismos textos *_en en el panel, y la tabla de las últimas 4 semanas.
  - La suma es exacta: se usan los menos decimales con los que las piezas redondeadas suman el residuo redondeado (0 con los datos del 2-dic).
  - Pieza 3 (ventas de gilts de la APF, QT del BoE) como línea aparte y fuera del voto: el residuo ya resta ΔAPF. Si no se mueve, «0 (ventas APF en pausa)».
  - Si falta la financiación neta de la semana del voto, el texto dice que no está disponible; no se imputa.
- Tests nuevos `ingest/tests_gbp_t605u.py`: identidad residuo = pieza 2 + pieza 1 con tolerancia 0 (Decimal) sobre todo el histórico común, signo, ninguna de las dos series en `vote_inputs`, sin method_tag, suma exacta, pieza 3 y semana sin financiación. No se tocó ningún test ni golden existente ni otra divisa.
- Capa fiscal antes y después: idéntica (NEUTRAL 0,15, `gbp_t599u_exchequer_weekly`, 2-dic).

## t606u (8-dic-2026) · estimación fiscal provisional sin voto

Orden: `actas/ORDEN_ENZO_GBP_t606u_provisional.md` (recibida como t610u).

- `fiscal.derived.exchequer_residual_provisional` (M£, − = drena) = pieza 2 + pieza 1, solo visualización, etiqueta «estimación provisional · no vota» (EN «provisional estimate · not voting»). Módulo `ingest/provisional_gbp.py`; textos y origen en `config/gbp.json` → `t606u`.
  - Pieza 2: financiación neta del Tesoro (cálculo propio · método DMO, sin cupones) de las sesiones liquidadas y valoradas desde el último miércoles con dato oficial. Las sesiones sin liquidar suman 0 y no se estiman. Con las 5 sesiones, pieza 2 = `net_treasury_financing_weekly` de esa semana.
  - Pieza 1: `fiscal_flow_ex_financing_weekly` de la última semana oficial (supuesta igual). Está escrito en la nota del método. Si esa pieza no existe, no se publica estimación.
  - Campos: valor, fecha (última sesión liquidada), sesiones cubiertas («3 de 5»), método, etiqueta. Se recalcula en cada refresco diario.
  - Para ello `fiscal_gbp.build_weekly` añade a cada semana `session_cash` (efectivo neto por sesión liquidada); es una clave nueva que no cambia ningún valor existente.
- Error: `history/gbp/exchequer_residual_provisional_errors.csv` (semana, estimación final, oficial, error = oficial − estimación, signo acertado, pieza 2, pieza 1 y su semana, origen). Una semana ya registrada no se sobrescribe. Agregados en `fiscal.provisional_error`: semanas medidas, error absoluto medio, máximo, % de signos.
- Reconstrucción: estimación(W) = financiación(W) + pieza 1(W − 7 días); nunca se usa la pieza 1 de la propia semana. **Solo 11 de las 12 semanas del histórico común son medibles**: la semana al 16-sep no tiene pieza 1 de la semana anterior (la financiación neta empieza con la primera foto D1A del 9-sep). No se imputa; queda en `unmeasurable_weeks`.
- Panel: bajo el desglose, línea en gris y tabla pequeña de error, sin píldora de régimen.
- No cambia: `vote_inputs.fiscal`, el método del voto, el régimen, los goldens ni otras monedas.

## t607u (8-dic-2026) · #50 fusionada con 11 de 12 semanas medidas

Orden: `actas/ORDEN_ENZO_t607u_GBP50_VPS.md` (recibida como t612u). Sander acepta fusionar la #50 con 11 de 12 semanas medidas.

- Semana al 16-sep: «no medible» en la tabla de error del panel, con el motivo (no hay pieza 1 de la semana anterior: la financiación neta empieza con la primera foto D1A del 9-sep) en ES y EN. No se rellena. Filas en `fiscal.provisional_error.rows` (12 filas: 11 medidas y 1 no medible).
- `sessions` en `fiscal.derived.exchequer_residual_provisional`: «3 de 5» (EN «3 of 5» en `sessions_en`), como pedía la t606u §1.
- Resumen de error en el panel: semanas medidas 11, error absoluto medio 6.486 M£ = 105 % del residuo oficial medio (6.184 M£), error absoluto máximo 25.194 M£ (28-oct), signos acertados 72,7 %. No cumple el criterio de voto (signo ≥ 90 %; error medio ≤ 25 %): sigue sin votar.
- Sin cambios en vote_inputs, method_tag, régimen, goldens ni otras monedas.
