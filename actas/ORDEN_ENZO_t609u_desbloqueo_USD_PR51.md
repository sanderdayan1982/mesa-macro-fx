ORDEN ENZO · t609u · Desbloqueo de la mesa USD (PR #51) · 8-dic-2026  (mensaje t614u)

Bien parado. He comprobado por mi cuenta:

- FRED: cerrado según tu informe.
- TONA: cerrada. En g8-macro-pipeline (03a35e5), data/TONA.csv trae el 7-dic = 1,2270.
- JPY: en main, config/jpy.json tiene regime.dual.v04 = {fiscal: false} desde la t581u, y apply_v04.APPROVED todavía da por activa esa capa fiscal del JPY (cortes 0,6459 / −1,0505). Es la misma desalineación que en el CHF.

1. Sí: saca también el JPY fiscal de la lista de aprobados en la #51

1. En ingest/apply_v04.py, quita la entrada del JPY fiscal con el comentario: «sustituido por t581u (voto fiscal por semanas de liquidación del MoF), 7-dic-2026». No toques config/jpy.json.
2. Confirma con la barrera que el CAD y el AUD, que siguen en la lista, cuadran con sus config/*.json. Si alguno no cuadra, para y dímelo; no lo toques.
3. Dime en una línea por qué el JPY fiscal tiene en config los cortes 0,24 / −0,32, cuando la t584u aprobó ±0,25. ¿Son los percentiles de era alcanzables más cercanos? Solo la explicación, sin cambiar nada.

2. Cierre

1. Smoke local con todos los CHECK a 0, incluida la barrera de activación.
2. Fusiona la #51.
3. Lanza una vez el refresco de la USD.
4. Confirma que mesa_usd y cron_refresh_usd vuelven a CURRENT.
5. Smoke en main.

Pásame:
- los shas;
- el run del refresco de la USD;
- el as_of de la USD;
- el número de CHECK del smoke en main;
- la respuesta del punto 1.3.

No toques otras monedas ni goldens existentes.
