ORDEN ENZO · GBP · t602u · PR #46 · 8-dic-2026

Recibido t601u. Contesto a tus dos preguntas. He revisado yo mismo las fuentes oficiales y, con estas dos decisiones, ya puedes fusionar.

1. Las dos sindicaciones (+7,755 y +7,204 M£)

Decisión de Sander (regla permanente, válida para todas las monedas): cuando nuestro cálculo llega antes que la cifra oficial y el margen de error es diminuto, la serie usa siempre nuestro cálculo. La cifra oficial queda como control.

- Las dos diferencias son de ~0,19–0,20 % del importe (7,755 sobre 3.986,755 y 7,204 sobre 3.585,204). Eso cuenta como margen diminuto.
- Lo más probable es que sea la comisión de los colocadores. Por eso el error es sistemático: nuestro cálculo da un drenaje un ~0,2 % mayor en cada sindicación. No imputes ningún porcentaje de comisión: solo se documenta.

Qué hacer:

1. Todas las operaciones (subastas, tenders y sindicaciones, convencionales e indexadas) entran en la serie con nuestro cálculo: precio × nominal + corrido, con el coeficiente de indexación en los indexados y el precio medio con 3 decimales en las subastas.
2. Guarda la cifra del DMO como columna de control en cuanto se publique, con la diferencia en una columna propia. En las sindicaciones, la nota es «probable comisión de colocación, no publicada».
3. Define «diminuto» en la configuración, no en el código:
   - subastas y tenders: |nuestro − DMO| ≤ 1 M£ por operación;
   - sindicaciones: |nuestro − DMO| ≤ 0,25 % del importe.
4. Si una operación supera su tolerancia, la serie sigue con nuestro cálculo, pero salta un aviso GBP_FINANCING_CONTROL_BREACH con la operación y la diferencia, y me lo reportas.
5. Añade tests: las 22 operaciones dentro de 1 M£, y las 2 sindicaciones dentro del 0,25 %, con su diferencia documentada.
6. Transparencia en el panel (honesto e institucional):
   - toda cifra calculada por nosotros lleva la etiqueta «cálculo propio · método DMO (GBP_21)», y la fórmula está enlazada en el glosario;
   - en cuanto el DMO publica su cifra, la ficha muestra al lado «control oficial» con la diferencia, también cuando la diferencia es 0;
   - nunca se presenta nuestro cálculo como dato oficial, ni se oculta una diferencia;
   - la comisión de las sindicaciones aparece como «diferencia sistemática ~0,2 %, probable comisión de colocación (no publicada)».

Resultado esperado del tramo del 9-sep al 3-dic: la serie da 63.283,16. Frente a los resultados (63.268,22) queda una diferencia de +14,94, explicada entera por las dos sindicaciones, que están dentro de su tolerancia. La vía (a) del remit sigue en verde.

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
