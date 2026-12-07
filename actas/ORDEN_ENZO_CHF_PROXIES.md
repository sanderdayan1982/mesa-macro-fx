ORDEN DE SANDER PARA ENZO — CHF: SUSTITUIR LAS MÉTRICAS LENTAS (repo mesa-macro-fx)

Fecha: 05-dic-2026 · Autoriza: Sander, propietario. Esta orden es el OK expreso del propietario que exige el CLAUDE.md del repo para los cambios de metodología del CHF descritos abajo. Nada fuera de esta orden.

ENZO, la Mesa Macro FX solo puede usar métricas diarias o semanales. Prioridad 1: diario. Prioridad 2: semanal. Solo se usa semanal cuando no existe diario honesto. En el CHF hay 33 métricas lentas (32 mensuales y 1 trimestral). Ya están trianguladas con 7 IA y decididas por mí.

El repo ya descarga casi todo lo diario y semanal que hace falta: depósitos a la vista semanales (GI, UEB, TG), GU de snbgwdmigirow, los tipos de snbgwdzid (LZ, SARON, ZIGBL, ZIG, FREI, ENG), la curva zirepo, la curva de la Confederación SNB1A.SNB.NSS.KZS.EID (1 a 30 años) y las subastas de la EFV (resultate-gmbf.xlsx y resultate-anleihen.xlsx). Reutiliza ese código y no dupliques descargas. Las demás series del CHF, que ya son diarias o semanales, NO se tocan salvo lo que se dice aquí.

Método obligatorio: diagnóstico → cambio → verificación. Cada serie se verifica en la fuente primaria (SNB data portal, snb.ch, marketoperations.snb.ch, EFV) con URL y fecha en el acta. Nunca rellenar, estimar ni presentar como actual un dato viejo.

Regla especial del CHF — aproximaciones calculadas. Donde esta orden pide una aproximación, se implementa con la fórmula exacta que se da aquí. Además:

