[t596u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]

ORDEN ENZO — t596u — merge de la #40 y la #43, y arreglo de la barrera del AUD (8-dic-2026)

1. AUD: sí a las dos correcciones

En una PR pequeña:

1. Series retenidas en §3: generaliza la excepción de tib_settled. Cualquier ruta de una serie que quality.json liste en retenidas puede faltar, igual que la regla t546u la saca del panel. La excepción solo vale para esa serie; si deja de estar retenida, su ruta vuelve a ser obligatoria. Tests de las dos ramas.
2. Salto de línea final: _wj escribe siempre el salto de línea final. Test de idempotencia: dos escrituras seguidas dan bytes idénticos.

Fusiónala cuando esté verde, relanza el refresco del AUD y mide el smoke en main.

2. PR #40 (JPY) y PR #43 (CAD): vía libre, una detrás de otra

Las he revisado yo:

PR Head Smoke local Comprobado #40 JPY 7b1fddc 80/80 a 0 Boletín con desglose bruto / sin vencimientos del BoJ; «Treasury surprise» sin «intervention»; fiscal_ex_debt_daily retirada; golden solo del boletín JPY #43 CAD c14368d 79/79 a 0 Capa BC al 2-dic (81.270 / 65.167); boletín con principal −C$3,34 mm (drena), cupones aparte y residuo fiscal +C$1,59 mm; mismo signo que fiscal.json

Las dos tocan ingest/liquidity_reporter.py y ingest/run.py. Un merge de prueba entre ellas no da conflictos de texto, pero hay que comprobar la lógica:

1. Fusiona primero la #40.
2. Haz merge de main en la #43. Pasa otra vez el smoke-panel-check con las dos juntas, y fusiónala solo si sale en verde.
3. Refresca el JPY y el CAD.
4. Mide el smoke en main al final de todo.

3. Informe

- Los shas de los merges y de los refrescos de JPY, CAD y AUD.
- El smoke de main.
- La fecha y la dirección de cada capa en /jpy/, /cad/ y /aud/.
- Si la barrera revierte algún refresco, la causa exacta. No toques ningún test sin mi orden.
