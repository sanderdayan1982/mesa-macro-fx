ORDEN ENZO · t613u · Fusión de la #54 + CAD y NZD sin publicar · 9-dic-2026 (t622u, verbatim)

1. Sí: fusiona la #54

He revisado la PR. Los goldens solo cambian en las entradas del agent y del boletín de las cuatro monedas, y el test nuevo es tests_t612u_f4_series.py.

- Línea del NZD: de acuerdo. Los 220 m son recompras de NZGB abr-2027: el Tesoro devuelve dinero al sector privado, así que es gestión de deuda (pieza 2) e inyecta. Ponlo así en la línea.
- Goldens de las 4 monedas: OK, solo por el texto del F4.

Después:

1. Fusiona.
2. Refresca USD, EUR, AUD y NZD, una vez cada una.
3. Smoke en main.

Pásame los shas, los runs, los 4 F4 publicados junto a su serie y el as_of.

Ojo: el refresco del NZD no va a publicar hasta que esté resuelto el punto 3. Haz primero el 3 y luego el refresco del NZD.

2. CAD sin publicar desde el 8-dic a las 07:15Z (más de 38 h)

Me corrijo: anoche te dije que tests_t548u_en daba 0 fallos en main. Lo pasé sobre el dato ya publicado, no sobre un refresco nuevo, y me equivoqué. Tu aviso era bueno.

El refresh gate lo muestra (logs/cad/refresh_gate.json, runs 48165914091 y 48240485980):

FAIL ... data/cad/rates.json/signals/label_es: ruta dependiente esperada ausente

Qué necesito:

- La causa exacta: por qué el refresco nuevo del CAD ya no genera rates.json.signals.label_es. ¿Qué cambio lo provocó? ¿La #51, la #52, la #53, la revisión de Valet del 2-dic o el dato nuevo?
- El arreglo en el código que genera la etiqueta. No relajes el test.
- Un refresco del CAD, una vez, y confirmación de que mesa_cad y cron_refresh_cad vuelven a CURRENT.

3. NZD sin publicar (barrera ingest.validate, 4 incidencias hoy)

logs/nzd/prebarrier_incident.json (por ejemplo, el run 48240274958):

rates ERR as_of=2026-12-08 health=fresh signal=SIN DATO NUEVO

Qué necesito:

- La causa exacta: por qué el validador da ERR en la capa de tipos con health=fresh. ¿Es contradictorio que «SIN DATO NUEVO» vaya con «fresh», falta un dato o se ha roto una regla del validador?
- El arreglo de la causa. No silencies la barrera.
- Un refresco del NZD, y entonces el del punto 1.

4. estado.json sin commit «daily» desde hace ~26 h

El último es del 8-dic a las 07:30 WAT (936e3259). Dame la causa (timer, script o push) y arréglala. El latido sí llega, así que el VPS está vivo.

Reglas

- Un lanzamiento manual por incidencia.
- No toques los clones del VPS.
- Arreglos permanentes, no parches.
- Por cada punto pásame:
  - la causa (con la línea del error);
  - el commit del arreglo;
  - el run;
  - el estado final;
  - el as_of.