- Lleva siempre la etiqueta «aproximación» en data/chf/*.json, en agent.json y en el panel. Nunca se presenta como dato oficial.
- Antes de activarla, reproduce su validación con el histórico del repo, de enero de 2021 al último dato, y escríbela en CALIBRACION_CHF.md: correlación de niveles y de cambios, error medio, error absoluto medio y % de acierto de dirección. Debajo de cada resultado pon los meses en que falla.
- Si tu validación sale claramente peor que la de referencia que doy en cada punto, no la actives y avísame.

Hecho que condiciona todo el CHF: el SNB publica al día siguiente el precio y la dirección de sus operaciones (repos: CT = el SNB toma francos y drena, CP = el SNB presta francos e inyecta; plazo y tipo; SNB Bills: rendimiento marginal T+1 a las 18:00). Los importes de repos, SNB Bills y swaps solo se publican el último día hábil del mes siguiente (FAQ del SNB). Por eso está prohibido construir un «stock vivo diario» de Bills o de repos sumando subastas: no existe el dato de entrada.

Regla A + B (se aplica en toda esta orden)

- A: cada capa se lee con series diarias (prioridad 1) o semanales (prioridad 2).
- B: cuando una métrica lenta no tiene sustituto fiel, se mantiene como «mensual · referencia» o «trimestral · referencia», con su fecha real. No vota en el régimen, pero sí se tiene en cuenta: con cada dato nuevo, calcula si va en el mismo sentido que la lectura diaria/semanal de su capa y publica en data/chf/<capa>.json y en agent.json el estado CONFIRMA, SIN CONTRADICCIÓN (uno de los dos sale estable), CONTRADICE o SIN DATO NUEVO. Si es CONTRADICE, activa la bandera de divergencia de esa capa (<CAPA>_DIVERGENTE, por ejemplo TRANSMISION_DIVERGENTE) y baja un nivel la confianza de la capa, sin cambiar su dirección. Nunca se repiten ni se interpolan como si fueran diarias o semanales.
- Peso de B (decisión de Sander, 05-dic-2026; sustituye a cualquier «no vota» de esta orden): la referencia mensual o trimestral sí vota, con poco peso. En cada capa: puntuación de la capa = 0,85 × lectura A (diaria/semanal) + 0,15 × lectura B (mensual/trimestral).
  - La lectura B es la dirección de sus series de referencia de esa capa (mayoría; ESTABLE = 0), con la misma convención de signo que la lectura A de la capa.
  - B solo vota si su último dato está al día con su propio calendario de publicación. Si está fuera de calendario o no hay dato, su 0,15 vuelve a A (la capa queda 100 % A). Nunca se repite ni se interpola un dato mensual para que vote más veces.
  - Se mantienen además el estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y la bandera <CAPA>_DIVERGENTE con la bajada de un nivel de confianza.
  - Los pesos entre capas del régimen no cambian. Los 0,85 / 0,15 van en el config de la divisa y en su CALIBRACION_<CCY>.md.

0. Arreglos previos (hacer primero)

1. Los 5 tipos marcados ARREGLAR (central_bank.policy_rate, rate_up_to_threshold, rate_above_threshold, threshold_factor, special_rate y sus copias en rates.*, todos de snbgwdzid, último dato 27-nov-2026). Diagnóstico probable: no están rotos. El cubo snbgwdzid trae observaciones diarias pero se actualiza con el paquete semanal del lunes a las 10:00; el SARON del mismo cubo, con la misma fecha 27-nov, sale como fresco. Comprueba en la fuente cuándo se publica de verdad (el README dice «daily T-1 10:00 CET»: confírmalo o corrígelo) y:
   - pon un umbral de frescura coherente para todo el cubo (el mismo para SARON y para los demás tipos), según su publicación real;
   - añade como fuente del día el fichero vivo del SNB https://www.snb.ch/public/rates/interestRates.xlsx (o el RSS https://www.snb.ch/public/en/rss/interestRates): columnas SARH (SARON), R10, tipo oficial, LSFF (tipo especial), SNBGIRO1, SNBGIRO2 y SNBFBF (factor umbral). Cubre unos 12 meses y sale el mismo día; el cubo queda como histórico.
   - Un tipo que solo cambia por decisión de política no es «stale» mientras la fuente esté al día.
2. zirepo (SAR1W, SAR1M, SAR3M): la edición del 23-nov llega solo al 13-nov (unos 10 días de retraso por edición). Revisa por qué sale «fresco»: la frescura debe medirse contra el calendario real de publicación del cubo y mostrar la fecha real del dato.
3. rendoblid y rendoblim están discontinuados desde julio de 2025. Confirma que nada del CHF los usa. La curva viva es la que ya está (SNB1A.SNB.NSS.KZS.EID).
4. Base monetaria duplicada: central_bank.monetary_base y banking.monetary_base_monthly leen las dos snbmoba:N0. Quita el duplicado y confirma en https://data.snb.ch/api/cube/snbmoba/dimensions/en qué código es la base monetaria (una IA la identifica como N2 = billetes N1 + depósitos de bancos nacionales GB, ambos en medias mensuales).
5. babilpobm: una IA dice que este cubo termina en 2011-02 y que el vivo es babilapoum (activo) / babilppoum (pasivo). El panel lo marca fresco a 2026-09. Verifica qué cubo se lee de verdad y, si hace falta, cámbialo.
6. Unidades del Excel de MMDRC: la columna de rendimiento (Rendite p.a. / Yield p.a.) viene en tanto por uno: multiplica por 100 para compararla con los tipos del SNB.

1. Se retiran (tienen sustituto fiel)

Sus CSV se mueven a history/chf/_retiradas/. No se borran.

- Depósitos a la vista de bancos nacionales a fin de mes (central_bank.sight_deposits_domestic_monthly, snbbipo:GB): lo sustituye la semanal GI (ya está). Etiqueta de GI: «media semanal», nunca «cierre de mes» (difiere del cierre sobre todo en los cierres de trimestre).
- Base monetaria mensual (la que quede tras el punto 0.4): la sustituye la aproximación semanal del punto 2.2. Los billetes snbbipo:N se quedan como entrada.
- Rendimiento mensual de las letras a 3 meses (fiscal.mmdrc_3m_yield_monthly, zimoma:EG3M): lo sustituye la serie semanal del punto 3.3.

2. Banco central

1. Cumplimiento de reservas mínimas (min_reserve_compliance_pct): A = aproximación semanal:
   - Al cerrar cada periodo (del 20 de un mes al 19 del siguiente): 100 × GU(día 19) ÷ GA(último publicado). El dato de snbgwdmigirow:GU fechado el día 19 es la media del periodo.
   - Dentro del periodo: 100 × media de los GU semanales desde el día 20 ÷ GA(último publicado).
   - Referencia de validación (2021-01 a 2026-09, n=69): GU del 19 frente a bamire:TB,GN → corr 1,000, error absoluto medio 187 millones; cumplimiento frente a bamire:TB,EGP → dirección 89,7 %, error absoluto medio 27 puntos sobre un nivel de unos 900 %.
   - B = bamire TB/EP y TB/GA se mantienen. Revisa que central_bank.excess_to_required_ratio (el reserves_metric del config) quede coherente con esta fórmula.
2. Base monetaria: A = aproximación semanal media de los GI de las semanas del mes en curso + N del último balance publicado. Antes del primer GI del mes, vacío. Etiqueta: «base monetaria (media del mes) · aproximación». Referencia (2021-01 a 2026-10, n=70, frente a la base de snbmoba): corr de cambios 0,988, error absoluto medio 1.049 millones (0,18 %), dirección 97,1 % (falla 2023-01 y 2025-04).
3. Operaciones diarias del SNB (sustituyen a mm_operations_absorbed_month, mm_operations_supplied_month, absorbing_repos, supplying_repos como señal de A): nuevo bloque diario «Operaciones del SNB (sin importe)», desde el PDF https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/repo_conducted_operations/publications0_en/repo_conducted_operations.n.pdf o el feed Atom documentado en https://marketoperations.snb.ch/en/documentation (descubrimiento: https://marketoperations.snb.ch/public/marketoperation/v1/en.atom.xml). Por cada día: hubo repo CT (drena) sí/no, hubo repo CP (inyecta) sí/no, plazo, tipo y diferencial.
   - Señal binaria de provisión: si no hay ninguna CP, la provisión por repo es «≈0». Un CP aislado no se etiqueta como estrés (el SNB hace pruebas operativas).
   - No sumes operaciones en USD como provisión de CHF.
   - B = snbbipo:VRGSF, snbbipo:FRGSF y las sumas mensuales de gmges.xlsx se mantienen.
4. SNB Bills: A = nuevo bloque semanal desde el PDF https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/snb_bills_res/publications0_en/snb_bills_res.n.pdf (T+1, 18:00): por subasta, ISIN, plazo, rendimiento marginal y diferencial con el SARON del mismo día en pb (100 × (rendimiento − SARON)). El tramo a 28 días es el que se compara con el SARON; el largo (84, 168 o 336 días) se muestra aparte porque incluye prima de plazo. Ejemplo para el test: 3-dic-2026, 28 días −0,019 % frente a SARON −0,04 % = +2,1 pb.
   - Calendario de vencimientos: fechas de amortización por ISIN desde https://marketoperations.snb.ch/en/snb-bills, sin importe.
   - snbbillshreg incluye la cartera propia del SNB (210.189 millones en el registro frente a ES 85.192 a finales de octubre): no lo sumes como circulación.
   - B = snbbipo:ES, bills_maturity_ladder y snb_bills_auction_month (cobertura) se mantienen.
5. Facilidad de escasez: A = solo el precio diario (ENG / LSFF). B = snbbipo:GD se mantiene. Corrige la etiqueta: GD («préstamos garantizados») y la facilidad de escasez (LSFF, que va por repo) no son lo mismo.
6. Compras de divisas (fx_transactions_quarterly): sin sustituto. B = trimestral con la regla B. Prohibido etiquetar un cambio de GI o TG como «intervención del SNB» en datos, agent.json o panel: la validación dio errores de 18.000 a 23.000 millones por trimestre y de −177.000 en 2022-T4.
7. Se mantienen como referencia B, sin sustituto: min_reserve_requirement, fx_investments, total_assets, banknotes (además es entrada del 2.2), sight_deposits_foreign, swap_balances_chf. GSGSF vale 0 todos los meses desde 2019: no es un fallo del feed.
8. UEB se queda como contexto con la etiqueta «otros depósitos a la vista (mezcla: Confederación, extranjeros y otros)», sin voto. Nunca se etiqueta como «bancos extranjeros» ni como «caja de la Confederación».

3. Tesoro (Confederación)

1. Caja de la Confederación en el SNB (amounts_due_to_confederation, snbbipo:VB): sin sustituto. B = se mantiene mensual. No hay «TGA suiza» semanal.
2. Bonos en circulación (bonds_outstanding): sin saldo semanal. B = se mantiene mensual. Las subastas de bonos siguen como evento.
3. Letras a 3 meses: nueva serie semanal fiscal.mmdrc_3m_auction_yield desde resultate-gmbf.xlsx, filtrando plazo de 80 a 100 días, en porcentaje (punto 0.6). Si una semana no hay subasta a ese plazo, se queda vacía. Fecha de la subasta y fecha de liquidación aparte (la subasta de finales de diciembre se liquida en enero). Referencia: la última subasta del mes frente a zimoma:EG3M → corr de cambios 0,990, error absoluto medio 0,002 pp, dirección 97,1 % (2021-01 a 2026-11, n=71). Último dato: 1-dic-2026, 91 días, −0,0237 %. Revisa si rates.mmdrc_3m_yield ya hace esto: si es así, reutilízala y no la dupliques.
4. Cobertura de MMDRC: nueva serie semanal pujas ÷ importe emitido del mismo Excel. Etiqueta: «demanda de letras del Tesoro».

4. Tipos (diario, prioridad 1)

- Diferencial SARON − tipo oficial, diario, en pb (fuente del día: punto 0.1). Es el objetivo operativo del SNB.
- Holgura frente al umbral remunerado, semanal: GI ÷ (FREI × GA), etiquetada «aproximación». Antes, confirma en las instrucciones del SNB cómo se define el umbral (factor × reservas mínimas exigidas) y cítalo en el acta. Si la definición no coincide, no la actives y avísame.
- Comprobación semanal: TG = GI + UEB (27-nov-2026: 427.618 + 21.568 = 449.186). Si no cuadra, alerta de calidad.

5. Transmisión bancaria

A — transmisión por precio (lo que se lee en cada análisis):

- Hipoteca fija a 5 años · aproximación diaria: confed_5y(día) + media de (zikrepro 05Q/50 − media mensual de confed_5y) de los 12 meses anteriores. El diferencial se recalcula con cada dato nuevo de zikrepro y solo usa meses pasados. Referencia (2022-01 a 2026-10, n=58): dirección 78,9 %, error absoluto medio 0,136 pp.
- Hipoteca fija a 10 años · aproximación diaria: lo mismo con confed_10y y zikrepro 05Q/10. Referencia: dirección 71,9 %, error absoluto medio 0,140 pp.
- Las dos salen de la misma curva: en el régimen cuentan como un solo voto. Muestra el diferencial usado al lado de la cifra (el margen bancario no se observa).
- Reservas de la banca (GI) como componente semanal de los activos líquidos, sin doble voto con el punto 1.
- Curva repo zirepo como precio de la financiación garantizada entre bancos (con su fecha real, punto 0.2).

La capa bancaria del régimen se calcula con este bloque.

B — referencia. Se mantienen con la regla B (estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y bandera TRANSMISION_DIVERGENTE): loans_domestic_total, mortgages_domestic, other_loans_domestic, customer_deposits, bank_liquid_assets, due_to_banks, m1, m2, m3, mortgage_rate_fixed_5y, mortgage_rate_fixed_10y y mortgage_rate_variable. No votan.

- Hipoteca variable: sin sustituto. No uses el SARON ni el tipo oficial como proxy: falló los 3 cambios reales de la mediana (0/3). Tampoco la confundas con la hipoteca ligada al SARON (SARJOBD / SARJ05), que es otra serie.
- Nunca etiquetes las reservas en el SNB como «M1», «depósitos de clientes» ni «crédito».

6. No usar

- Stock vivo diario de SNB Bills o repos reconstruido con subastas: los importes no se publican a tiempo.
- ΔTG o ΔGI como intervención en divisas.
- UEB como bancos extranjeros o como caja de la Confederación.
- snbbillshreg como circulación (incluye la cartera propia del SNB).
- rendoblid / rendoblim (discontinuados).
- SARON de pago de SIX: usar el que publica el SNB (el histórico es gratis tras 24 h).

7. Todos los datos al día, por capas, y lo aprendido con el CAD

Datos al día. Al terminar, todo el CHF queda con el último dato que haya publicado cada fuente, no solo lo que cambia esta orden: refresco completo de todas las vías (diaria, semanal, mensual y backfill), sin fixtures.

- Panel y data/chf/*.json ordenados en las 4 capas de siempre: 1 · Banco central (SNB) · 2 · Tesoro / fiscal · 3 · Transmisión y crédito bancario (bloque A que vota 0,85 + referencia B 0,15) · 4 · Tipos y mercado monetario.
- Cada serie muestra fecha real del último dato, fecha de publicación y frescura según su propio calendario.
- En el acta, una tabla por capa: serie, código, fuente, frecuencia, último dato, publicación, estado (FRESCA / STALE / REFERENCIA). Cada STALE con su causa; si la fuente no ha publicado, se anota así y no se rellena.

Reglas que salieron del CAD (aplícalas aquí también):

1. Regla de dirección de cada capa escrita. Cada lectura A y B tiene su regla y sus umbrales en config/chf.json y en CALIBRACION_CHF.md. Si esta orden no fija un umbral, propónlo como constante aislada marcada «PENDIENTE DE DECISIÓN DE SANDER» y pregúntame antes de fusionar.
2. Cuatro estados para la referencia B: CONFIRMA (mismo sentido) · SIN CONTRADICCIÓN (uno de los dos sale estable) · CONTRADICE · SIN DATO NUEVO.
3. Bandera <CAPA>_DIVERGENTE en cualquier capa que tenga referencia B (también FISCAL_DIVERGENTE, BANCO_CENTRAL_DIVERGENTE…), con la bajada de un nivel de confianza.
4. Escenarios: revisa todos los escenarios (L1, L2…) del config. Ninguna condición puede usar una serie mensual o trimestral directamente: sustitúyela por el estado de su capa (por ejemplo banking.volume_confirmation == CONTRADICE) y dime cuáles cambiaste.
5. Fuentes que se publican en lotes mensuales aunque traigan filas diarias: son referencia B; sus derivados diarios no votan ni en las capas ni en los escenarios.
6. Rama + PR, sin fusionar hasta mi orden, con smoke igual o mejor que main.
7. Después de fusionar: lanza el refresco del CHF en GitHub Actions y comprueba desde el VPS, en solo lectura, los 7 JSON en https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/data/chf/<archivo>.json (agent, central_bank, fiscal, banking, rates, regime, quality): código HTTP y que su generated_at coincide con el refresco. Los bots leen de GitHub raw, no de Netlify. En el informe, la tabla de las 4 capas (estado, puntuación, último dato).
8. Panel limpio (regla t514u, del CAD): en el panel y en los JSON que leen los bots solo hay dos estados: FRESCA o REFERENCIA. Nada de PROXY (oficial calculado = FRESCA; aproximación aprobada = FRESCA con la etiqueta «aproximación» en el nombre; experimental o sin voto = no se publica ahí). Una serie que se queda STALE sale sola del voto y de agent.json (el bot ve «SIN DATO NUEVO»), se apunta solo en quality.json y vuelve cuando la fuente publica. Nada DEGRADED a la vista: se retira o se sustituye. Test en el smoke que falle si aparece otro estado. La divisa no se cierra hasta que el dashboard publicado no muestre ninguna marca STALE, DEGRADED o PROXY.
9. Lo más fresco, también en la cabecera y en la narrativa (t515u–t517u, del CAD): si existe un dato diario, la narrativa (F1–F7) y las tarjetas de cabecera abren con él (valor, fecha, variación de 5 y 20 sesiones), y el semanal o mensual va debajo como «control». La narrativa nunca dice «no publicado por la fuente»: lo que no existe se omite; lo que solo existe en mensual se da como referencia con su fecha. Las sumas de 4 y 13 semanas se calculan con la serie semanal.
10. quality.json con la lista retenidas (serie, código, capa, último dato, fecha en que debía publicarse, causa, «fuera del voto desde»), que se vacía sola. Es el único aviso de series retrasadas: los bots especialistas la leen y avisan a ARGOS y CIRO.
11. Alertas: si se retira una serie o un derivado que alimentaba una alerta, la alerta se rehace sobre la lectura que vota; ninguna capa se queda sin alertas.
12. Cierre: la divisa solo se cierra cuando Claude ha revisado por su cuenta el dashboard publicado (las 7 pestañas) y los 7 JSON en GitHub raw.

8. Reglas

- Pesos del régimen del CHF sin cambios (BC 0,45 · tipos 0,30 · fiscal 0,10 · banca 0,15). Solo cambia qué series alimentan cada capa, según esta orden.
- bash tools/smoke.sh en verde antes de integrar; ninguna comprobación puede empeorar respecto a main. Actualiza los tests del CHF que dependan de las series retiradas sin debilitarlos.
- Coste cero: todo sale del SNB y de la EFV, gratis.
- Acta en actas/ACTA_CHF_PROXIES_20261205.md: diagnóstico y arreglos del punto 0 (con la conclusión sobre los 5 tipos), series retiradas, añadidas, mantenidas como referencia, la validación reproducida de cada aproximación (2.1, 2.2, 3.3, 5) y la verificación de cada código con URL y fecha.
- Actualiza CALIBRACION_CHF.md y la sección CHF del README con el nuevo mapa de series.

Criterio de terminado: el CHF no tiene ninguna serie lenta activa salvo las de referencia de esta orden (con su estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO funcionando); cada aproximación muestra su etiqueta y su validación en CALIBRACION_CHF.md; ningún tipo del SNB sale como STALE por un umbral mal puesto; TG = GI + UEB cuadra; las 4 capas se ven con la fecha real de cada dato y los 7 JSON se leen desde el VPS en GitHub raw con el generated_at del último refresco.
