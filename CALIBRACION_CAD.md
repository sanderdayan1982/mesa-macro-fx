# CAD — calibración empírica del régimen dual (informe de mesa, 2026-09-09)

Método: `ingest/calibrate.py` reproduce los bloques Banco Central y Tesoro **semana a semana con los datos que existían ese día** (975 semanas B2, 2008-01 → 2026-09; Receiver General diario desde 2015-04; subastas Valet desde 1998) y contrasta cada puntuación con lo que pasó después. Nada se elige con datos futuros: corte entrenamiento < 2021 / prueba ≥ 2021 en la versión piloto (re-ejecutado con el corte común 2025-01-01 y el bloque A + B en la v2 de `calibration/cad/`), y walk-forward por bloques de dos años. Verdad primaria: retorno forward de USD/CAD a 5, 10 y 20 sesiones (+ = CAD más débil; hipótesis de la mesa: INYECCIÓN → CAD débil, DRENAJE → CAD fuerte). Verdad secundaria: Δ del spread CORRA − tipo de depósito a 20 sesiones. Datos: Valet (B2, CORRA, FXUSDCAD desde 2017 + IEXE0101 noon 2005–2016), Receiver General (`sqt-dcb-arch.csv` + actual), grupos Valet `AUC_TBILL_RESULTS` (2.268 subastas) y `AUC_BOND_RESULTS` (899). Detalle numérico completo en `calibration/cad/report.md`, `calibration.json`, `scores.csv`.

## Lo que la historia demuestra

**1. El CAD sólo es calibrable desde marzo de 2020.** Antes del sistema de suelo los saldos de liquidación eran ~C$250 M y el bloque BC marcaba DRENAJE el 97 % de las semanas (anclas 50–70 bn sin sentido en corredor). Cualquier umbral "histórico" que use 2008–2019 está contaminado. Muestra válida: 337 semanas (2020-03-23 → 2026-09-02).

**2. Bug real encontrado por el replay (corregido en `ingest/blocks.py`).** El flujo fiscal proxy = −Δ(saldo BoC + depósitos a plazo) usaba la suma por fechas comunes; el archivo RG no tiene depósitos a plazo entre sep-2020 y feb-2024 (celda vacía = cero), así que el flujo fiscal quedó **congelado 3,5 años** (7d = 18.687 M, Z = −0,83 en todas las semanas de 2021–2023). Ahora la celda vacía cuenta como 0. En vivo no afectaba (hay depósitos a plazo desde 2024) pero sí a cualquier percentil de 156 semanas que mirara hacia atrás.

**3. Contra el tipo de cambio, ningún umbral sobrevive.** Ni el bloque BC ni el Tesoro, a 5/10/20/40/60/120 sesiones, dentro ni fuera de muestra: ρ de Spearman entre −0,09 y +0,09, p > 0,09 en todos los casos; ningún corte de la rejilla −1,5…+1,5 separa los retornos forward con |t| ≥ 2 conservando el signo en la prueba; la regresión dual no da coeficientes significativos. Los signos de los pocos coeficientes marginales son además **contrarios** a la hipótesis (BC más alto → CAD ligeramente más fuerte a 10 sesiones, t = −1,8). Conclusión institucional: **en el CAD, el régimen de liquidez a 1–24 semanas no es un predictor del cruce**; es una descripción del estado de la liquidez, no una señal de tipo de cambio. Vender lo contrario sería inventar.

**4. Lo que sí es real y estable: la distribución de los propios estados en la era del suelo.** Percentiles de la puntuación semanal (n = 337), estables año a año (tabla en el apéndice):

| bloque | p10 | p20 | p33 | p50 | p67 | p80 | p90 | % DRAIN con ±0,5 | % INJECTION con ±0,5 |
|---|---|---|---|---|---|---|---|---|---|
| Banco Central | −1,33 | −1,00 | −0,71 | −0,03 | +0,09 | +0,90 | +1,29 | 34 % | 23 % |
| Tesoro (RG diario) | −1,47 | −0,59 | −0,20 | +0,03 | +0,30 | +0,62 | +1,24 | 23 % | 24 % |

