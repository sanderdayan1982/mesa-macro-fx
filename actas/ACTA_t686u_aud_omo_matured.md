# ACTA t686u · AUD omo_matured_daily retenida (calendario de vencimientos)

13-dic-2026 (WAT). Rama `t686u-aud-omo-maturity-calendar`.

## Comprobación desde el runner
- El refresco del AUD (runner de GitHub) baja a3-omo-repo-transaction-details.csv y a3-omo-repo-unwinds.csv y guarda la copia en logs/aud/raw/. La copia publicada el 11-dic-2026 se leyó desde esa copia.
- Operaciones: el 10-dic-2026 no hubo operaciones, y ese día no vencía ningún repo. Ahora las operaciones son los miércoles, a 7 y 28 días.
- El 9-dic vencen 3.138 (7 días del 2-dic) + 6.564 (28 días del 11-nov) = 9.702 m$, que es justo el dato publicado.
- El próximo vencimiento es el 16-dic: 3.013 + 5.303 m$. El fichero de unwinds da 8.338 m$, con intereses.
- Conclusión: el 10-dic fue un día sin vencimientos, no un dato que falte.

## Causa (nuestra)
- El calendario rba_maturity salía del fichero de unwinds, que es una proyección que el RBA revisa: días que pasan a 0 y un 1 m$ el 11-dic sin operación detrás.
- Además, el archivo de anuncios (history/aud/_operation_schedules.json) guardaba TODOS los días hábiles desde el 7-dic, de una versión anterior. Por eso se «esperaba» dato el 10-dic y la barrera t514u retenía la serie.

## Arreglo (sin cambio de metodología)
- El calendario de omo_matured_daily son las fechas de vencimiento de cada operación (fecha + plazo), pasadas y futuras. Es la misma fuente con la que se calcula la serie.
- Va marcado «authoritative»: keep_announcements no le mezcla días archivados que la fuente ya no tiene y solo archiva sus fechas futuras. Las demás series siguen igual.
- Si no hay operaciones, se usa el fichero de unwinds como antes.
- Ejecución local (lane daily): omo_matured_daily fresh, 2026-12-09, −9.702, next_publication 2026-12-16. Archivo: [16-dic, 23-dic, 30-dic, 6-ene].
- Test tests_t686u_aud_omo_maturity_calendar con entradas fijas.
