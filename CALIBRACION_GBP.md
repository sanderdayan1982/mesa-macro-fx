# GBP — calibración empírica del régimen dual (A + B), 2026-09-09

Método A + B acordado con la mesa tras el CAD: (A) umbrales por frecuencia dentro de la era operativa vigente; (B) verdad de funding = Δ del spread de estrés (SONIA − Bank Rate) a 4 y 12 semanas. El tipo de cambio (GBP por USD, 1/XUDLUSS) se sigue midiendo como control, no como criterio. Replay as-of semanal 2007-01 → 2026-09 (1.027 semanas) con `ingest/calibrate.py --ccy gbp --fixtures fixtures/gbp_hist`. Datos primarios capturados hoy: IADB (Interactive Database del Banco de Inglaterra) semanal desde 2006, diario desde 1997 (SONIA, Bank Rate, gilts, XUDLUSS), mensual desde 1998; ONS (Office for National Statistics) PSF (Public Sector Finances) desde 1984; DMO (Debt Management Office) subastas de gilts D2.1A desde 1998 (1.239, parseadas del PDF oficial) y tenders de letras D2.2D desde 2001 (3.625, XML). Detalle en `calibration/gbp/`.

## Eras y muestra válida

Tres rupturas: corredor con promediado de reservas hasta marzo 2009 (BC en DRENAJE el 100 % de las semanas: sin sentido); suelo con QE (Quantitative Easing) 2009-03 → 2022-10 (712 semanas, BC DRENAJE 58 %); y **era QT (Quantitative Tightening) con ventas del APF (Asset Purchase Facility) desde 2022-11** (201 semanas), que es la única donde las anclas del config (PMRR — Preferred Minimum Range of Reserves 365–515 bn, ritmo de QT) significan algo. Reservas 950 bn → 644 bn en la era; el nivel nunca ha salido de SAFE (todavía sobre el PMRR).

## Control FX: nada, como en el CAD

BC ρ −0,04/−0,05/−0,07 (5/10/20 sesiones), Tesoro +0,02/+0,03/+0,05; en la era QT ninguna p < 0,17; ningún corte sobrevive; sin pesos duales. El régimen no predice el cable a semanas.

## A. Frecuencia en la era QT (201 semanas)

La puntuación BC es **discreta** (siete valores) porque sus componentes son niveles: reservas sobre el PMRR (+0,75), señal de liquidez neta (±1), ritmo de QT (0/−0,5/−1). Reparto: −0,83 (6 %) · −0,50 (4 %) · −0,17 (32 %) · +0,17 (8 %) · **+0,50 (32 %)** · +0,83 (2 %) · +1,17 (15 %). Con los ±0,5 provisionales el BC marca INYECCIÓN el **49 %** de las semanas de una era de QT: no es un régimen, es el nivel de reservas todavía sobre el rango. Percentiles: p20 −0,17 · p50 +0,17 · p80 +0,50 · p90 +1,17.

Tesoro: la puntuación ya es una banda ternaria (−1 / 0 / +1 por percentil p20/p80 del gasto neto interanual, tope ±1 por diseño mensual): 0 el 73 %, −1 el 19 %, +1 el 8 % de las semanas. No admite más umbral que su propia banda.

Propuesta por frecuencia (cortes en los huecos naturales de la escala, estables 2023–2026): **BC INJECTION ≥ +1,17** (15 % de las semanas; 8–31 % según el año), **BC DRAIN ≤ −0,50** (10 %; 8–21 %), NEUTRAL entre −0,17 y +0,83. Tesoro: se mantiene la banda (INJECTION +1 / DRAIN −1).

## B. Verdad de funding (SONIA − Bank Rate, era QT: p10 −7,2 pb · mediana −5,0 · p90 −2,0)

Dirección correcta en los dos bloques, magnitud pequeña porque el spread se mueve en un rango de 5 pb:

| bloque | Δ spread a 12 semanas tras INJECTION | tras NEUTRAL | tras DRAIN | ρ (12 s) | p |
|---|---|---|---|---|---|
| BC (≥ +0,5 / ≤ −0,5) | +0,26 pb (n 90) | +0,39 (78) | +0,45 (21) | −0,107 | 0,14 |
| Tesoro (banda) | +0,28 (17) | +0,29 (139) | **+0,53 (33)** | **−0,241** | **0,0008** |

