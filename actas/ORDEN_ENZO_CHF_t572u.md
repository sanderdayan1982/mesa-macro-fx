ORDEN ENZO · t572u · CHF · 7-dic-2026 · decisiones de Sander sobre las constantes pendientes + 2 arreglos antes de fusionar

(Mensaje t573u de Sander, 7-dic-2026, transcrito literalmente.)

Verificado por Claude en la rama t569u-chf-proxies (4da3050, contiene main):

- smoke con navegador obligatorio: 70 CHECK, todos a 0;
- ningún archivo de data/ ni de history/ de otras monedas cambia;
- 0 menciones a «intervention» en los JSON del CHF;
- era 20-jun-2025 aprobada: p90 con 0,0 pb de diferencia y p97 con 0,2 pb;
- calendario SIC de SIX aprobado.

1. Constantes pendientes: decisiones de Sander

Constante Decisión Origen que debe figurar stress_floor_bps +12,5 pb (no 25) Geometría de la banda del SNB: tipo oficial 0 % y techo = tipo especial = tipo + 25 pb (desde el 1-jul-2026). Se aplica la regla del CAD y el AUD («el overnight se aleja por arriba al menos lo que…»), pero el suelo de los saldos por encima del umbral (tipo − 25 pb) es simétrico al techo: con 25 pb, ESTRÉS solo saltaría con el SARON en el tipo de emergencia, que ya es crisis. Sander fija el punto medio entre el tipo oficial y el tipo especial: FRICCIÓN de 0 a +12,5 pb; ESTRÉS desde +12,5 pb con las demás condiciones (p97, dato del día > p80, intervención discrecional del SNB). Decisión de Sander del 7-dic-2026. central_bank_direction, fiscal_direction, banking_direction, rates_direction p20/p80 de la era: aprobados, con los signos que propones La distribución de la era, como has indicado lsff_usage Sin valor: el SNB no publica el uso diario La intervención discrecional del día se detecta con los repos CP del bloque diario de operaciones (evento sin importe) y con los avisos del SNB crisis_trigger Igual que en el CAD, el AUD y el NZD. Si esas monedas tienen disparador de CRISIS, se aplica el mismo criterio adaptado a la banda del CHF (SARON en el tipo especial, +25 pb, más uso de la facilidad de escasez); si no lo tienen, el CHF tampoco Cita lo que hacen las otras tres banknotes_phase_start Sin valor: los billetes no definen fase Las fases se definen con el punto 2.2 de abajo Reglas de calendario de respaldo (bamire, snbbipo, zikrepro) Calendario de publicaciones del portal de datos del SNB URL y fecha. Si no es legible por máquina, lista estática 2026–2027 con su alerta, igual que los festivos

2. Dos arreglos antes de fusionar (los ha encontrado Claude)

2.1 mm_operations_supplied_month retenida por error

Causa: «la edición mensual de gmges no contiene una fila CP para el mes publicado». Pero gmges es la lista completa de operaciones del mes. Si la edición cubre el mes (tiene sus filas CT) y no trae ninguna CP, la aportación de liquidez del SNB ese mes es 0 de verdad. No se trata de una celda vacía, sino de la suma de una lista completa. El último CP es de 2022-09, así que hoy queda retenida para siempre.

Regla:

- edición publicada que cubre el mes y sin filas CP → 0, FRESCA, con nota «no liquidity-providing operations in the month»;
- edición que aún no cubre el mes → se retiene según el calendario.

Aplica lo mismo a cualquier suma de una lista completa de operaciones en las 8 monedas.

Test: un mes cubierto sin CP da 0; un mes sin cubrir se retiene.

2.2 Fase FX_ASSETS_CONTRACTING por revalorización, no por ventas

La fase sale de la caída de las inversiones en divisas (−1,6 % en octubre), y esa caída incluye el efecto del tipo de cambio. La orden base (punto 2.3 del ACUMULADO, métrica 3) ya dice que la variación de las inversiones en divisas «mide valoración, no liquidez». Además, el dato oficial trimestral (snbfxtr) da compras de divisas en el segundo trimestre de 2026 (+1.437 millones), lo contrario de «contracting». Ahora mismo, balance_sheet_phase tiene origin = null.

Regla: la fase del SNB se define con transacciones, no con saldos revalorizados:

- compras o ventas de divisas (snbfxtr, trimestral, con su fecha real);
- absorción (stock de SNB Bills más repos CT a fin de mes, snbbipo:ES + VRGSF): si crece, drena;
- aportación (CP).

Pon el origin con las fechas y los enlaces del SNB. Si en un trimestre no hay transacciones netas relevantes y la absorción está estable → STEADY.

Test: un mes con revalorización negativa y sin ventas oficiales no puede dar fase de contracción.

3. «SAFE» en el F6 en español: OK, cámbialo a NORMAL

Toca narrative.py, aunque lo compartan todas las monedas:

- el texto en español y el inglés de la narrativa dicen NORMAL;
- el código interno del JSON puede seguir siendo SAFE, según la decisión del 6-dic: «códigos + *_es».

En el PR:

- la lista de archivos de cada moneda que cambian por esta palabra;
- si cambia alguna copia congelada, exactamente cuál y por qué.

Ningún otro cambio en las demás monedas.

4. Después

1. PR (si no está abierto) con estos cambios.
2. Smoke a 0 y smoke-panel-check verde, con las 7 pestañas de CAD, AUD, NZD y CHF.
3. Me pasas el PR. No fusiones todavía: Claude revisa y Sander da la orden de fusión.

Informe:

- la tabla final de constantes con su origin;
- mm_operations_supplied_month con su valor;
- la fase del CHF con su origin;
- la lista de archivos que cambian por «SAFE».
