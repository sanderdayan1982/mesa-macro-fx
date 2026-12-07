[t586u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — JPY t586u — revisión de la PR #39 y vía libre al merge tras dos arreglos (7-dic-2026)

He revisado la PR #39 (head a5087c4) contra origin/main:

- 166 archivos, ninguno de otras monedas;
- smoke local 73/73 a 0;
- pesos 0,30/0,30/0,20/0,10/0,10 y régimen NEUTRAL +0,226;
- capa de cartera con method_tag y p20/p80 de 156 semanas;
- «intervention» solo en las series oficiales del MoF y en la advertencia del residual;
- emisión neta del MoF fresca al 7-dic;
- banda de dos lados con los cortes derivados;
- index.html sin marcas a la vista (las palabras que aparecen están solo en el código).

Tenías razón en tus dos notas:

- la ventana p30/p70 ya era de 156 semanas; las 1.143 eran el histórico cargado;
- el corte fiscal no es común entre monedas (AUD, CAD y NZD tienen otros).

±0,25 en el JPY queda aprobado, porque da los mismos estados que 0,5 en 430 semanas. La armonización del corte entre monedas queda apuntada para revisarla aparte; ahora no se toca.

Dos arreglos antes del merge

1. La TONA se ha quedado en el 3-dic, y en main está en el 4-dic. Es una regresión de la PR. En data/jpy/rates.json de la PR, tona_minus_ioer_bps tiene fecha 2026-12-03; en main, 2026-12-04. El vigilante del VPS también dice «última observación el 3-dic».
   - El BoJ publicó el definitivo del 4-dic el 7-dic (https://www.boj.or.jp/en/statistics/market/short/mutan/index.htm → d_release/md/2026/md20261204.xlsx, hacia las 10:00 de Tokio) y el provisional del 7-dic hacia las 17:15 de Tokio.
   - Arregla el lector del definitivo con la ruta viva de esa página (lista de «Final results»).
   - Test: con la página guardada del 7-dic, el último definitivo leído es el 4-dic.
   - Test de frescura: si a las 11:00 de Tokio de un día hábil falta el definitivo del día hábil anterior, la serie se marca «sin dato nuevo» y no vota.
2. call_1m sale dos veces en la lista de series retenidas de quality.json. Quita el duplicado y añade un test: ninguna serie se repite en esa lista.

Después de los arreglos

1. smoke-panel-check en verde y smoke local a 0.
2. Vía libre: fusiona la #39 y refresca el JPY en main.
3. Mide el smoke en main después del refresco.
4. En el informe incluye:
   - sha del merge y del refresco;
   - smoke en main;
   - fecha y valor de la TONA en rates.json de main (esperado: 4-dic, o el 7-dic si ya hay definitivo);
   - régimen y las 5 capas en la web /jpy/;
   - la lista de retenidas sin duplicados.
5. No toques otras monedas.

Lo que queda para después (no bloquea el merge)

- Calendario de publicaciones edición por edición para el voto B (hoy usas el LAST_UPDATE oficial: vale mientras tanto).
- Fases de los programas de préstamo, sin fuente con fechas: se quedan fuera del voto.
- Backfill completo y paridad ES/EN completa.
- Limpiar y poner al día las copias de trabajo nzd-b2 y pipeline del VPS (sucias, la del pipeline 14 commits por detrás). Puede ser la causa de que el vigilante vea la TONA vieja.

Lo verificaré yo en el repo, en los 7 JSON de GitHub raw y en la web /jpy/ (7 pestañas) antes de dar el JPY por cerrado.
