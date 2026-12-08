ORDEN ENZO · GBP · t611u · decisiones para cerrar la #52 · 8-dic-2026   (mensaje t618u)

La prueba en seco está bien. Las tres decisiones:

1. CAD: sí, se anota la revisión de Valet del 2-dic (4,45 → 4,70)

Es una revisión de verdad de la fuente oficial, y la regla nueva es común a las 8 monedas. Anotarla es lo honesto. Mi «cero revisiones fuera de la GBP» se refería a no tocar otras monedas, no a esconder un hecho de su fuente.
- Se anota en revisions.json del CAD, con el valor anterior, el nuevo, la fecha y la fuente.
- Se mantiene la marca de anomalía que ya tiene la config del CAD sobre ese valor.
- No cambia ningún valor publicado, ningún voto ni el régimen. Inclúyelo en la prueba antes/después.

2. Movimiento de la curva: 5 sesiones de verdad

Tienes razón. El 32,19 era de hace tres sesiones y me equivoqué yo. Se queda la ventana de 5 sesiones, y hoy sale «STEEP · se aplana −1,9 pb (28,79 frente a 30,64 del 27-nov)».

3. gilt_redeemed_apf: autorizo cambiar los dos tests existentes

Los tests de la t597u y la t598u que exigen «fresh» pasan a exigir el estado de serie de evento, con la fecha del próximo vencimiento oficial (22-jul-2027). En el comentario de cada test pon «cambio autorizado t611u». Es el único cambio permitido en tests existentes.

Cierre de la #52
1. Smoke a 0.
2. Fusiona.
3. Refresca la GBP una vez.
4. Smoke en main.

Pásame los shas y cómo salen en /gbp/ ILTR, la curva y gilt_redeemed_apf.

Después de la #52: respaldo oficial del ILTR (PR aparte)

El fichero de operaciones del BoE sigue roto y no trae la operación de hoy. Como dice el punto 1.1.5:
1. Añade como respaldo la página oficial de resultados de cada operación ILTR del BoE: importe adjudicado, cobertura y vencimiento. Comprueba la fecha y que la página es del BoE.
2. Orden de las fuentes: el fichero, cuando esté completo, es la fuente principal. Si retrocede, rellena con los resultados por operación. Si las dos fuentes tienen el mismo día, se comparan con tolerancia 0 y, si no cuadran, aviso.
3. Recupera las operaciones del 10, 17 y 24-nov, del 1-dic y la de hoy.
4. Cuando ILTR esté al día, el estado held_source_regression desaparece solo.
5. En la serie, la fuente de cada día (boe_xlsx o boe_operation_results).

Smoke, fusión, refresco y smoke en main, como siempre. Pásame la fecha del último dato del ILTR en /gbp/.