A 4 semanas: Tesoro ρ −0,17 (p 0,015), BC sin relación. Lectura: un DRENAJE fiscal (gasto neto interanual bajo p20, es decir, emisión/impuestos por delante del gasto) precede un ensanchamiento del SONIA sobre el Bank Rate; la banda fiscal de la GBP **sí tiene validación de funding**, la única de las dos divisas hasta ahora. El BC sólo separa marginalmente (t 2,25 en entrenamiento, 0,15 pb).

## Subastas (DMO): anclas por era, no por historia completa

Los bid-to-cover de gilts cambiaron de nivel con el nuevo marco de subastas: mediana 2,22 en 1998–2026 pero **3,13 en los últimos 3 años** (n 159). Anclas propuestas sobre la era reciente: gilts convencionales WATCH ≤ 2,8 (p10 3 años) · STRESS ≤ 2,2 (p10 histórico, cola inferior) · tail WATCH ≥ 1,1 pb (p90) · STRESS ≥ 1,6 (p95); gilts indexados WATCH ≤ 2,9; letras (tenders semanales, 4 vencimientos) WATCH ≤ 2,5 (p10 3 años) · STRESS ≤ 1,9 (p5) · tail WATCH ≥ 5 pb (p90) · STRESS ≥ 8 (p95). Efecto FX de subastas débiles/fuertes: no estable (t entre −1,1 y +1,6; una anomalía en indexados a 5 sesiones que no se repite a 20). Como en el CAD, la subasta describe la demanda del papel, no el cable.

## Propuesta para `config/gbp.json` (a decidir)

`regime.dual.block_thresholds` del BC pasan de ±0,5 a **+1,17 / −0,50** (entrada) con salida en +0,83 / −0,17; Tesoro banda ±1; régimen general por regla de acuerdo, conflicto abierto = NEUTRAL etiquetado; sin pesos duales (no hay base). Anclas de subasta en `fiscal.thresholds` como arriba, con nota "percentiles DMO 2023–2026 / histórico 1998". Una consecuencia de diseño que conviene discutir: el componente "+0,75 por reservas sobre el PMRR" convierte un nivel en un flujo y explica el 49 % de "INYECCIÓN" en plena QT; la calibración lo neutraliza con el umbral, pero lo limpio sería que ese componente pese 0,25 (como el "in range" del CAD) y que la inyección la digan los flujos (Δ reservas, ILTR, CTRF). Lo dejo como propuesta v0.3 para cuando cerremos las ocho.

## Corrección conjunta (v2, tras la triangulación)

Con la corrección de Benjamini–Hochberg sobre las 32 pruebas B de las ocho divisas y el block-bootstrap de 8 semanas por autocorrelación (`calibration/B_fdr.md`): el Tesoro a 12 semanas conserva q = 0,009 con los p-valores brutos pero sube a q = 0,35 con el bootstrap (p bootstrap 0,067). La validación de funding de la GBP pasa a **sugerencia con signo correcto**, no a prueba: la etiqueta del config será `frecuencia_de_era` con nota de funding, no `funding_validado`.

## t597u–t599u · Referencias y señales por capa

| Capa | A, diaria o semanal | B, cambio desde el dato anterior |
|---|---|---|
| Banco central | Signo de Δ STR + Δ ILTR − ventas del APF en el Weekly Report | Préstamo OSF con signo positivo, depósito OSF con signo negativo |
| Tesoro | `exchequer_residual_weekly` en semana fija jueves–miércoles, con p20/p80 de semanas anteriores de la era. | RUUW, ingresos y PSND ex con signo negativo. Gasto, PSNB ex e intereses privados con signo positivo. |
| Banca | Mayoría de cambios de SONIA − Bank Rate, OIS 2y/5y y gilt 5y. Un aumento del coste del dinero endurece la transmisión | Las trece series de Money & Credit con signo positivo. Los tipos efectivos CFMBJ95 y CFMBJ82 con signo negativo |
| Tipos | Media SONIA − Bank Rate de cinco sesiones. FRICTION por encima del p80 previo y de 0 pb. STRESS requiere el suelo, p97 previo, el dato diario sobre p80 y apoyo discrecional observado | Sin referencia lenta especificada en la orden |

