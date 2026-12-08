ORDEN ENZO · t608u · Cierre de las incidencias del VPS (t607u §2) · 8-dic-2026  (recibida como t613u, 20:48 WAT)

(Se guarda solo el punto 2.2, el de la Mesa Macro FX; 2.1 y 2.3 van en otros repos.)

2.2 mesa_usd y cron_refresh_usd: arreglo en la Mesa Macro FX

Lo he reproducido en main: python -m ingest.tests_v04 --ccy activation termina en KeyError: 'v03_shadow'. La causa es la que dices.

Decisión: lo que manda es config/chf.json. La t569u aplicó las lecturas A+B con cortes fiscales de ±0,25, que es lo que cerramos para el CHF. La entrada de CHF en apply_v04.py (cortes 0,034 / −0,0701) quedó obsoleta.

Qué hacer, en una sola PR de mesa-macro-fx:

1. ingest/apply_v04.py: saca el CHF de la lista de capas v04 aprobadas, con un comentario: «sustituido por t569u (A+B, ±0,25), 7-dic-2026». No toques los valores de config/chf.json.
2. ingest/tests_v04.py, modo activation:
   - la lista de monedas y capas que comprueba sale de la misma fuente que apply_v04.py, para que no puedan volver a desalinearse;
   - si a una fila le falta v03_shadow, el test falla con un mensaje claro (moneda, capa y qué falta), nunca con un KeyError.
   - No cambies ninguna expectativa de otra moneda.
3. Que no vuelva a pasar en silencio. Este fallo tuvo la USD parada desde el 5-dic sin que el smoke de main lo viera, porque daba 94/0.
   - Añade tests_v04 --ccy activation al smoke y a la comprobación del panel de cada PR, para que main se ponga en rojo en el momento.
   - Si una barrera previa falla, el refresco de cualquier moneda tiene que dejar una incidencia visible en /mesa/ (STATUS) con el run y la línea del error. Hoy solo se veía como STALE.
4. El alcance de la barrera de la USD se queda como está: sigue revisando todas las monedas. Con el punto 3, un fallo así se ve en la PR que lo causa y no tres días después.

Después:

1. Smoke a 0.
2. Fusiona.
3. Lanza el refresco de la USD una vez.
4. Confirma que mesa_usd y cron_refresh_usd vuelven a CURRENT.

Pásame los shas, el run del refresco y el as_of de la USD.

---
Nota de ejecución (8-dic-2026): el arreglo de CHF (§2.2.1) deja la barrera `tests_v04 --ccy activation` al descubierto con un segundo desajuste del mismo tipo en JPY:
`config/jpy.json` lleva `regime.dual.v04.fiscal.active = false` (t581u, 7-dic) y `apply_v04.APPROVED` aún lo da por activo. Ese fallo lo tapaba el KeyError de CHF
(CHF se comprueba antes que JPY). No se toca JPY sin decisión de Sander.
