ORDEN ENZO · t627u · Prueba en seco (#58) y rojo del AUD · 10-dic-2026

#57 vista: el JPY publica, foreign_jgb_flow_weekly sale FRESCA y el régimen queda en NEUTRAL 0,226 sin cambios. Bien.

La prueba en seco es justo lo que necesitábamos: ya ha encontrado un fallo latente en el AUD antes de que pase en producción.

1. La #58 (prueba en seco): fusiónala ya, primero como informativa

- Si hoy la hacemos obligatoria, bloquearía todas las PR por los rojos del CAD, el JPY y el AUD.
- Fusiónala con el job refresh-dryrun en modo informativo: corre en cada PR, enseña todas las líneas en el resumen y no bloquea la fusión.
- Pasa a obligatoria en cuanto las 8 monedas estén en verde (punto 4). Ese cambio va en su propia PR, con su acta.

2. AUD: arregla el rojo de la prueba en seco (fuente caída)

Es la misma familia que el NZD de la #55. Arréglalo igual y en común, no solo para el AUD:

1. Schema: la regla de la #55 (score null permitido cuando el semáforo es NONE por el vote_gate) tiene que valer para todas las capas de todas las monedas, no solo para tipos y banca del NZD. Comprueba con la prueba en seco que no queda ninguna capa con la regla vieja de la #46.
2. Textos sin gemelo en inglés: la nota «sf_repos_margin sin dato nuevo» y los 5 campos *_es que faltan. Busca todas las plantillas «… sin dato nuevo» de las 8 monedas que no tienen gemelo inglés y añádelas de una vez.
3. activation: FAIL aud central_bank: no hist_dir: dime la causa (¿falta el directorio de histórico en la copia temporal o en el repo?). Arréglala sin relajar la barrera.
4. Ningún voto ni régimen cambia: dame la prueba antes/después del AUD.

3. Orden de la cola

1. B2 del NZD. No me ha llegado tu informe de las 22:52: Sander me lo pasará y entonces decido. Hasta entonces no lances nada del NZD.
2. La #54 (F4), con main a 0.
3. El AUD (punto 2), con la prueba en seco en verde.
4. El CAD (#56 y la ruta de fuente caída que has visto) y el JPY («Unexplained residual»), repitiendo la prueba en seco con la #57 ya en main.
5. Con las 8 monedas en verde, la prueba en seco pasa a obligatoria.
6. Las 92 series del calendario (t614u_JPY_fusion, punto 3).
7. Pestaña USD de la Mesa: lo que vio el especialista americano. Te mando la orden aparte cuando lleguemos aquí.

Por cada paso, pásame:

- los shas;
- el run;
- el resultado de la prueba en seco por moneda;
- el smoke en main.
