ORDEN ENZO · GBP · t610u · Fallos que vio el especialista (8-dic noche) · 8-dic-2026   (mensaje t615u)

El especialista GBP revisó el panel contra el JSON. He comprobado sus puntos uno por uno en main (d7b6794) y son reales. Van en una sola PR, por prioridad.

1. Frescura (regla de Sander: nada stale, arreglo permanente)

1.1 ILTR ha retrocedido en la fecha. central_bank.derived.iltr_net_daily e iltr_cover:

Commit | Fecha | Valor
126922c y 3759a60 | 2026-12-01 | 4.184
1c7c9ef (refresco de las 19:08Z) | 2026-11-03 | 5.809

Una serie ha vuelto un mes atrás y aun así sale «fresh».
- Dame la causa exacta: qué cambio entre 3759a60 y 1c7c9ef la provocó. ¿La lectura web del Weekly Report de la t604u o la fuente de operaciones?
- Arréglala.
- Añade un test común a las 8 monedas: la fecha de una serie nunca retrocede entre dos refrescos. Si retrocede, la serie se marca como incidencia y no se publica como fresca.

1.2 SONIA en el 4-dic. El BoE publica la SONIA el día hábil siguiente a las 09:00 de Londres. A las 19:08Z ya estaban la del 5-dic y la del 7-dic. Van dos días de retraso.
- Dame la causa y arréglala.
- Comprueba también que sonia_p10/p25/p75/p90 y sonia_volume se ponen al día.

2. Etiquetas que dicen algo falso (honesto e institucional)

2.1 repo_dependence_ratio sale como «STRESS» (0,3683, p100) sin bandera. En el marco del BoE, basado en el repo, un repo alto frente a las reservas es el diseño, no tensión: la tensión la medimos con SONIA frente a Bank Rate y con los saltos de STR e ILTR. Cambia el nivel de esta métrica a contexto, con la etiqueta «HIGH (p100 de 156 semanas) · contexto, no tensión». No vota ni genera bandera. El nombre STRESS queda solo para la regla común de tensión de financiación.

2.2 repo_maturities_next_4w se llama «scheduled drain». Es un vencimiento bruto que se renueva por diseño: los 156,6 mm £ del 10-dic. Cambia la etiqueta a «STR/ILTR/CTRF que vencen en 4 semanas (bruto; se renueva por diseño, no es drenaje)».

2.3 qt_pace = −1.528,8 m £ por semana, igual 6 semanas. Es una media de 26 semanas, con las ventas en pausa y el préstamo del APF fijo. Pon junto a ella el cambio real de la última semana del préstamo del APF (0 el 2-dic) y deja escrito en la etiqueta «media de 26 semanas, no el ritmo actual».

2.4 «10Y−5Y STEEPENING» con el diferencial bajando 4,4 pb el último día. La etiqueta tiene que decir en qué ventana se mide el estado, por ejemplo «empinamiento en 20 sesiones». Si la ventana es de 1 día, el estado está mal calculado: dime cuál es.

3. Series de evento
- gilt_redeemed_apf (22-oct) y el uso del OSF (17-sep): comprueba que salen como series de evento, con la fecha del próximo evento oficial, y no como «fresh». El uso del OSF se publica el tercer miércoles del periodo de mantenimiento siguiente: si ya tocaba una publicación después del 17-sep y no está, es retraso y se arregla como en el punto 1.
- Subastas de gilts del DMO (retenidas por captcha): no se tocan ahora.

4. Cierre
Tests nuevos solo, sin tocar goldens ni otras monedas, salvo el test común del punto 1.1. Después:
1. Smoke a 0.
2. Fusiona.
3. Refresca la GBP una vez.
4. Smoke en main.

Pásame:
- los shas;
- la fecha de ILTR y de SONIA en main después del refresco;
- la causa de los dos retrasos;
- las 4 etiquetas nuevas tal como salen en /gbp/.
