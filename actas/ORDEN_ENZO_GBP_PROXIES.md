ORDEN DE SANDER PARA ENZO — GBP: SUSTITUIR LAS MÉTRICAS LENTAS (repo mesa-macro-fx)

Fecha: 05-dic-2026 · Autoriza: Sander, propietario. Esta orden es el OK expreso del propietario que exige el CLAUDE.md del repo para los cambios de metodología de la GBP descritos abajo. Nada fuera de esta orden.

ENZO, la Mesa Macro FX solo puede usar métricas diarias o semanales. En la GBP hay 22 métricas mensuales o más lentas. Ya están trianguladas con 8 IA y decididas por mí. Casi todos los datos que hacen falta ya los descarga el repo: Weekly Report del BoE (RPWB56A, RPWB55A, RPWB67A, RPWZ4TJ, RPWZ4TK, RPWZ4TM, RPWZOQ4…), SONIA (IUDSOIA), Bank Rate (IUDBEDR), gilts (IUDSNPY, IUDMNPY, IUDLNPY), operaciones STR e ILTR, ventas del APF, y del DMO los gilts en circulación (D1A), cupones (coupons_private_paid.csv), letras emitidas y vencidas, la emisión neta y el residuo semanal del Exchequer (exchequer_residual_weekly). Reutiliza ese código (ingest/blocks_gbp*.py) y no dupliques descargas. Las demás series de la GBP, que ya son diarias o semanales, NO se tocan salvo lo que se dice aquí.

Método obligatorio: diagnóstico → cambio → verificación. Cada serie se verifica en la fuente primaria (base de datos del BoE, DMO, ONS) con URL y fecha en el acta. Nunca rellenar, estimar ni presentar como actual un dato viejo.

Regla A + B (se aplica en toda esta orden)

- A: cada capa se lee con series diarias o semanales.
- B: cuando una métrica lenta no tiene sustituto fiel, se mantiene como «mensual · referencia» (o «periodo de mantenimiento · referencia»), con su fecha real. No vota en el régimen, pero sí se tiene en cuenta: con cada dato nuevo, calcula si va en el mismo sentido que la lectura diaria/semanal de su capa y publica en data/gbp/<capa>.json y en agent.json el estado CONFIRMA, SIN CONTRADICCIÓN (uno de los dos sale estable), CONTRADICE o SIN DATO NUEVO. Si es CONTRADICE, activa la bandera de divergencia de esa capa (<CAPA>_DIVERGENTE, por ejemplo TRANSMISION_DIVERGENTE) y baja un nivel la confianza de la capa, sin cambiar su dirección. Nunca se repiten ni se interpolan como si fueran diarias o semanales.
- Peso de B (decisión de Sander, 05-dic-2026; sustituye a cualquier «no vota» de esta orden): la referencia mensual o trimestral sí vota, con poco peso. En cada capa: puntuación de la capa = 0,85 × lectura A (diaria/semanal) + 0,15 × lectura B (mensual/trimestral).
  - La lectura B es la dirección de sus series de referencia de esa capa (mayoría; ESTABLE = 0), con la misma convención de signo que la lectura A de la capa.
  - B solo vota si su último dato está al día con su propio calendario de publicación. Si está fuera de calendario o no hay dato, su 0,15 vuelve a A (la capa queda 100 % A). Nunca se repite ni se interpola un dato mensual para que vote más veces.
  - Se mantienen además el estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y la bandera <CAPA>_DIVERGENTE con la bajada de un nivel de confianza.
  - Los pesos entre capas del régimen no cambian. Los 0,85 / 0,15 van en el config de la divisa y en su CALIBRACION_<CCY>.md.

0. Reloj de SONIA (hacer primero)

En la base gratuita del BoE, el SONIA del día T llega normalmente en T+2 días hábiles (09:00 de T+1 a los distribuidores; antes de las 10:00 del día hábil siguiente en la base). Comprueba cómo lo fecha hoy el repo. Cada observación de SONIA, de sus percentiles y de su volumen se guarda con su día de referencia, y el panel muestra esa fecha. Nunca se usa el SONIA de un día como si fuera el del día del cierre.