Acuerdo entre los dos bloques (era del suelo): ambos NEUTRAL 26 %, ambos DRAIN 16 %, ambos INJECTION 11 %, conflicto abierto (uno inyecta y otro drena) sólo 5 % de las semanas; el resto son parciales (uno neutral).

**5. Verdad secundaria (funding):** BC vs Δ spread CORRA − depósito a 4 semanas, era del suelo: ρ = −0,12 (p = 0,03) — un BC en inyección precede una ligera **compresión** del spread hacia el suelo; el Tesoro no muestra relación (p = 0,13). Es débil pero tiene el signo correcto y es la única relación forward que sobrevive.

**6. Subastas (Valet, 1998 → hoy): anclas empíricas sólidas, sin efecto FX robusto.**

| instrumento | bid-to-cover p5 / p10 / mediana / p90 | últimos 3 años p10 / mediana | tail (pb) p50 / p90 / p95 |
|---|---|---|---|
| Letras (T-bills, n = 2.268) | 1,67 / 1,76 / 2,06 / 2,47 | 1,68 / 1,99 | 0,55 / 1,40 / 1,87 |
| Bonos nominales (n = 899) | 2,09 / 2,16 / 2,38 / 2,68 | 2,10 / 2,36 | 0,30 / 0,79 / 1,11 |

Una subasta "débil" (b/c ≤ p10) no precede ningún movimiento distinto del CAD (t entre −0,7 y +1,8, sin signo estable). Las subastas "fuertes" de letras (≥ p90) sí separan los retornos, pero con **signo invertido entre eras** (+0,79 % antes de 2021, −0,45 % después): no es un umbral real, es una regularidad de época. Propuesta: anclas de subasta por frecuencia histórica, no por FX: WATCH ≤ p10 (letras 1,76 / bonos 2,16), STRESS ≤ p5 (1,67 / 2,09), tail WATCH ≥ p90 (1,4 pb / 0,8 pb), STRESS ≥ p95 (1,9 / 1,1).

## Propuesta para el config (a decidir por la mesa)

Umbrales del régimen dual del CAD **por frecuencia histórica de la era del suelo**, no por predicción: bloque INJECTION ≥ p80 (BC +0,90 · Tesoro +0,62), DRAIN ≤ p20 (BC −1,00 · Tesoro −0,59), con histéresis de salida en p67 / p33 (BC +0,09 / −0,71 · Tesoro +0,30 / −0,20). Con esto cada bloque pasa ~20 % del tiempo en cada régimen extremo, por construcción y verificado año a año (2020–2026 dentro de 17–37 %). Los ±0,5 provisionales daban BC DRAIN 34 % / INJECTION 23 % (asimétrico: la escala del BC está sesgada al negativo). Pesos duales: como ninguno de los dos bloques demuestra poder explicativo sobre el cruce, **no hay base empírica para 0,6/0,4 ni para ningún otro peso**; propongo dejar el régimen general en la regla de acuerdo (los dos inyectan / los dos drenan) y, en conflicto abierto (5 % de las semanas), NEUTRAL explícito con la etiqueta "conflicto BC/Tesoro" hasta que otra verdad lo resuelva. Esto es lo único que la historia sostiene hoy.

## Lo que hace falta decidir antes de seguir con GBP

La verdad "tipo de cambio a 1–4 semanas" no funciona para el CAD y probablemente tampoco para el resto (la liquidez doméstica es un factor lento y el cruce lo mueven el USD y el petróleo). Opciones para las siete restantes, en orden de lo que yo haría: (a) calibrar por frecuencia de la era operativa de cada banco central (el equivalente del punto 4: real, estable, sin pesos inventados) y validar sólo la coherencia entre bloques; (b) añadir como verdad de funding el spread de estrés de cada moneda (punto 5), que es la variable que el régimen dice describir; (c) mantener la prueba FX pero a horizontes trimestrales y con el USD amplio descontado — se puede hacer, pero en el CAD ya falló a 120 sesiones.

