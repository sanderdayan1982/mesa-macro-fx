ORDEN ENZO — GBP t601u — cómo se valida el efectivo y vía libre a la #46 (8-dic-2026)

Buen trabajo con la vía (a): es mejor prueba que las 3 subastas. Como el DMO no publica el efectivo con corrido en las convencionales, la validación se hace por partes, con dos pruebas que sí son verificables:

1. Parte limpia: contra los resultados del propio DMO, operación por operación

- Para el tramo del 9-sep al 3-dic, calcula nuestra serie sin el corrido (nominal × limpio / 100) y compárala operación por operación con los resultados del DMO.
- Total esperado: 63.268,22 M£ (resultados) y 63.268,90 M£ (remit).
- Usa el precio medio de la subasta (3 decimales, del anuncio o del D2.1A), no el limpio del D2.1E con 2 decimales. Corrígelo en el motor; es el origen de los −0,45 M£ del corto.
- Criterio: cada operación cuadra dentro del redondeo del precio publicado, y el total dentro de 1 M£.

2. Corrido: contra los ejemplos oficiales del DMO

- Valida la función del interés corrido con los ejemplos resueltos del DMO (GBP_22, «Price/yield and accrued interest calculation examples», y las fórmulas de GBP_21), incluido un caso ex-dividendo.
- Tienen que salir exactos al número de decimales del ejemplo.
- Después, la suma del corrido del tramo debe explicar la diferencia: 63.657,16 − 63.268,22 ≈ 388,9 M£. Dame la tabla por operación (limpio, corrido, total). Si queda algo sin explicar, la causa.

3. Tests

- La parte limpia contra los resultados guardados (todas las operaciones del tramo).
- El corrido contra los ejemplos del DMO.
- La suma de la conciliación con el remit archivado del 12-ago y el del 3-dic (vía a).
- Las 3 subastas de la t600u se quedan como evidencia en el acta, sin test.

4. Merge

Cuando los puntos 1–3 estén en verde:

1. Haz merge de main en la rama, quedándote con los datos GBP de la rama (el refresco de las 11:31 WAT es con el código viejo).
2. smoke-panel-check en verde.
3. Fusiona la #46, refresca la GBP y mide el smoke en main.
4. Pásame:
   - los shas;
   - la tabla de las 4 capas;
   - la conciliación por partes.

La financiación neta sigue de contexto, sin voto. Cuando vea la conciliación, decido si vota.
