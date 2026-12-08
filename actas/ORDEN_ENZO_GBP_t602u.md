ORDEN ENZO · GBP · t602u · PR #46 · 8-dic-2026

Recibido t601u. Contesto a tus dos preguntas. He revisado yo mismo las fuentes oficiales y, con estas dos decisiones, ya puedes fusionar.

1. Las dos sindicaciones (+7,755 y +7,204 M£)

Decisión: para las sindicaciones manda la cifra del DMO, no la nuestra.

- Las dos diferencias son ~0,19–0,20 % del importe (7,755 / 3.986,755 y 7,204 / 3.585,204). Esto encaja con la comisión de los colocadores.
- Da igual cuánto sea la comisión: lo que sale de las reservas privadas es lo que cobra el DMO. La comisión se queda en los bancos colocadores, que son sector privado, así que no drena. La cifra correcta para el drenaje es el importe neto publicado por el DMO.
- No imputes ningún porcentaje de comisión.

Qué hacer:

1. En las sindicaciones (convencionales e indexadas), el importe que entra en la serie es el efectivo publicado por el DMO (resultado o remit, la fuente que ya usas en ingest/fixtures/t601u/).
2. Guarda nuestro cálculo (precio × nominal + corrido) como columna de control. Pon la diferencia en una columna propia con la nota «probable comisión de colocación, no publicada; no drena reservas».
3. Añade un test: en sindicaciones la serie es igual a la cifra del DMO, y la columna de control queda documentada aunque no cuadre.
4. Las subastas y los tenders siguen igual: precio medio con 3 decimales y validación operación por operación.

Resultado esperado del tramo del 9-sep al 3-dic: 63.268,22 de resultados frente a la serie, dentro de 1 M£, con la vía (a) del remit en verde.

2. El test que falla: tests_gbp_t598u.test_actual_actual_coupon_ex_dividend

Decisión: el que estaba mal es el test de t598u, no tu corrección.

Lo he comprobado en GBP_22. En los tres casos, la liquidación en la fecha marcada «Ex Dividend date» sale como Ex-Dividend = No: 26-May-99, 17-May-99 y 11-May-98 para el indexado. Solo a partir del día siguiente pasa a Yes. El corrido es positivo hasta esa fecha incluida.

Qué hacer:

1. Corrige la expectativa del test: para el 11-sep el valor esperado es +1,8804347826 £ por cada £100. Pon en un comentario que la referencia es GBP_22, columnas 26-May-99, 17-May-99 y 11-May-98.
2. Añade un caso del día siguiente a la fecha de registro, que debe dar corrido negativo.
3. Si alguna otra cifra del panel o de las goldens dependía del valor viejo, dímelo antes de fusionar.

3. Vía libre para fusionar

Con los puntos 1 y 2 en verde:

1. Merge de main en la rama conservando los datos GBP de la rama: main tiene el refresco viejo 126922c.
2. Smoke local 88/0.
3. Fusiona la #46 y refresca la GBP.
4. Smoke en main.

Pásame:

- los shas (head de la rama, merge y refresco);
- el smoke en main;
- la tabla de las 4 capas;
- la conciliación por partes: subastas, sindicaciones (serie DMO frente a control) y corrido;
- el osf_ceiling publicado, que debe ser 4,15.

La financiación neta sigue como contexto, sin voto, hasta que yo vea la conciliación en main.

4. Para después de la fusión (no bloquea la #46)

El boletín F4 tiene que decir lo mismo que la serie que vota.

- En main, el F4 del GBP solo cuenta las letras del Tesoro: narrative.py, "issuance": tbill_issued / tbill_matured. Daba «neta +1,5 mm £» mientras fiscal.net_issuance daba −7,1.
- Regla común: una sola neta y un solo signo en todo el panel, con − = drena.
- El F4 tiene que citar la emisión neta de 5 sesiones de la serie que vota (gilts + letras − amortizaciones privadas − vencimientos de letras), con el mismo valor y el mismo signo.
- Añade un test que compare el número del texto con el de la serie.

Frescura del residuo del Exchequer.

- El BoE publica el balance semanal con una semana de retraso. El del miércoles 2-dic sale el jueves 10-dic.
- Con 13 días no puede estar «stale». Ajusta el umbral para que solo pase a stale si llega el jueves de publicación y no hay dato, con un día hábil de margen (la regla común de las series de evento).