## Corrección conjunta (v2, tras la triangulación)

Re-ejecutado con el bloque A + B y el corte común 2025-01-01. A: BC p20 −1,00 / p80 +0,90 (INJ 20 % / DRAIN 22 %), Tesoro −0,59 / +0,62 (20 % / 20 %) — idénticos al piloto. B: BC a 4 semanas ρ −0,12, p 0,027, p bootstrap 0,009, pero q FDR conjunto 0,15 / 0,09: **no sobrevive** la corrección por 32 pruebas; sugerencia con signo MMT. Etiqueta `frecuencia_de_era`.

## Mapa de series tras t510u (orden de Sander, 5-dic-2026)

Los pesos del régimen no cambian (BC 0,45 · tipos 0,25 · fiscal 0,20 · banca 0,10). Cambia solo qué series alimentan cada capa
(detalle y verificación en `actas/ACTA_CAD_PROXIES_20261205.md`):

| Capa | Entra | Sale | Vota en el régimen |
|---|---|---|---|
| 1 · Banco central | TOTAL_SETTLEMENT_BALANCES (diaria, Lynx + RTR, ruptura 2026-11-04), ACTUAL, REAL_TIME_RAIL_AMOUNT, OR/ORR a la vista | V36691 (mensual) | sin cambios (B2 semanal + componentes v0.4 sobre Lynx) |
| 2 · Tesoro / fiscal | GOCCADDEPAP, GOCCADDEPTOT, G4_WEEKLY (semanales); repos RG vivos y variación neta (diarios) | V36811 (mensual) | 0,85 × V36628 + 0,15 × CSV RG mensual (solo si está al día); GOCCADDEP*, G4 y derivados diarios del CSV no votan |
| 3 · Banca | bloque A: 8 tipos publicados semanales (CHARTERED_BANK_INTEREST) | V36691, V36811, V36875 | 0,85 × bloque A (regla aprobada t511u) + 0,15 × bloque B (4 series, sin V36852, solo si está al día) |
| 4 · Tipos | letras 1/6/12 m, CL.CDN.MOST.1DL, OPERATING.BAND.LO/HI; grupo «Presión repo CAD overnight» | — | sin cambios |

**t511u (decisiones de Sander, 5-dic-2026) — sustituye lo que sigue donde haya conflicto:**
- Regla A **aprobada**: 8 tipos publicados frente a hace 28 días; mayoría estricta de los válidos (mínimo 4) → RELAJA (verde +1,0), ENDURECE (rojo −1,5), ESTABLE (amarillo 0).
- **Mezcla dentro de la capa:** banca = **0,85** × bloque A + **0,15** × bloque B (ACELERA +1 · FRENA −1 · ESTABLE 0; 4 series, sin V36852). Fiscal = **0,85** × V36628 semanal + **0,15** × CSV RG mensual. El componente mensual vota solo si está al día con su calendario; si no, su 0,15 vuelve al semanal.
- **Umbrales fiscales (aprobados t513u):** V36628: z de −Δ semanal ≥ 0,5 → INYECTA; ≤ −0,5 → DRENA; si no, ESTABLE. CSV RG: |Δ 28 días| < 2 % del nivel → ESTABLE (baja = INYECTA, sube = DRENA).
- **Banderas (t513u):** regla general `<CAPA>_DIVERGENTE` para toda capa con referencia B: `TRANSMISION_DIVERGENTE` (banca) y `FISCAL_DIVERGENTE` (fiscal) cuando sale CONTRADICE, con la confianza de la capa −1 nivel y sin cambiar su dirección.
- Cuatro estados de confirmación: CONFIRMA · SIN CONTRADICCIÓN · CONTRADICE · SIN DATO NUEVO.
- Los derivados diarios del CSV RG no votan ni en el régimen ni en los escenarios (quitados de L1 y L2). L6 usa `banking.volume_confirmation == CONTRADICE`.