1. Banco central

Métrica 1 — OSF préstamo (YWMB84C):

- A: muestra STR vivo (RPWB67A) e ILTR vivo (RPWZ4TJ) con su variación neta semanal (no la adjudicación bruta), y en diario SONIA − Bank Rate en pb = 100 × (IUDSOIA − IUDBEDR) y el percentil 90 de SONIA frente al Bank Rate.
- Regla de interpretación en config y en agent.json: en el marco repo-led del BoE el STR es el canal normal de reservas; un STR alto no es estrés por sí solo. Señal de tensión = salto brusco del STR o del ILTR y SONIA o su percentil 90 por encima del Bank Rate.
- B: YWMB84C se mantiene como «periodo de mantenimiento · referencia», con la regla B.

Métrica 2 — OSF depósito (YWMB85C):

- A: reservas (RPWB56A, semanal) y percentiles 10 y 25 de SONIA frente al Bank Rate (diario). SONIA pegada al suelo = exceso de reservas.
- B: YWMB85C se mantiene como referencia, con la regla B.

Métrica 3 — Discount Window:

- No existe sustituto: el BoE publica el agregado con cinco trimestres de retraso. En el panel: «sin observación diaria/semanal».
- Alarma sistémica semanal: CTRF (RPWZ4TK). Si es mayor que cero, bandera CTRF_ACTIVA.
- Si quieres guardar el dato oficial (YWQZ5H4), solo como histórico, sin regla de confirmación.

2. Tesoro

Métrica 4 — CGNCR (RUUW):

- A: muestra la financiación neta del Tesoro por fecha de liquidación = gilts emitidos + letras emitidas − vencimientos, en efectivo (precio de adjudicación), no en nominal: una letra se emite al descuento. Etiqueta: «Financiación neta del Tesoro», no «déficit». Muestra también el residuo semanal del Exchequer que ya calcula el repo, con la etiqueta «estimación del flujo del Exchequer (residuo)».
- Regla anti doble conteo: un mismo movimiento de caja del Tesoro cuenta una sola vez en el régimen.
- B: RUUW se mantiene como referencia, con la regla B.

Métricas 5, 6 y 7 — gasto (MF6U), ingresos (ANBV) y PSNB ex (J5II):

- A: no existe sustituto. B: se mantienen como referencia, con la regla B.

Métrica 8 — intereses al sector privado (JW2P):

- A: muestra los cupones brutos programados de gilts (ya está coupons_private_paid.csv), y calcula la serie semanal «Intereses sobre reservas (estimación)» = RPWB56A × IUDBEDR / 52. Etiquétala como cálculo propio, no como dato publicado.
- B: JW2P se mantiene como referencia, con la regla B.

Métrica 9 — PSND ex:

- A: muestra gilts en circulación (D1A, por día hábil, campo TOTAL_AMOUNT_IN_ISSUE; si usas el ajuste por inflación, TOTAL_AMOUNT_INCLUDING_IL_UPLIFT, pero nunca los dos sumados) más las letras vivas reconstruidas con las emisiones y vencimientos que ya descarga el repo. Etiqueta: «Deuda bruta negociable», no «deuda neta».
- B: activa PSND ex (HF6W, ONS) como referencia, con la regla B. Hoy está en estado «pending».

3. Transmisión bancaria (métricas 10 a 22)

A — transmisión por precio (lo que se lee en cada análisis). Calcula y muestra en la capa bancaria, diarias:

