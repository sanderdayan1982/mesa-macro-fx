ORDEN ENZO · t574u · CHF · 7-dic-2026 · PR #36: falta subir las copias congeladas; umbrales de fase aprobados

(Orden de Sander, transcrita literalmente.)

Verificado por Claude en t569u-chf-proxies (995c8fd)

- mm_operations_supplied_month = 0 (31-oct-2026), FRESCA; retenidas vacía; calidad 98.
- Fase STEADY sacada de transacciones, con origin (snbfxtr, snbbipo ES + VRGSF, gmges CP, avisos del SNB).
- El F6 en español del CHF dice «(NORMAL)». Desde la base ca864ec, ningún archivo de data/ ni de history/ de otras monedas cambia.
- Constantes: suelo de STRESS +12,5 pb, CRISIS con el SARON en el tipo especial durante 3 sesiones, y calendario iCal del SNB. Aprobadas tal como las aplicaste.

1. Fallo: smoke = 70 CHECK, con tests_t548u_identity a 1

Claude ha medido en la rama, con navegador obligatorio y Python 3.13: el test da 5 FALLOS, en chf, eur, gbp, nzd y usd/agent.build.json, todos por «(SAFE)» → «(NORMAL)» en el F6 en español.

golden_main_py311.json.gz y golden_main_py313.json.gz son idénticos a los de main en la rama: el informe dice que cambian, pero no están subidos.

Arreglo:

1. Regenera y sube las dos copias congeladas. Dentro de cada una cambian solo esas 5 salidas y solo por esa palabra (con su narrative y su hash). Las otras 37 quedan idénticas.
2. Comentario en el test: «copia actualizada en t572u por orden de Sander: SAFE → NORMAL en el F6 en español».
3. En el PR, el diff de las 5 salidas.

2. Umbrales de «relevante» y «estable» de la fase: APROBADOS por Claude (t519u)

- Mediana histórica de los valores absolutos: 5.058 millones por trimestre en snbfxtr y 9.668 millones al mes en ES + VRGSF.
- Salen de la distribución, no a ojo, y con su origin. No se marcan como pendientes.
- En el origin, añade el periodo de la mediana (desde qué fecha) y el n.

3. Antes de fusionar

- Main ha avanzado con refrescos después de ca864ec: incorpora main en la rama y regenera data/chf si hay conflicto. Nunca a mano.
- Smoke local a 0 en todos los CHECK y smoke-panel-check verde (7 pestañas de CAD, AUD, NZD y CHF).
- No fusiones: me pasas el PR con el hash nuevo. Claude lo comprueba y Sander da la orden de fusión.

4. Las sumas de listas completas en las otras monedas

Lo apuntado en tu informe (CAD, AUD, NZD, GBP, JPY y EUR) se revisa moneda a moneda, en su turno, con su prueba de que la lista cubre el periodo. En este PR no se toca.
