[t585u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — JPY t584u — decisiones de Sander sobre las constantes pendientes de la PR #39 (7-dic-2026)

Respuesta a tu informe de las 20:55. Aplica esto en la misma PR #39, sin fusionar. Todo lo que se decide aquí lleva su origin con «Decisión de Sander del 7-dic-2026 (t584u)».

1. Banda de la TONA — aprobado, con un matiz

Constante Decisión Origen WATCH alto −1,15 pb, aprobado Mitad del camino entre la mediana de la era (−2,3) y el suelo (0). Máximo de la era −1,4: 0 días. FLOOR LEAK WATCH < −2,6 pb, aprobado como constante fija Mínimo de la era a fecha de la decisión. No se recalcula solo aunque la era crezca; se revisa con una orden. FLOOR LEAK ≤ −4,6 pb, aprobado 2 × el diferencial normal (−2,3).

- En band_position, convierte cada corte con su offset y la banda del CDF al tipo básico (25 pb). No teclees ningún corte.
- Test de fronteras y recuento de control en la era (esperado: 0 en todos).

2. Banda neutral de la capa de cartera — cambiar

La orden base pedía los últimos 3 años de la suma de 4 semanas, no todo el histórico.

- 1.143 semanas mezclan regímenes de 2004 a 2026 que no tienen nada que ver con el de ahora, igual que no mezclamos eras en los tipos.
- p30/p70 tampoco es la regla de las capas de flujo de la mesa.

Decisión:

- Serie que vota: suma de 4 semanas de la repatriación (venta neta de valores extranjeros por residentes, signo de la mesa: + = entran yenes).
- Banda neutral: p20/p80 de las últimas 156 semanas, calculada en cada fecha solo con datos anteriores (sin mirar adelante). Ventana móvil.
- Fuera de la banda: arriba = entra yen; abajo = sale yen.
- En el informe:
  - p20 y p80 de hoy, con su unidad (100 millones de yenes, como el MoF, o miles de millones, pero dilo);
  - el estado de la capa con la última semana publicada (22–28-nov);
  - cuántas semanas de las últimas 156 quedan fuera de la banda (esperado: un 40 %).
- Recuerda el signo del MoF (nota de 2013): en su tabla, compra neta = + y venta neta = −. Test de signo con una semana del comunicado del 3-dic.

3. Corte del score fiscal 0,5 — rechazado

Sin origen no entra. Usa el mismo corte de capa que el resto de monedas (el de la mesa, el que en el CHF hizo que 0,272 marcara INYECCIÓN). Pon en el origin el valor y de dónde sale.

Si el JPY necesita algo distinto, propónlo con el histórico de la era (cuántos días cambia el estado con cada corte), marcado PENDIENTE.

4. Lo que no rellenaste por falta de fuente — de acuerdo, con estas pistas

Lo que no tenga fuente primaria se retiene (no vota, va en «Withheld series» de SYSTEM). Antes de darlo por perdido, comprueba estas fuentes del BoJ:

- Billetes sin monedas: en la base monetaria del BoJ, «Banknotes in circulation» ya va sin monedas; las monedas van en una línea aparte. En las cuentas del BoJ cada 10 días, la partida «Banknotes» del pasivo son solo billetes.
- Fases de ETF y J-REIT por transacciones:
  - el saldo de ETF de las cuentas del BoJ cada 10 días (a valor contable) da la venta por diferencia;
  - la referencia del ritmo es JPY_08b: unos 330.000 millones al año hasta dic-2026 y unos 860.000 millones desde ene-2027, a valor contable.
  - Si con eso no se puede, se retiene.
- Fechas de publicación para el voto B: usa el calendario de publicaciones estadísticas del BoJ y el del MoF. Lo que no tenga calendario legible: calendar_unknown.
- Conciliaciones de JGB y préstamos: si no cuadran con fuente primaria, se dejan fuera del voto, con la nota del descuadre en el acta. No se imputan.

Entrega

1. Commit en la PR #39, smoke-panel-check en verde y smoke local a 0.
2. Informe de 13 puntos completo, con lo de esta orden.
3. No fusiones. Esta vez la reviso yo antes del merge, porque es la primera moneda con 5 capas y pesos nuevos.
