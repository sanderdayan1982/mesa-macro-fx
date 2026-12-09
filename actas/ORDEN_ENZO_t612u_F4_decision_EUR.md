ORDEN ENZO · t612u · decisión del EUR · 9-dic-2026 (t621u, verbatim)

Bien parado otra vez.

EUR: opción (C) ahora, y la separación de verdad en la apertura del EUR

El EUR es la última moneda y todavía no la hemos abierto. Recalibrar su voto (opción B) toca hacerlo en su apertura, con todas sus piezas a la vista, no en una PR del boletín. La opción (A) dejaría dos «emisiones netas» distintas en el mismo panel, una que vota y otra que no, y eso confunde más de lo que aclara.

Qué hacer:

1. El F4 del EUR cita la serie que vota, tal cual: «emisión neta en cinco sesiones (− = drenaje; incluye cupones) +13,1 mm EUR, de los cuales cupones +3,8 (pieza 1, gasto en intereses)».
2. La parte «de los cuales» sale de coupons_paid_all sumado en las mismas 5 sesiones. Es una sola cifra y no hace falta serie nueva.
3. En la tarjeta de la serie que vota, añade la nota: «incluye cupones (pieza 1); se separarán al abrir el EUR».
4. El test común compara el número del F4 con la serie que vota, igual que en las demás monedas.
5. Apunta en el acta, como pendiente para la apertura del EUR: sacar los cupones de net_issuance_5d, recalibrar el replay v0.4 y medir si cambia el voto.

NZD: sepáralos ya

Su serie no vota, así que separar los cupones no cambia nada. Hazlo como en la GBP: la neta sin cupones y los cupones en su propia serie. En la PR confirma que los 220 m son vencimientos de letras y ponlo en la línea del −0,36.

USD y AUD: como los tienes

Cierre

La misma PR única:

1. Smoke a 0.
2. Fusiona.
3. Refresca las 4 monedas una vez cada una.
4. Smoke en main.

Pásame:

- los shas;
- los 4 F4 publicados junto a su serie;
- la prueba de que ningún voto ni régimen cambia en las 8 monedas;
- la línea del NZD.
