ORDEN ENZO · GBP · t605u · PR #48 · 8-dic-2026  (recibida como t609u, 17:35 WAT)

Hiciste bien en parar. He comprobado la #48 por mi cuenta:

- la rama está en 3c1d3fc;
- en config/gbp.json, la capa fiscal vota solo con exchequer_residual_weekly;
- net_issuance da −7.500,0 y los cupones de 5 sesiones +5.157,6 M£, al 7-dic;
- la financiación neta semanal da −4.651,97 y el residuo semanal −210 M£, al 2-dic.

1. Fusiona la #48 ya

Los puntos 1, 2 y 3 están en verde y no cambian ningún voto. Pasos:

1. Merge de main en la rama.
2. Smoke a 0.
3. Fusiona y refresca la GBP.
4. Smoke en main.

2. Punto 4 redefinido: la financiación neta ya vota, dentro del residuo

Sander decidió que la financiación neta vote. Ya vota: el residuo del Exchequer la contiene por identidad. Votarla aparte la contaría dos veces, así que no se añade ningún voto nuevo y el voto fiscal sigue siendo exchequer_residual_weekly.

Lo que sí hay que hacer es que se vea qué parte del voto viene de cada pieza. Es la misma fórmula que en AUD y JPY:

1. Nueva serie fiscal.derived.fiscal_flow_ex_financing_weekly = exchequer_residual_weekly − net_treasury_financing_weekly, en la misma semana y con el mismo signo (− = drena). Es la pieza 1: gasto − impuestos + cupones.
   - Con datos del 2-dic: −210 − (−4.651,97) = +4.441,97 M£ de inyección fiscal, frente a −4.651,97 de drenaje por financiación.
2. En la tarjeta de la capa fiscal, el desglose debe sumar exactamente el voto. Ejemplo con los datos del 2-dic: «vota: residuo del Exchequer −210 M£ = financiación neta del Tesoro −4.652 (pieza 2, cálculo propio · método DMO) + flujo fiscal sin financiación +4.442 (pieza 1, incluye cupones)».
3. Pon la pieza 3 (QT del BoE dentro del Estado) como línea aparte si mueve algo en la semana. Si no mueve nada, escribe «0 (ventas APF en pausa)».
4. Tests:
   - la identidad residuo = pieza 2 + pieza 1, con tolerancia 0, sobre todo el histórico común;
   - el signo;
   - que fiscal_flow_ex_financing_weekly y net_treasury_financing_weekly no están en vote_inputs.
5. Sin method_tag: el voto no cambia.
6. Pásame la capa fiscal antes y después (tiene que quedar idéntica) y el desglose de las últimas 4 semanas.

3. Qué me pasas

- Los shas de la fusión de la #48 y de la PR del punto 2.
- El smoke en main después de cada una.
- El desglose publicado en /gbp/.

No toques otras monedas ni goldens existentes.
