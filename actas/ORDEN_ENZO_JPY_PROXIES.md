ORDEN DE SANDER PARA ENZO — JPY: SUSTITUIR LAS MÉTRICAS LENTAS (repo mesa-macro-fx)

Fecha: 05-dic-2026 · Autoriza: Sander, propietario. Esta orden es el OK expreso del propietario que exige el CLAUDE.md del repo para los cambios de metodología del JPY descritos abajo. Nada fuera de esta orden.

ENZO, la Mesa Macro FX solo puede usar métricas diarias o semanales. En el JPY hay 28 métricas lentas: 20 mensuales y 8 del balance del BoJ que sale cada 10 días (BoJ Accounts). Ya están trianguladas con 7 IA y decididas por mí. Casi todo lo diario que hace falta ya lo descarga el repo desde el fichero diario del BoJ «Sources of Changes in Current Account Balances at the Bank of Japan and Market Operations» (cab_daily, reserve_balances_daily, excess_reserves_daily, cab_non_reserve_daily, banknotes_factor_daily, ops_subtotal_daily, jgb_purchases_daily, pooled_collateral_ops_daily, clf_loans_daily, slf_daily, monetary_base_daily, treasury_funds_daily, treasury_funds_projection), además de TONA, el call, el Tokyo Repo Rate, la curva de JGB y los resultados de subastas de JGB del MoF. Reutiliza ese código y no dupliques descargas. Las demás series del JPY, que ya son diarias o semanales, NO se tocan salvo lo que se dice aquí.

Método obligatorio: diagnóstico → cambio → verificación. Cada serie se verifica en la fuente primaria (BoJ, MoF, JBA, JASDEC, JSDA) con URL y fecha en el acta. Nunca rellenar, estimar ni presentar como actual un dato viejo.

Regla A + B (se aplica en toda esta orden)

- A: cada capa se lee con series diarias o semanales.
- B: cuando una métrica lenta no tiene sustituto fiel, se mantiene como «mensual · referencia» o «cada 10 días · referencia», con su fecha real. No vota en el régimen, pero sí se tiene en cuenta: con cada dato nuevo, calcula si va en el mismo sentido que la lectura diaria/semanal de su capa y publica en data/jpy/<capa>.json y en agent.json el estado CONFIRMA, SIN CONTRADICCIÓN (uno de los dos sale estable), CONTRADICE o SIN DATO NUEVO. Si es CONTRADICE, activa la bandera de divergencia de esa capa (<CAPA>_DIVERGENTE, por ejemplo TRANSMISION_DIVERGENTE) y baja un nivel la confianza de la capa, sin cambiar su dirección. Nunca se repiten ni se interpolan como si fueran diarias o semanales.
- Para los saldos de cada 10 días, la comprobación B es una conciliación: el flujo diario acumulado desde el último saldo debe explicar el saldo siguiente. Si no cuadra, se marca CONTRADICE y se documenta.
- Peso de B (decisión de Sander, 05-dic-2026; sustituye a cualquier «no vota» de esta orden): la referencia mensual o trimestral sí vota, con poco peso. En cada capa: puntuación de la capa = 0,85 × lectura A (diaria/semanal) + 0,15 × lectura B (mensual/trimestral).
  - La lectura B es la dirección de sus series de referencia de esa capa (mayoría; ESTABLE = 0), con la misma convención de signo que la lectura A de la capa.
  - B solo vota si su último dato está al día con su propio calendario de publicación. Si está fuera de calendario o no hay dato, su 0,15 vuelve a A (la capa queda 100 % A). Nunca se repite ni se interpola un dato mensual para que vote más veces.
  - Se mantienen además el estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y la bandera <CAPA>_DIVERGENTE con la bajada de un nivel de confianza.
  - Los pesos entre capas del régimen no cambian. Los 0,85 / 0,15 van en el config de la divisa y en su CALIBRACION_<CCY>.md.

0. Versiones y reloj del fichero diario (hacer primero)