La puntuación mezcla 0,85 de A y 0,15 del signo mayoritario de B cuando B está al día con su calendario. El empate es estable. Fuera de calendario, A conserva el 100%. Una contradicción baja un grado la confianza y se publica con la bandera de la capa. La dirección de A se conserva. Pesos entre capas de 0,45, 0,35, 0,10 y 0,10 para banco central, tipos, Tesoro y banca respectivamente.

La era de financiación comienza el 8-dic-2025 con el techo de préstamo del OSF a Bank Rate +15 pb. La banda divide cada offset por esos 15 pb. La **Decisión de Sander del 8-dic-2026 (t598u)** aprueba STRESS desde +0 pb sobre SONIA publicada, WATCH alto desde −0,995 pb, FLOOR LEAK WATCH por debajo de −2,69 pb y FLOOR LEAK desde −3,98 pb inclusive hacia abajo. El suelo STRESS se aplica a la media móvil y al dato de SONIA del día en la entrada de la lectura que vota, con las demás condiciones del método común. Los seis controles dan 0 en las 251 sesiones hasta el 3-dic. [Validación de la era](validation/gbp_t597u_era.json)

Los saltos de STR e ILTR quedan fijos en £8,31264bn y £3,65442bn con el mismo origen y estado aprobado. Son p97 de 52 diferencias semanales hasta el 2-dic. La reproducción cronológica calcula las comparaciones solo con datos anteriores a cada semana y registra por separado el corte aprobado. [Validación de saltos](validation/gbp_t598u_repo_jumps.md)

### t599u · Flujo del Exchequer y conciliación

**Flujo del Exchequer a las reservas (identidad semanal, aproximación)** / **Exchequer flow to reserves (weekly identity, approximation)** = ΔR − ΔSTR − ΔLTR − ΔAPF − ΔTFSME − ΔW&M + ΔNotes. RPWB55A ya corrige el drenaje de billetes al despejar la identidad. Un flujo negativo drena. La semana exige saldos observados para todas las piernas en ambos miércoles. Los p20/p80 usan rangos empíricos en semanas completas previas, con fecha de referencia desde el 8-dic-2025. Se requieren 20 observaciones previas, el mínimo de la banda bilateral del motor. El método `gbp_t599u_exchequer_weekly` inicia el reloj con la primera lectura válida.

Al 2-dic el flujo es −210 M£, p20 −2.716 M£, p80 +2.181 M£ y 51 semanas previas. La capa queda NEUTRAL, con A 0 y puntuación mixta +0,15. El régimen general de la captura queda NEUTRAL tanto con capa vacía como con capa nueva. El recuento de días de la era queda en PARADA por falta de una reproducción diaria verificable de BC, banca y tipos. [Reproducción fiscal](validation/gbp_t599u_fiscal_regime_replay.csv)

**Net Treasury financing (approximation: clean + accrued)** sigue como contexto sin voto, por liquidación y con signo de reservas. El informe DMO al 3-dic registra 184.073 M£ de efectivo acumulado por sector. El efectivo calculado localmente tiene cobertura desde el 9-sep, frente al inicio del ejercicio el 1-abr. El tender del 3-dic se incluye en el informe y liquidó el 4-dic. El cierre comparable queda en PARADA. Fiscal flow ex financing sigue diferido. [Remit DMO](https://www.dmo.gov.uk/dmo_static_reports/currentremit.pdf) · [Conciliación](validation/gbp_t599u_remit_reconciliation.csv)

El D1A del 21-oct se anota «unexplained −0,096 M£ in D1A amount in issue (GB00BSQNRC93), immaterial». Se publica la semana sin asignar efectivo a esa diferencia. Hasta 1 M£ de diferencias sin explicar por gilt y semana se anota, por encima se retiene. El test v0.4 GBP pasa 16/16 con ±0,01 M£ por cada una de las tres operaciones de letras del 4-sep, por «redondeo del precio medio en D2.2D». [Conciliación D1A](validation/gbp_t599u_d1a_reconciliation.csv) · [Acta t599u](actas/ACTA_GBP_PROXIES_20261205.md#t599u--decisión-del-8-dic-2026)