La capa bancaria pasa de la regla mensual (H.8 v2.1, Δ% m/m de C1/C2) a la regla semanal del bloque A: mayoría estricta de los
8 tipos publicados frente a 4 semanas antes (baja = GREEN +1,0 · sube = RED −1,5 · resto YELLOW 0). La calibración histórica
de los cortes del régimen no se rehace en esta orden. Las reglas están en `ingest/blocks.py` (`TRANSMISSION_PRICE_RULE`,
`VOLUME_RULE`, `confirm_state`, `FISCAL_DIR_Z`, `FISCAL_RG_STABLE_PCT`) y en `config/cad.json` (`layer_mix`).

## t514u (regla FRESCA / REFERENCIA, orden de Sander, 5-dic-2026)

Sustituye lo anterior donde haya conflicto. Detalle y verificación en `actas/ACTA_T514U_CAD_LIMPIO_20261205.md`. Los pesos del régimen no cambian (BC 0,45 · tipos 0,25 · fiscal 0,20 · banca 0,10). Los umbrales y la mezcla 0,85 / 0,15 de t511u–t513u se mantienen; cambia lo que se publica y qué series alimentan la capa 2 y el tipo de depósito.

- **Publicación:** los JSON de los bots y el panel CAD solo muestran FRESCA o REFERENCIA (`ingest/publish_clean.py`). Una serie que no esté al día sale del voto (`vote_gate` → «SIN DATO NUEVO») y se registra solo en `quality.json` (`withheld`). No hay PROXY ni nada DEGRADED visible.
- **Capa 2:** la cabecera es la lectura semanal de V36628 (`fiscal_flow_weekly_valet`, FRESCA, «Lectura fiscal semanal (−Δ caja del Gobierno en el BoC)»). Los derivados diarios del CSV RG (proxy, z, 7d, 30d, reserve impact, fiscal_regime / score / stress) ya no se construyen ni se publican. El CSV RG mensual sigue siendo referencia (0,15) si está al día.
- **GOCCADDEPTOT:** ya no se descarga. Se calcula como AP + V36628 (identidad verificada: 2134/2134 semanas, diferencia 0). Etiqueta «calculada: AP + BoC».
- **V36852 (`bank_assets`):** retirada a `history/cad/_retiradas/`. El bloque B sigue con 4 series.
- **`repurchased_private`:** retirada de lo publicado.
- **`deposit_rate`:** sale de `OPERATING.BAND.LO` (no de la fórmula «objetivo − 5 pb»).
- **OR/ORR (`overnight_ops_net_daily`):** ceros verificados en días hábiles sin operaciones, calendario de evento.
- **Sombra v0.4:** `history/cad/_shadow_v04.json` (fuera de los JSON de los bots).

## t515u (orden de Sander, 5-dic-2026)

- Alertas de la capa fiscal sobre la lectura que vota (−Δ V36628, z de 26 semanas): `fiscal_extraordinary` |z| ≥ 2; `fiscal_drain` DRENA dos semanas seguidas (umbrales ±0,5 de t513u). Las antiguas sobre derivados del CSV RG quedan retiradas.
- F3: «mes (4 semanas)» y «trimestre (13 semanas)» = sumas de −Δ V36628 (no votan). La narrativa omite lo que no existe.
- F1: abre con el diario TOTAL_SETTLEMENT_BALANCES (5 y 20 sesiones, desde la ruptura RTR 2026-11-04); V36636 semanal queda como control. El régimen del BC sigue votando con el B2 semanal (v0.3); el paso al diario es solo una propuesta en el acta.
- `quality.json.retenidas`: series retrasadas con su causa y «fuera del voto desde»; se vacía sola.
- V36852: sustituto StatCan pendiente de otra orden.

## Pendiente (t516u, decisión de Sander, 6-dic-2026)

- **Motor del régimen del BC:** sigue con el B2 semanal (V36636, v0.3). Revisar el paso al diario TOTAL_SETTLEMENT_BALANCES cuando haya **52 semanas de historia desde la ruptura RTR (4-nov-2026)**, es decir, a partir de noviembre de 2027, con recalibración de los cortes de era.