- El BoJ publica tres versiones: jp = previsión, jx = provisional, jd = definitivo. El provisional y la previsión salen hacia las 18:00 de Tokio (19:00 el último día hábil del mes, salvo diciembre); el definitivo del día anterior, hacia las 10:00 de Tokio (02:00 de Malabo).
- El histórico solo se construye con jd. jx puede mostrarse como «provisional» y jp como «previsión», siempre etiquetados y nunca mezclados en el histórico.
- La base monetaria solo viene en el definitivo. Cada dato se guarda con su día de referencia; nunca se asigna el definitivo de un día al cierre FX de ese mismo día.
- Usa la ruta viva https://www.boj.or.jp/en/statistics/boj/fm/juq/index.htm. El antiguo www3.boj.or.jp/market/en/... está congelado desde octubre de 2025: comprueba que el repo no dependa de él.
- Una celda vacía en el fichero diario significa que ese día no hubo operación; no es un saldo cero.
- Comprueba los signos con el definitivo del 3-dic-2026: billetes −700, Tesoro y otros +6.300, variación de la cuenta corriente +7.800 (en 100 millones de yenes).

1. Se retiran (tienen sustituto diario fiel)

- Métrica 8 — reservas del balance cada 10 días (current deposits): la sustituye cab_daily. Validación: 30-nov, 408,20 (diario) frente a 408,13 billones de yenes (balance); 20-nov, 410,16 frente a 410,10. Deja de descargarse como serie de régimen.
- Métrica 28 — base monetaria mensual (MABS1AN11): la sustituye monetary_base_daily. Calcula además el promedio mensual con los datos diarios definitivos para poder compararlo con la definición oficial.
- Sus CSV se mueven a history/jpy/_retiradas/. No se borran.

2. Banco central

