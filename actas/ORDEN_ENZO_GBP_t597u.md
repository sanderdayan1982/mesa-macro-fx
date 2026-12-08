ORDEN PARA ENZO · GBP · t597u · se abre la GBP (con todo lo aprendido en CAD, AUD, NZD, CHF y JPY)

Autoriza: Sander, 8-dic-2026. Es la siguiente moneda. Antes:

- CAD, AUD, NZD, CHF y JPY cerrados y verificados por Claude;
- main 11e664e, smoke 83/83 a 0;
- barrera de publicación con --run-tests en las 8 monedas.

0 · Base

Retoma ORDEN_ENZO_GBP_PROXIES.md (5-dic) entera; va adjunta. Sigue vigente y no se ha aplicado:

- no hay percentiles de SONIA, curva OIS, estados B ni banderas _DIVERGENTE;
- quality.json no tiene retenidas;
- el panel sigue en español.

Incluye:

- el reloj de SONIA (punto 0);
- la regla A + B a 0,85/0,15;
- las métricas 1 a 22;
- las series nuevas (percentiles e volumen de SONIA, stock y ventas del APF, D5I);
- los avisos (Ways and Means fijo, series muertas, Term SONIA de pago, DMO con captcha, respaldo del ONS);
- las 12 reglas del CAD.

Los pesos del régimen no cambian: BC 0,45 · tipos 0,35 · fiscal 0,10 · banca 0,10.

1 · Lo que Claude ha encontrado hoy en la GBP (main 11e664e)

1. La capa semanal del BoE se ha quedado en el 25-nov. Afecta a reserves (650.276), tfsme, government_account, exchequer_residual_weekly, _4w y el régimen, que tiene as_of 2026-11-25.
   - El Weekly Report sale los jueves, con los datos del miércoles. Comprueba en la fuente si el del 2-dic se publicó el 3-dic o si el calendario real es otro, y por qué no entró.
   - Es el mismo fallo de calendario que tenía el CAD (t589u: solo una línea refrescaba la capa). Arréglalo igual.
   - Test: la capa semanal no va por detrás de la última edición publicada, con 1 día hábil de margen.
2. Series de eventos y operaciones marcadas STALE:
   - apf_gilt_sales_by_bucket, apf_sales_daily y apf_sales_5d (15-sep);
   - osf_lending_usage y osf_deposit_usage (17-sep);
   - ctrf_net_daily (28-ago-2020);
   - gilt_redeemed_apf (21-oct).
   Las ventas del APF siguen el calendario oficial de operaciones del BoE. Los vencimientos de gilts del APF siguen el calendario de vencimientos. Van a charts.event_series con su motivo y solo se retienen si pasó un evento programado sin dato (1 día hábil de margen); sin calendario legible, calendar_unknown.
   - Demuestra con el anuncio del BoE (con URL) el programa de QT vigente desde oct-2026: importe y si hay ventas activas.
   - OSF (uso medio por periodo de mantenimiento) = referencia B (ya lo dice la orden base).
   - CTRF: solo se activa en tensión. Demuestra con la fuente si vacío = 0 (zero_if_empty con prueba) o retenla. La bandera CTRF_ACTIVA de la base sigue.
3. deposit_rate y osf_ceiling salen como «proxy»:
   - las reservas se remuneran al Bank Rate: es dato oficial calculado = FRESCA, con su origin;
   - el techo del OSF: confírmalo con el documento del BoE (marco del SMF), con URL.
   Nada de PROXY a la vista (regla 8 del CAD).
4. Panel en español y con marcas: «CALIDAD», «ESTADO», «⌂ MESA» y 2 marcas STALE en gbp/index.html. Aplica el estándar del panel en inglés y del panel limpio.
5. Tensión de financiación sin método común: hoy no hay funding_stress en el config. Aplica el método común (punto 2.2).
   - Medida: SONIA − Bank Rate, media de 5 días, con la SONIA fechada por su día de referencia (reloj del punto 0).
   - Lección del CHF, obligatoria: demuestra con documentos del BoE (con URL) qué instrumento ancla de verdad la SONIA en el marco repo-led:
     - remuneración de las reservas al Bank Rate;
     - STR semanal a Bank Rate con adjudicación plena;
     - ILTR;
     - OSF de depósito y de préstamo, con sus diferenciales actuales.
   - Suelo absoluto de STRESS: con la regla de la mesa («el overnight se aleja por arriba del tipo oficial al menos lo que el suelo real está por debajo»). Propónlo marcado PENDIENTE DE DECISIÓN DE SANDER, con el histórico de SONIA − Bank Rate de la era (mínimo, máximo y cuántos días ≥ 0 y ≥ el suelo propuesto).
   - Medida que vota: la SONIA (media recortada que publica el BoE). Los percentiles 90
