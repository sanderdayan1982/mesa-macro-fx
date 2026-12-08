ORDEN ENZO · GBP · t611u · Decisiones de la t610u · 8-dic-2026   (mensaje t616u)

Bien parado y bien investigado. Las tres decisiones, más dos correcciones a mi orden anterior.

1.1 ILTR: si el fichero oficial retrocede, no se borra nada

El BoE ha vuelto a publicar el fichero de operaciones hasta el 3-nov. Las operaciones del 10, 17 y 24-nov y del 1-dic ocurrieron, y ya las teníamos guardadas del dato oficial. Una nueva publicación que «pierde» filas no es una revisión de valores, es una regresión de la fuente.

Regla, común a las 8 monedas:
1. Si la nueva descarga termina antes que lo ya guardado, o tiene menos filas en el tramo común, no se publica la descarga. Se publica el último dato oficial guardado en history/ (ILTR: 1-dic = 4.184) con el estado held_source_regression. El panel muestra «fuente retrocedió (BoE re-publicó hasta el 3-nov) · se mantiene el último dato oficial del 1-dic». Nunca sale como «fresh».
2. Se abre una incidencia visible en /mesa/ (STATUS), con la fuente, las filas antes y después, y las fechas.
3. Si la nueva descarga cambia valores de días que ya teníamos, sin perder filas, es una revisión de verdad: se acepta y se anota en revisions.json.
4. En cada refresco se vuelve a probar la fuente. En cuanto traiga de nuevo el tramo completo, o un dato nuevo, se vuelve al estado normal sin tocar nada a mano.
5. Si cuando toque la próxima operación ILTR la fuente sigue rota, dímelo. Buscaremos el resultado oficial por operación como respaldo.
6. Tests:
   - el caso de hoy (468 → 464 filas): se mantiene el 1-dic;
   - un caso de revisión de valores: se acepta;
   - la vuelta a la normalidad cuando la fuente se recupera.

Esto sustituye al test común de la t610u §1.1 («la fecha nunca retrocede»): misma idea, pero con estas reglas.

1.2 SONIA: tienes razón, no hay retraso

Me equivoqué yo, y también el especialista. La publicación de las 09:00 es solo para licenciatarios de pago, y la fuente gratuita va un día hábil después. Con coste cero, el 4-dic es el último dato disponible hoy y el 7-dic entra mañana.

Qué hacer:
- Calendario del panel: la SONIA del día D aparece en la fuente gratuita a las 10:00 de Londres del segundo día hábil después de D. Corrige la entrada que listaba la publicación del 8-dic, que fue lo que confundió al especialista, y ajusta la frescura a esa regla.
- En la tarjeta de SONIA: «fuente gratuita: D+2 días hábiles (la publicación de D+1 es de pago)».

2.4 «10Y−5Y STEEPENING»: la etiqueta está mal

Si el estado sale solo del nivel (≥ 25 pb), no es «STEEPENING», que significa que se está empinando, sino una curva empinada.
- El estado por nivel: cámbialo a términos de nivel: STEEP (≥ 25 pb), NORMAL, FLAT, INVERTED, con los mismos umbrales que hoy.
- El movimiento, aparte: añade el cambio del diferencial en 5 sesiones, con el texto «se empina» o «se aplana» y su valor en pb. Hoy: 28,79 pb, frente a 32,19 cinco sesiones antes, sería «se aplana −3,4 pb».

No vota: es descriptivo.

2.1 y 2.2: adelante, con dos precisiones
- 2.1: la bandera REPO_DEPENDENCE_STRESS desaparece con el nivel. Si quieres conservar la información, ponla como bandera de contexto REPO_DEPENDENCE_HIGH, sin efecto en el régimen. Dame la prueba de que el voto, el régimen y el resto de banderas quedan idénticos antes y después.
- 2.2: tienes razón, mi cifra estaba mal: −171.993 M£ es la suma de STR, ILTR y CTRF, y los 156,6 mm £ del 10-dic son solo la STR. La etiqueta queda como pedí, con el total bruto de las tres.

2.3 y 3: como dije
- qt_pace: con el cambio real de la última semana al lado.
- gilt_redeemed_apf: pasa a serie de evento, con la fecha del próximo vencimiento del APF.
- El OSF ya está bien.

Cierre

Una sola PR:
1. Smoke a 0.
2. Fusiona.
3. Refresca la GBP una vez.
4. Smoke en main.

Pásame:
- los shas;
- cómo sale ILTR en /gbp/;
- las etiquetas nuevas, tal como salen;
- la prueba del 2.1 (antes y después).
