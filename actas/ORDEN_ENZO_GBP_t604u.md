ORDEN ENZO · GBP · t604u · 8-dic-2026 (mensaje t606u, 14:23 WAT)

He comprobado la #47 en main por mi cuenta y la doy por buena:

- 1f15aa0, con el smoke a 91/0;
- F4 «£−2.3 bn (2026-12-07)», igual que la serie;
- capa semanal del 2-dic, fresca;
- /gbp/ en vivo con 7 pestañas limpias.

La explicación del retraso del 25-nov es buena. Quedan estos cuatro puntos, en una sola PR.

1. Los cupones salen de la emisión neta

Según la Nota Común de las tres piezas, los cupones son pieza 1: gasto del Estado en intereses, que inyecta. No son gestión de deuda (pieza 2). Hoy fiscal.derived.net_issuance suma «+ private coupons», así que mezcla las dos piezas.

Qué hacer:

1. net_issuance = − gilts emitidos − letras emitidas + amortizaciones privadas de gilts + vencimientos de letras. Sin cupones.
2. Los cupones al sector privado van en su propia serie, «Cupones de gilts al sector privado (pieza 1, gasto en intereses; + = inyección)», con el mismo signo de siempre (+ = inyecta).
3. En el F4, la emisión neta sin cupones. Si hay cupones en la ventana, se citan aparte en el mismo F4, nunca sumados.
4. Pon un method_tag nuevo en net_issuance, porque cambia su método de voto.
5. Antes de fusionar, pásame la puntuación y el estado de la capa fiscal antes y después del cambio, con datos de hoy. Si cambia el estado de la capa, para y dímelo. Si solo cambia la puntuación sin cambiar el estado, sigue.
6. Comprueba que los cupones no se cuentan dos veces. El residuo del Exchequer, exchequer_residual_weekly, ya los incluye por identidad; dime cómo queda.

2. Weekly Report: la fuente rápida primero

Regla de Sander: métricas rápidas, honestas e institucionales. La web del BoE publica el Weekly Report el jueves y el IADB va con días de retraso. Por eso:

1. Fuente principal: la página oficial del Weekly Report del BoE, bankofengland.co.uk/weekly-report/<año>/<d-mes-año>, leída el día de publicación. De ahí salen reservas, billetes, STR, ILTR, TFSME, bonos en libras y préstamo al APF.
2. Control: el IADB. Cuando llegue, compara serie por serie. Tolerancia 0 M£, porque son el mismo dato oficial. Si hay diferencia, aviso GBP_WEEKLY_CONTROL_BREACH.
3. En el panel: la etiqueta «fuente: BoE Weekly Report (web)» y la columna «control IADB», igual que con el DMO.
4. Programa el refresco del jueves por la tarde, después de las 15:00 de Londres.
5. Añade tests: la edición del 2-dic leída desde la web (las cifras están en el fixture) frente al IADB.

3. Captcha del DMO

Sí: borra del árbol también dmo_d1a_rejected_0.txt y dmo_d1c_rejected_0.txt, sin reescribir el historial.

4. Fusión

Con los puntos 1 a 3 en verde y sin cambio de estado en el punto 1.5:

1. Fusiona.
2. Refresca la GBP.
3. Smoke en main.

Pásame:

- los shas;
- el F4 publicado;
- la nueva serie de cupones;
- la capa fiscal antes y después;
- la fecha de la capa semanal y su fuente.

La financiación neta sigue como contexto, sin voto, hasta que Sander decida.