[… 168 caracteres de la orden no llegaron en la copia que recibió ENZO; ENZO pide a Sander el texto exacto de este tramo …]
e offsets en pb con su origen. Lado bajo = «FLOOR LEAK», nunca «stress». El gráfico dibuja los dos lados.
   - Era: desde el último cambio de marco del BoE (no cada cambio del Bank Rate). Demuéstralo con la distribución. Si tiene menos de 120 sesiones: ERA_THIN y test sintético.
6. Las tres piezas del Tesoro (nota común de la mesa, 7-dic): la GBP es la moneda donde mejor se ven.
   - Pieza 2, gestión de deuda: «Financiación neta del Tesoro» del DMO, en efectivo, por fecha de liquidación. Ya está en la base. Cuenta como drenaje (decisión de Sander).
   - Pieza 3, QT del BoE dentro del Tesoro: gilt_redeemed_apf, los gilts del APF que vencen y paga el Tesoro. No mueven reservas por sí solos, pero el Tesoro los refinancia con gilts colocados en el mercado. Muéstralo como contexto, sin voto, con su conciliación, igual que en el JPY.
   - Las ventas del APF son drenaje directo del BoE (capa BC), no del Tesoro.
   - Pieza 1, saldo fiscal puro: el residuo semanal del Exchequer menos la financiación neta, si la identidad lo permite. Propón la serie «Fiscal flow ex financing», sin voto y con conciliación a 0 sin explicar. No la implementes sin mi visto bueno.
   - Cupones de gilts = intereses = gasto público (pieza 1), aparte de la financiación neta, como en el CAD.
   - Intereses sobre reservas (métrica 8 de la base: RPWB56A × Bank Rate / 52): marca «estimación, cálculo propio».
7. Calendario:
   - Hoy el MPC del 17-dic sale sin hora. Verifica con el calendario del BoE la fecha y la hora (normalmente 12:00 de Londres = 13:00 WAT) y añade la del acta y la del informe si coinciden.
   - Añade, cada uno desde su calendario oficial:
     - subastas de gilts y de letras del DMO, con su liquidación;
     - operaciones de venta del APF;
     - STR (semanal) e ILTR;
     - Weekly Report;
     - SONIA (con su T+1);
     - ONS PSF.
   - Fechas tentativas marcadas así hasta que la fuente las confirme. Horizonte hasta el final del mes siguiente.
   - Londres = WAT − 1 h en invierno; mismo huso en verano (BST).
8. calendar_unknown y sumas de listas completas: serie por serie, con la fuente.

2 · Lo aprendido (obligatorio, desde el principio)

Las 20 reglas de la t580u (JPY) siguen en vigor tal cual: van adjuntas en ese archivo. Destaco las que más fallaron:

1. Ningún umbral a ojo: origin en todo; lo que no se fije aquí va como PENDIENTE y paras.
2. Un neto, un signo en todo el panel y en el boletín, con test (t578u, t591u).
3. Capas de flujo: votan solo con flujos, nunca con demanda o precio (la cobertura de las subastas es contexto). Si cambia el método de voto, method_tag.
4. El boletín sale del generador común (t591u):
   - el verbo sale de la dirección;
   - «sin dato» solo si no existe;
   - el dato más fresco;
   - formato bn/tn.
5. §3 de tests_t548u_en: los campos de estado calculados por el motor van por patrón como dependientes del dato (t595u).
6. Smoke medido en main después del refresco.
7. Panel limpio y en inglés; «Withheld series» en SYSTEM; una gráfica por métrica con la regla de huecos.

3 · Entrega

Rama nueva desde main y PR sin fusionar, con smoke-panel-check en verde (7 pestañas de GBP con navegador).

Informe:

1. Reloj de SONIA (punto 0).
2. Causa y arreglo del retraso de la capa semanal.
3. Series retiradas, añadidas, de referencia B y de eventos.
4. QT del BoE con su anuncio (URL).
5. Financiación:
   - documento del suelo real;
   - era;
   - suelo propuesto con el histórico (PENDIENTE);
   - cortes de la banda;
   - días de FRICTION y STRESS.
6. Las tres piezas del Tesoro con la conciliación de una semana.
7. zero_if_empty, event_series y calendar_unknown, serie por serie.
8. Calendario del 8-dic al 31-ene con la fuente de cada evento.
9. quality.json de una ejecución real.
10. La tabla de las 4 capas (estado, puntuación, último dato).

Si falta un dato verificable, paras y preguntas. Claude revisa y Sander decide la fusión. La GBP se cierra cuando Claude la compruebe en la web (7 pestañas) y en los 7 JSON de GitHub raw.

Nota de ENZO (8-dic-2026): las 20 reglas de la t580u están en actas/ORDEN_ENZO_JPY_t581u.md (Sander t580u = ENZO t581u).
