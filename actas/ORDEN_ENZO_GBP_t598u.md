ORDEN ENZO — GBP t598u — decisiones de Sander sobre la PR #46 (8-dic-2026)

He revisado la PR #46 (head 2b74126): config/gbp.json (t597u.funding y operating_framework), el acta y quality.json.

1. Umbrales: todos aprobados

La geometría cuadra con el JPY: las reservas se remuneran al tipo oficial (Bank Rate), así que el suelo real está a 0 pb y la SONIA se queda unos 2 pb por debajo. En la era hay 0 días ≥ 0.

Constante | Decisión | Origen
Era | desde el 8-dic-2025 (diferencial del OSF de ±25 a ±15 pb), 251 sesiones | Market Notice del BoE, 8-dic-2025
Suelo de STRESS | +0 pb, con la SONIA publicada (no los percentiles) | Reservas remuneradas al Bank Rate («Our tools»)
WATCH alto | −0,995 pb | Mitad del camino entre la mediana (−1,99) y 0
FLOOR LEAK WATCH | < −2,69 pb, constante fija | Mínimo de la era a fecha de la decisión; se revisa solo con una orden
FLOOR LEAK | ≤ −3,98 pb | 2 × la mediana
Salto semanal del STR | £8,31 bn | p97 de las variaciones semanales de la era
Salto semanal del ILTR | £3,65 bn | p97 de las variaciones semanales de la era

- Los saltos del STR y del ILTR se calculan sin mirar adelante (cada semana, con los datos anteriores de la era). Se fijan como constantes con su origen y se revisan con una orden.
- origin de todo: «Decisión de Sander del 8-dic-2026 (t598u)».
- Los cortes de band_position se derivan de los offsets, con el techo del OSF a +15 pb.
- Tests de fronteras y recuento de control en la era (esperado: 0 en todos).

2. Financiación neta del Tesoro: método autorizado

No uses el precio limpio como efectivo (bien hecho). Pero el efectivo de una subasta se puede calcular de forma exacta con datos oficiales:

efectivo = nominal × (precio limpio + interés corrido) / 100

- El interés corrido sale del cupón y de las fechas de pago de cada gilt (D1A o la ficha del gilt en el DMO) con la convención de los gilts (actual/actual, desde el último cupón hasta la fecha de liquidación). Para los gilts en periodo ex-dividendo, el corrido es negativo.
- Gilts indexados: precio × index ratio de la fecha de liquidación. Si no puedes leer el ratio de una fuente sin captcha, ese gilt se retiene; no lo estimes.
- Letras: ya tienes el efectivo con AVERAGE_PRICE_GBP (D2.2D).
- Control: concilia cada semana con el Weekly Report (identidad de la semana fija). Mientras no cierre dentro del redondeo en 4 semanas seguidas, la serie se publica como «Net Treasury financing (approximation: clean + accrued)», sin voto, y me traes la conciliación. Cuando cierre, te digo si vota.
- Si en algún gilt faltan las fechas de cupón, ese día se retiene.

«Fiscal flow ex financing» (pieza 1): depende de la financiación neta. Queda para cuando esa serie esté conciliada. Hasta entonces, no se publica.

3. Series retenidas

1. gilt_redeemed_apf: está mal planteada como serie con publicación «esperada el 22-oct». Es una serie de eventos: solo hay dato cuando vence un gilt que tiene el APF.
   - Usa el calendario de vencimientos de la tabla del APF (con URL) en charts.event_series.
   - Solo se retiene si pasó un vencimiento de la cartera del APF sin dato (1 día hábil de margen).
2. bond_5y y price_transmission: el rendimiento a 5 años de IADB es diario (T+1). Dime a qué hora publica el BoE y a qué hora corre el refresco.
   - Si el refresco corre antes de que el BoE publique, la serie no está retrasada: ajusta el calendario o el horario del refresco.
   - Test: con el horario real, la serie no entra en retenidas en un día normal.
3. Marcadores sin fuente (bond_2y, bond_30y, gilt_gc_repo y gc_minus_policy_bps):
   - salen del config;
   - en el acta, una línea: «sin fuente oficial gratuita».
   - No van a retenidas: una serie retenida es una serie que tiene fuente y llega tarde.
4. Cobertura y cola de las subastas del DMO: la fuente existe, pero está bloqueada por captcha.
   - Va a retenidas, con esa causa, para que los bots lo sepan.
   - Es contexto: no vota (las capas de flujo no votan con demanda).

4. tests_v04 --ccy gbp

Ya fallaba en main porque falta fixtures/gbp/boe_str_by_operation.csv. Arréglalo en esta PR:

- regenera el fixture desde el XLSX oficial del STR por operación (URL en el config);
- el test pasa;
- no cambia ninguna golden.

5. Capas sin dato

Con todo esto, la capa fiscal y la banca no deben seguir en NO NEW DATA en un día normal. En el informe siguiente incluye:

- la tabla de las 4 capas tras los cambios;
- qué serie vota en cada una.

PR #46 sin merge. Smoke-panel-check en verde. La reviso yo antes.
