ORDEN ENZO · t612u · F4 con el signo al revés en USD, EUR, AUD y NZD · 8-dic-2026   (mensaje t618u)

Lo he comprobado en main (data/<ccy>/agent.json, línea F4) contra la serie de cada fiscal.json:

Moneda | F4 publicado | Qué es en realidad
AUD | «bruta 4,8, vencimientos 0,0, neta +4,8» | la serie da net_issuance_private_5d = −4,834 (drena)
NZD | «bruta 0,6, vencimientos 0,0, neta +0,6» | emiten más de lo que vence: drena (−0,6)
USD | «bruta 592,7, vencimientos 627,7, neta −35,0» | vence más de lo que se emite: inyecta (+35,0)
EUR | «bruta 14,0, vencimientos 27,1, neta −13,1» | vence más de lo que se emite: inyecta (+13,1)

En las cuatro, el F4 calcula «neta = bruta − vencimientos», que es la convención de la emisión y la contraria a la del panel. JPY, CHF y CAD ya salen bien, y GBP se arregló en la t604u.

Qué hacer, en una sola PR de mesa-macro-fx
1. Aplica a USD, EUR, AUD y NZD la misma regla que a la GBP: el F4 cita el valor de la serie de emisión neta que usa el panel, con − = drena, y lo dice en el texto: «emisión neta al sector privado en cinco sesiones (− = drenaje)». Puede seguir mostrando la bruta y los vencimientos, pero la neta es la de la serie.
2. Si en alguna de las cuatro la serie incluye cupones, sepáralos como en la GBP: los cupones son pieza 1, no gestión de deuda.
3. El test que compara el número del texto con la serie (t604u) pasa a ser común a las 8 monedas.
4. AUD: su boletín dice además «emisión neta en 5 sesiones: sin dato» cuando fiscal.json la trae (−4,834). Corrígelo con el mismo test.
5. No cambia ningún voto. Pásame la prueba de que regímenes y capas de las 8 monedas quedan idénticos antes y después.

Cierre
1. Smoke a 0.
2. Fusiona.
3. Refresca las 4 monedas, una vez cada una.
4. Smoke en main.

Pásame:
- los shas;
- el F4 publicado de las 4 monedas junto al valor de su serie;
- la prueba de que no cambia ningún voto.

No toques goldens de otras monedas fuera del boletín, ni los clones del VPS.
