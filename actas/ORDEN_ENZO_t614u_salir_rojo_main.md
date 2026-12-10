ORDEN ENZO · t614u · Orden para salir del rojo de main · 9-dic-2026 (t623u, verbatim)

Buen diagnóstico. El fallo del NZD lo metió la #46 (GBP) y se nos coló porque el smoke corre sobre el dato ya publicado, no sobre un refresco nuevo. Ese es el agujero de fondo y lo tapamos en el punto 4.

Orden de trabajo

1. Primero la PR del NZD, aunque main tenga el rojo del JPY

Excepción autorizada a la regla del smoke a 0, solo para esta PR:

- Se puede fusionar con tests_flows_jpy en rojo, porque ese fallo es anterior y ajeno a esta PR.
- Tiene que ponerse en verde tests_t608u_barrera después del refresco del NZD.
- En el acta, deja escrito que el único rojo aceptado es tests_flows_jpy, con su causa.

Añade en la misma PR: la incidencia de una barrera tiene que guardar todas las líneas de error, no solo la última. El fallo de hoy no se veía por eso.

Después:

1. Fusiona.
2. Refresca el NZD una vez.
3. Smoke en main: solo queda tests_flows_jpy en rojo.
4. Confirma que el NZD publica y que la incidencia de /mesa/ se cierra.

2. JPY: foreign_jgb_flow_weekly desapareció de data/jpy/fiscal.json

Lo quitó el refresco del 9-dic a las 03:33 WAT (885a849ea). Es la serie de la repatriación, la que vota en el JPY por decisión de Sander. Que una serie desaparezca es el mismo caso que la regresión de fuente de la t611u.

Qué necesito:

- La causa exacta: ¿el MoF no publicó, la descarga falló o cambió el formato?
- La regla de la t611u se aplica también a las series que desaparecen: si una serie que existía no llega, se publica el último dato oficial guardado con held_source_regression. Nunca se borra la serie del JSON.
- Si la serie vota, dime cómo queda el voto fiscal del JPY mientras está retenida: ¿regla de evento o voto sin esa entrada? Con la prueba antes y después.
- El arreglo, el test, el refresco del JPY una vez y el smoke en main a 0.

3. Después, la #54 (el F4)

Con main a 0:

1. Fusiona la #54.
2. Refresca USD, EUR, AUD y NZD.
3. Smoke en main.

Pásame lo que pedía la t613u.

4. El agujero de fondo: el smoke solo mira el dato ya publicado

El fallo del NZD (schema de la #46) y el del CAD de ayer (label_es ausente) pasaron el smoke porque se comprobaron sobre el dato viejo. Añade al CI de cada PR una prueba en seco de refresco de las 8 monedas:

- el pipeline completo con los datos guardados (fixtures o la última descarga);
- con las mismas barreras que el refresco real: validate, t548u_en y activation;
- sin publicar nada.

Si una PR rompe el refresco de cualquier moneda, la PR se pone en rojo antes de fusionar.

5. CAD y estado.json (t613u, puntos 2 y 4)

Siguen pendientes. Mira si la causa del CAD es la misma regla de schema de la #46 o una parecida, y arréglalos en este mismo orden de trabajo.

Por cada punto, pásame:

- la causa (con todas las líneas);
- el commit;
- el run;
- el estado final;
- el as_of.