- SONIA − Bank Rate (la misma del punto 1).
- Curva OIS GBP a 2 y 5 años, del fichero diario de curvas del BoE (https://www.bankofengland.co.uk/statistics/yield-curves). Se publica como objetivo antes del mediodía del día hábil siguiente.
- Gilt a 5 años (IUDSNPY), que ya está.

Etiqueta del bloque: «Transmisión por precio». Son precios, no volúmenes. La capa bancaria del régimen se calcula con este bloque.

B — referencia mensual. Se mantienen como «mensual · referencia», con la regla B (estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO y bandera TRANSMISION_DIVERGENTE): RPMB53Q, RPMB54Q, RPMB57Q, RPMB58Q, LPMBZ2A, LPMBZ2C, LPMVTVJ, LPMVTVX, LPMB3PS, LPMBC57, LPMVWNQ, LPMVVHR y LPMAUYN. No votan.

- Activa también como referencia el tipo efectivo de los préstamos nuevos (familia IUM, Effective interest rates del BoE). Hoy está en estado «pending». Verifica en la base del BoE los códigos exactos antes de integrarlos (una IA citó IUMB482, IUMB479, IUMBX67 e IUMHPTL: compruébalos, no los des por buenos).

4. Series diarias o semanales nuevas que hay que añadir

Verifica cada código en la base del BoE antes de integrarlo:

- Percentiles de SONIA IUDZLS6, IUDZLS7, IUDZLS8 e IUDZLS9, y volumen IUDZLT2 (diarios, con el reloj del punto 0). Dispersión en pb = 100 × (IUDZLS9 − IUDZLS6). Capa de tipos.
- Stock de gilts del APF YWWB9T9 y ventas semanales del APF YWWZOG2. Capa del banco central (ritmo del QT).
- Flujos de gilts indexados del DMO (informe D5I), para completar los cupones. Capa fiscal.

5. Avisos: no usar o vigilar

1. Ways and Means (RPWB72A) está fijo en 370 M£: no sirve como cuenta del Tesoro. El Reino Unido no publica la caja semanal del Tesoro; no inventes una «TGA británica».
2. Series muertas o vacías: RPWB57A y RPWB65A (OSF en el Weekly Report, sin datos), RPWB66A (discontinuada en 2022) e IUDGRON (repo de gilts, muerta desde 2018).
3. Term SONIA de ICE es de pago: no usar.
4. DMO: varias IA recibieron captcha o 403 al descargar de forma automática. Comprueba que las descargas actuales del repo siguen funcionando y, si alguna falla, avísame antes de cambiar de fuente.
5. ONS: una IA dijo que la API del ONS está retirada, pero el repo sigue recibiendo datos frescos (octubre de 2026). No toques lo que funciona; deja documentada en el acta una ruta de respaldo por si deja de responder.

6. Todos los datos al día, por capas, y lo aprendido con el CAD

Datos al día. Al terminar, todo el GBP queda con el último dato que haya publicado cada fuente, no solo lo que cambia esta orden: refresco completo de todas las vías (diaria, semanal, mensual y backfill), sin fixtures.

- Panel y data/gbp/*.json ordenados en las 4 capas de siempre: 1 · Banco central (Bank of England) · 2 · Tesoro / fiscal · 3 · Transmisión y crédito bancario (bloque A que vota 0,85 + referencia B 0,15) · 4 · Tipos y mercado monetario.
- Cada serie muestra fecha real del último dato, fecha de publicación y frescura según su propio calendario.
- En el acta, una tabla por capa: serie, código, fuente, frecuencia, último dato, publicación, estado (FRESCA / STALE / REFERENCIA). Cada STALE con su causa; si la fuente no ha publicado, se anota así y no se rellena.

Reglas que salieron del CAD (aplícalas aquí también):

1. Regla de dirección de cada capa escrita. Cada lectura A y B tiene su regla y sus umbrales en config/gbp.json y en CALIBRACION_GBP.md. Si esta orden no fija un umbral, propónlo como constante aislada marcada «PENDIENTE DE DECISIÓN DE SANDER» y pregúntame antes de fusionar.
2. Cuatro estados para la referencia B: CONFIRMA (mismo sentido) · SIN CONTRADICCIÓN (uno de los dos sale estable) · CONTRADICE · SIN DATO NUEVO.
3. Bandera <CAPA>_DIVERGENTE en cualquier capa que tenga referencia B (también FISCAL_DIVERGENTE, BANCO_CENTRAL_DIVERGENTE…), con la bajada de un nivel de confianza.
4. Escenarios: revisa todos los escenarios (L1, L2…) del config. Ninguna condición puede usar una serie mensual o trimestral directamente: sustitúyela por el estado de su capa (por ejemplo banking.volume_confirmation == CONTRADICE) y dime cuáles cambiaste.
5. Fuentes que se publican en lotes mensuales aunque traigan filas diarias: son referencia B; sus derivados diarios no votan ni en las capas ni en los escenarios.
6. Rama + PR, sin fusionar hasta mi orden, con smoke igual o mejor que main.
7. Después de fusionar: lanza el refresco del GBP en GitHub Actions y comprueba desde el VPS, en solo lectura, los 7 JSON en https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/data/gbp/<archivo>.json (agent, central_bank, fiscal, banking, rates, regime, quality): código HTTP y que su generated_at coincide con el refresco. Los bots leen de GitHub raw, no de Netlify. En el informe, la tabla de las 4 capas (estado, puntuación, último dato).
8. Panel limpio (regla t514u, del CAD): en el panel y en los JSON que leen los bots solo hay dos estados: FRESCA o REFERENCIA. Nada de PROXY (oficial calculado = FRESCA; aproximación aprobada = FRESCA con la etiqueta «aproximación» en el nombre; experimental o sin voto = no se publica ahí). Una serie que se queda STALE sale sola del voto y de agent.json (el bot ve «SIN DATO NUEVO»), se apunta solo en quality.json y vuelve cuando la fuente publica. Nada DEGRADED a la vista: se retira o se sustituye. Test en el smoke que falle si aparece otro estado. La divisa no se cierra hasta que el dashboard publicado no muestre ninguna marca STALE, DEGRADED o PROXY.
9. Lo más fresco, también en la cabecera y en la narrativa (t515u–t517u, del CAD): si existe un dato diario, la narrativa (F1–F7) y las tarjetas de cabecera abren con él (valor, fecha, variación de 5 y 20 sesiones), y el semanal o mensual va debajo como «control». La narrativa nunca dice «no publicado por la fuente»: lo que no existe se omite; lo que solo existe en mensual se da como referencia con su fecha. Las sumas de 4 y 13 semanas se calculan con la serie semanal.
10. quality.json con la lista retenidas (serie, código, capa, último dato, fecha en que debía publicarse, causa, «fuera del voto desde»), que se vacía sola. Es el único aviso de series retrasadas: los bots especialistas la leen y avisan a ARGOS y CIRO.
11. Alertas: si se retira una serie o un derivado que alimentaba una alerta, la alerta se rehace sobre la lectura que vota; ninguna capa se queda sin alertas.
12. Cierre: la divisa solo se cierra cuando Claude ha revisado por su cuenta el dashboard publicado (las 7 pestañas) y los 7 JSON en GitHub raw.

7. Reglas

- Pesos del régimen de la GBP sin cambios (BC 0,45 · tipos 0,35 · fiscal 0,10 · banca 0,10). Solo cambia qué series alimentan cada capa, según esta orden.
- bash tools/smoke.sh en verde antes de integrar; ninguna comprobación puede empeorar respecto a main.
- Coste cero: todo sale del BoE, el DMO y el ONS, gratis.
- Acta en actas/ACTA_GBP_PROXIES_20261205.md: series añadidas, mantenidas como referencia, resultado del reloj de SONIA (punto 0) y verificación de cada código con URL y fecha.
- Actualiza CALIBRACION_GBP.md y la sección GBP del README con el nuevo mapa de series.

Criterio de terminado: la GBP no tiene ninguna serie lenta activa salvo las de referencia de esta orden (con su estado CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO funcionando); SONIA y sus percentiles van fechados por su día de referencia; no hay ninguna serie diaria o semanal STALE; las 4 capas se ven con la fecha real de cada dato y los 7 JSON se leen desde el VPS en GitHub raw con el generated_at del último refresco.
