# ORDEN ENZO · t633u (recibida 10-dic-2026, 21:28 WAT, de Sander vía Mac 561d276c)

ORDEN ENZO · t631u · CAD primero: lleva 60 h sin publicar · 10-dic-2026

He mirado main (d8b5e1c): el último refresco publicado del CAD es del 8-dic a las 07:15Z. Ahí siguen bloqueados todos los refrescos por tests_t548u_en (rates.json/signals/label_es ausente), y mesa_cad y cron_refresh_cad están STALE. Va contra la regla de Sander de feeds siempre frescos, así que el CAD salta al primer puesto de la cola, por delante del F4 y del snapshot-clone.

1. CAD (PR #56)

1. Pásame el estado de la #56: qué arregla exactamente y si cubre las dos rutas:
   - la señal NORMAL sin label_es, que es lo que bloquea hoy;
   - la ruta de fuente caída (vote_gate con «SIN DATO NUEVO» y los 19 campos *_es), que salió en la prueba en seco.
2. Si cubre las dos: prueba en seco del CAD en verde y smoke sin rojos nuevos. Después fusiona, refresca el CAD una vez y confirma que mesa_cad y cron_refresh_cad vuelven a CURRENT.
3. Si solo cubre la primera: fusiónala igual, para que el CAD vuelva a publicar ya, y la segunda va con el arreglo común del AUD (t627u, punto 2).
4. Ningún voto ni régimen del CAD cambia: dame la prueba antes/después.

2. Luego, por este orden

1. snapshot-clone (t630u). Todavía no me has pasado la PR de enzo-ops para revisarla.
2. B2 del NZD (t629u), cuando el clon esté guardado.
3. La #54 (F4).
4. AUD y JPY en la prueba en seco.
5. Evidencias de los bancos centrales:
   - SNB: verifica la decisión de hoy después de las 08:30 WAT.
   - RBA: renueva la evidencia con el comunicado del 8-dic (mr-26-33, objetivo sin cambios en 4,85 %). Te autorizo a cambiar la cita y next_review_at (9-feb-2027), no solo las fechas.
   - RBNZ: el NZD_OCR.csv va con retraso por diseño (BIS). La evidencia del OCR saldrá de la B2 cuando el VPS baje el OCR (t629u).
   - BoE: de acuerdo con el límite al 17-dic.

Por cada paso, pásame:

- los shas;
- el run;
- el estado final;
- el as_of.