- Métrica 1 (factores mensuales MASDM…, MABCLE16): A = factores diarios que ya están (billetes, Tesoro, operaciones). B = se mantiene el mensual como referencia, porque es el único que separa el Tesoro por dentro.
- Métrica 2 (reservas por tipo de entidad, MACAB…): A = reparto diario sujetas / no sujetas a encaje y exceso, que ya está. B = el mensual se mantiene como referencia (único con el exceso de los bancos extranjeros).
- Métrica 3 (activos totales): sin sustituto. B = se mantiene cada 10 días. Contexto diario: base monetaria y reservas.
- Métrica 4 (JGB del BoJ): A = compras diarias (ya están) + calendario de vencimientos de la cartera del BoJ por emisión, construido con «JGBs Held by the Bank of Japan» (https://www.boj.or.jp/en/statistics/boj/other/mei/index.htm), mostrado como eventos futuros con fecha e importe. B = el saldo cada 10 días, con conciliación: saldo anterior + compras − vencimientos ≈ saldo nuevo.
- Métrica 5 (préstamos del BoJ): A = flujos diarios por facilidad (ya están) + saldo vivo reconstruido con las fechas de inicio y fin de cada operación (ficheros ope del BoJ, https://www.boj.or.jp/en/statistics/boj/fm/ope/index.htm), anclado al último saldo cada 10 días. B = el saldo cada 10 días, con conciliación.
- Métrica 6 (activos en divisas): sin sustituto. B = se mantiene cada 10 días.
- Métrica 7 (billetes): A = factor billetes diario (ya está) + stock implícito de billetes = base monetaria − cuentas corrientes − monedas; las monedas se toman del último dato mensual de la base monetaria por componentes. B = el saldo cada 10 días, con conciliación (validado: del 20 al 30-nov el factor sumó −0,19 billones y el balance subió +0,19).
- Métrica 10 (repos pasivos): A = flujo diario de la facilidad de préstamo de valores (ya está; es una parte mínima del saldo). B = el saldo cada 10 días se mantiene. Investiga qué compone el saldo de «Payables under repurchase agreements» (39,68 billones el 30-nov): ver punto 4.

3. Tesoro

- Métrica 9 («TGA» japonesa, depósitos del Gobierno en el BoJ): A = treasury_funds_daily como efecto en reservas (etiqueta: «Tesoro y otros: efecto en reservas»). B = el saldo cada 10 días es el único saldo y se mantiene. El factor diario no reconstruye el saldo (ver punto 4): no lo uses para eso.
- Métricas 11 y 16 (pagos fiscales netos; ingresos y pagos del Tesoro): A = treasury_funds_daily + nueva serie diaria «Fiscal sin deuda (estimación)» = factor Tesoro − (emisión de JGB y letras liquidada ese día − vencimientos de ese día), con las subastas del MoF por fecha de emisión. Etiquétala como cálculo propio. Recuerda que «others» incluye también movimientos de autoridades monetarias extranjeras. B = MASDM@01 y el Excel mensual del MoF se mantienen como referencia.
- Métrica 12 (JGB emitidos): A = resultados de subasta del MoF que ya descarga el repo, llevados a fecha de emisión, sumando todos los tramos (competitivo, no competitivo y reaperturas). B = MASDM254 se mantiene.
- Métrica 13 (JGB amortizados): A = calendario de vencimientos de JGB (cálculo propio, confianza baja). B = MASDM255 se mantiene.
- Métrica 14 (letras netas): A = libro de letras por número de emisión con los resultados del MoF (https://www.mof.go.jp/english/policy/jgbs/auction/calendar/index.htm): altas en fecha de emisión y bajas en vencimiento; caja en efectivo (las letras se emiten al descuento), no en nominal. Hoy el repo solo descarga los resultados de JGB: añade las letras. B = MASDM273 se mantiene.
- Métricas 15 y 19 (factor divisas, FEFSA): sin sustituto en vivo. Añade el total mensual de intervención del MoF y el CSV con el detalle diario trimestral (https://www.mof.go.jp/english/policy/international_policy/reference/feio/index.html) como referencia ex post. B = MASDM26 y FEFSA se mantienen.
- Métricas 17 y 18 (impuestos, pensiones): sin sustituto. Añade una marca de evento el día 15 de los meses pares (pago ordinario de pensiones; el día hábil anterior si cae en festivo). B = se mantienen las mensuales.

4. Diagnóstico obligatorio: la «TGA» japonesa no cuadra

Del 20 al 30-nov-2026 el factor Tesoro diario drenó 2,06 billones de yenes, pero en el balance del BoJ los depósitos del Gobierno bajaron 0,73 billones (de 3,42 a 2,69) y los repos pasivos subieron 1,47 billones (de 38,21 a 39,68). La hipótesis, sin verificar, es que el excedente de caja del Tesoro se coloca en repos con el BoJ. Investígalo en la fuente primaria (BoJ, «Bank's Transactions with the Government» y notas del balance) y escribe el resultado en el acta. No cambies ninguna regla con esto sin mi OK.

5. Transmisión bancaria (métricas 20 a 27)

A — transmisión por precio (lo que se lee en cada análisis). Ya están en el panel: TONA y su volumen, call a 1 semana, 1 mes y 3 meses, Tokyo Repo Rate y curva de JGB. Añade:

- JBA TIBOR diario (https://www.jbatibor.or.jp/english/rate/). Uso interno: la web es informativa.
- Papel comercial vivo por sector emisor, de JASDEC, si es semanal y gratis (https://www.jasdec.com/en/statistics/). Verifica frecuencia, acceso y licencia antes de integrarlo; si no cumple, no lo integres y avísame. Etiqueta: «Financiación de mercado (papel comercial)», no «crédito bancario».

Etiqueta del bloque: «Transmisión por precio». La capa bancaria del régimen se calcula con este bloque.

B — referencia mensual. Se mantienen como «mensual · referencia», con la regla B (estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y bandera TRANSMISION_DIVERGENTE): FAAP@01, FAAPOBAL1, FAAPOBAL1@, FAAPOBRDCD5, MAM1NAM2M2MO, MAM1NAM3M3MO, MAM1NAM3M1MO y MAM1NAM3DMMO. No votan.

6. Otras series nuevas

- Previsión mensual del BoJ (juqp, https://www.boj.or.jp/en/statistics/boj/fm/juqp/index.htm): reparto previsto de billetes, JGB, letras y otros, y días de excedente o déficit. Se muestra como «previsión», nunca como dato observado.
- Encaje pendiente del periodo de mantenimiento, que viene al pie del fichero diario.
- Repatriación japonesa: flujos semanales de cartera del MoF (hueco del sistema G8 anotado el 04-dic-2026; hoy solo vive en el módulo sombra FLOWS como foto, no vota y no se ve en la pantalla de Japón). Fuente: International Transactions in Securities, semanal, https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/week.csv (verifica URL, columnas y signos en la página del MoF y cítalos en el acta). Se publica los jueves a las 08:50 de Tokio con la semana anterior: fecha cada dato por su semana de referencia y márcalo disponible desde el jueves.
  - El repo ya baja este CSV como foto (MoF ITS weekly CSV (snapshot) en el README): reutiliza ese código y construye el histórico semanal en history/jpy/ (el CSV del MoF trae semanas anteriores: cárgalas, no las inventes ni las rellenes).
  - Series a mostrar, en miles de millones de yenes, con su signo tal como lo publica el MoF: residentes → compras netas de bonos extranjeros a largo plazo, de acciones extranjeras y de deuda extranjera a corto; no residentes → compras netas de bonos japoneses a largo plazo, de acciones japonesas y de letras a corto.
  - Lectura derivada: «Repatriación» = venta neta de valores extranjeros por residentes (bonos largos + acciones), con su suma de 4 semanas. Repatriación = entrada de yenes; compra neta de extranjero = salida. Etiqueta: «flujo de cartera», nunca «intervención» ni «liquidez».
  - Se muestra en la pantalla de Japón como capa propia «Flujos de cartera», con su fecha real y alerta de frescura semanal.
  - Vota en el régimen (decisión de Sander, 05-dic-2026) como quinta capa del JPY, con peso 0,10 (ver los pesos nuevos en el punto 8). Reglas del voto:
    - Vota con la suma de 4 semanas de la repatriación, nunca con una semana suelta (el dato semanal es muy ruidoso).
    - Repatriación neta (residentes venden valores extranjeros) = a favor del JPY; compra neta de valores extranjeros = en contra del JPY. Tradúcelo a la misma convención de signo que usan las otras capas del régimen del JPY y escríbelo en el acta.
    - Banda neutral: calcula los umbrales con el histórico (por ejemplo, percentiles o z-score de la suma de 4 semanas sobre los últimos 3 años) y anótalos con su justificación en CALIBRACION_JPY.md. Dentro de la banda, la capa vota neutral.
    - Si el dato no está fresco (falta la publicación del jueves), la capa no vota y se aplica la regla de capa sin dato que ya usa el régimen; nunca se vota con una semana vieja.
    - Muestra al lado los flujos de no residentes (compras de bonos y acciones japonesas) como contexto, sin voto propio, para no contar dos veces el mismo canal.

7. No usar

- JSCC JGB Daily Statistics: es de pago.
- TORF de QUICK: licencia sin verificar.
- Main Accounts del BoJ por teléfono: no es descargable.
- Los Excel históricos del MoF van con retraso: para lo reciente, leer cada página de resultado.

8. Todos los datos al día, por capas, y lo aprendido con el CAD

Datos al día. Al terminar, todo el JPY queda con el último dato que haya publicado cada fuente, no solo lo que cambia esta orden: refresco completo de todas las vías (diaria, semanal, mensual y backfill), sin fixtures.

- Panel y data/jpy/*.json ordenados en las 4 capas de siempre: 1 · Banco central (Bank of Japan) · 2 · Tesoro / fiscal · 3 · Transmisión y crédito bancario (bloque A que vota 0,85 + referencia B 0,15) · 4 · Tipos y mercado monetario.
- Cada serie muestra fecha real del último dato, fecha de publicación y frescura según su propio calendario.
- En el acta, una tabla por capa: serie, código, fuente, frecuencia, último dato, publicación, estado (FRESCA / STALE / REFERENCIA). Cada STALE con su causa; si la fuente no ha publicado, se anota así y no se rellena.

Reglas que salieron del CAD (aplícalas aquí también):

1. Regla de dirección de cada capa escrita. Cada lectura A y B tiene su regla y sus umbrales en config/jpy.json y en CALIBRACION_JPY.md. Si esta orden no fija un umbral, propónlo como constante aislada marcada «PENDIENTE DE DECISIÓN DE SANDER» y pregúntame antes de fusionar.
2. Cuatro estados para la referencia B: CONFIRMA (mismo sentido) · SIN CONTRADICCIÓN (uno de los dos sale estable) · CONTRADICE · SIN DATO NUEVO.
3. Bandera <CAPA>_DIVERGENTE en cualquier capa que tenga referencia B (también FISCAL_DIVERGENTE, BANCO_CENTRAL_DIVERGENTE…), con la bajada de un nivel de confianza.
4. Escenarios: revisa todos los escenarios (L1, L2…) del config. Ninguna condición puede usar una serie mensual o trimestral directamente: sustitúyela por el estado de su capa (por ejemplo banking.volume_confirmation == CONTRADICE) y dime cuáles cambiaste.
5. Fuentes que se publican en lotes mensuales aunque traigan filas diarias: son referencia B; sus derivados diarios no votan ni en las capas ni en los escenarios.
6. Rama + PR, sin fusionar hasta mi orden, con smoke igual o mejor que main.
7. Después de fusionar: lanza el refresco del JPY en GitHub Actions y comprueba desde el VPS, en solo lectura, los 7 JSON en https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/data/jpy/<archivo>.json (agent, central_bank, fiscal, banking, rates, regime, quality): código HTTP y que su generated_at coincide con el refresco. Los bots leen de GitHub raw, no de Netlify. En el informe, la tabla de las 4 capas (estado, puntuación, último dato).
8. Panel limpio (regla t514u, del CAD): en el panel y en los JSON que leen los bots solo hay dos estados: FRESCA o REFERENCIA. Nada de PROXY (oficial calculado = FRESCA; aproximación aprobada = FRESCA con la etiqueta «aproximación» en el nombre; experimental o sin voto = no se publica ahí). Una serie que se queda STALE sale sola del voto y de agent.json (el bot ve «SIN DATO NUEVO»), se apunta solo en quality.json y vuelve cuando la fuente publica. Nada DEGRADED a la vista: se retira o se sustituye. Test en el smoke que falle si aparece otro estado. La divisa no se cierra hasta que el dashboard publicado no muestre ninguna marca STALE, DEGRADED o PROXY.
9. Lo más fresco, también en la cabecera y en la narrativa (t515u–t517u, del CAD): si existe un dato diario, la narrativa (F1–F7) y las tarjetas de cabecera abren con él (valor, fecha, variación de 5 y 20 sesiones), y el semanal o mensual va debajo como «control». La narrativa nunca dice «no publicado por la fuente»: lo que no existe se omite; lo que solo existe en mensual se da como referencia con su fecha. Las sumas de 4 y 13 semanas se calculan con la serie semanal.
10. quality.json con la lista retenidas (serie, código, capa, último dato, fecha en que debía publicarse, causa, «fuera del voto desde»), que se vacía sola. Es el único aviso de series retrasadas: los bots especialistas la leen y avisan a ARGOS y CIRO.
11. Alertas: si se retira una serie o un derivado que alimentaba una alerta, la alerta se rehace sobre la lectura que vota; ninguna capa se queda sin alertas.
12. Cierre: la divisa solo se cierra cuando Claude ha revisado por su cuenta el dashboard publicado (las 7 pestañas) y los 7 JSON en GitHub raw.

9. Reglas

- Pesos nuevos del régimen del JPY (decisión de Sander, 05-dic-2026), para que vote la repatriación: BC 0,30 · tipos 0,30 · fiscal 0,20 · banca 0,10 · flujos de cartera 0,10 (suma 1,00). Antes: BC 0,35 · tipos 0,35 · fiscal 0,20 · banca 0,10. Cambia config/jpy.json, el cálculo del régimen y los tests que fijen los pesos, sin debilitarlos. Fuera de esto, solo cambia qué series alimentan cada capa, según esta orden.
- bash tools/smoke.sh en verde antes de integrar; ninguna comprobación puede empeorar respecto a main. Actualiza los tests del JPY que dependan de las series retiradas sin debilitarlos.
- Coste cero: todo sale del BoJ, el MoF, la JBA, JASDEC y la JSDA, gratis.
- Acta en actas/ACTA_JPY_PROXIES_20261205.md: series retiradas (con su validación), añadidas, mantenidas como referencia, resultado del punto 0 (versiones y signos), resultado del diagnóstico del punto 4, la capa de repatriación (URL, columnas, signos, semanas cargadas, umbrales del voto y pesos nuevos) y verificación de cada código con URL y fecha.
- Actualiza CALIBRACION_JPY.md y la sección JPY del README con el nuevo mapa de series.

Criterio de terminado: el JPY no tiene ninguna serie lenta activa salvo las de referencia de esta orden (con su estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y las conciliaciones de los saldos cada 10 días funcionando); el histórico diario se construye solo con definitivos; no hay ninguna serie diaria o semanal STALE; la capa «Flujos de cartera» se ve en la pantalla de Japón con histórico semanal y vota con peso 0,10; las 4 capas se ven con la fecha real de cada dato y los 7 JSON se leen desde el VPS en GitHub raw con el generated_at del último refresco.
