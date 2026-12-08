ORDEN ENZO · GBP · t604u (v2: añade el punto 4, la financiación neta vota) · 8-dic-2026 (mensaje t607u, 14:24 WAT; t608u: «la ultima es la buena», sustituye a la v1 de t606u)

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

4. La financiación neta del Tesoro pasa a votar (decisión de Sander, 8-dic)

1. net_treasury_financing (cálculo propio con el método DMO, limpio + corrido, con el control DMO conciliado) sustituye a net_issuance en el hueco de la pieza 2 donde hoy vota. No se suma: la emisión neta nominal pasa a ser solo contexto.
2. Tiene que ir sin cupones, igual que en el punto 1. Si hoy los lleva, quítaselos.
3. Ventana y frecuencia: en diaria, la suma de 5 sesiones, igual que la emisión neta a la que sustituye. Signo: − = drena.
4. Las sindicaciones entran con nuestro cálculo, como ya está aprobado.
5. Pon un method_tag nuevo en la capa fiscal (cambia el voto) y aplica la regla de era a esa capa.
6. Sin doble conteo: si la capa fiscal vota también con exchequer_residual_weekly, demuéstrame con la identidad que el residuo no incluye ya la financiación neta. Si la incluye, para y dímelo antes de tocar nada.
7. Tests: el signo; que la serie que vota es exactamente la conciliada; que la emisión neta nominal no vota.
8. Pásame la capa fiscal (estado y puntuación) en tres versiones, con datos de hoy: (a) antes de todo, (b) solo con los cupones fuera y (c) con la financiación neta votando. Esta vez un cambio de estado no te para, porque Sander lo ha aprobado; repórtalo.
9. En el panel, la tarjeta de la capa fiscal dice qué serie vota: «vota: financiación neta del Tesoro (cálculo propio · método DMO)».

5. Fusión

Con los puntos 1 a 4 en verde (el punto 1.5 sigue: si cambia el estado solo por quitar los cupones, para):

1. Fusiona.
2. Refresca la GBP.
3. Smoke en main.

Pásame:

- los shas;
- el F4 publicado;
- la nueva serie de cupones;
- la capa fiscal antes y después;
- la fecha de la capa semanal y su fuente.

Pásame también las tres versiones de la capa fiscal del punto 4.8.
