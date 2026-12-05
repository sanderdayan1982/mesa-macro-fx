# ACTA AUD — sustituir las métricas mensuales (orden t518u de Sander, 05-dic-2026)

Estado: **FASE 1 · DIAGNÓSTICO terminada; FASE 2 (cambio) DETENIDA** a la espera de decisión de Sander por tres puntos que no se pueden hacer tal como están escritos (ver «Bloqueos»). Sin cambios de código ni de datos en esta rama.

Verificación en la fuente primaria: descarga directa de los CSV del RBA (`https://www.rba.gov.au/statistics/tables/csv/<tabla>.csv`) y de la página de Finance el **2026-12-05 23:31 UTC** (06-dic 00:31 WAT). Fecha de publicación = fila «Publication date» del propio CSV.

## Verificación de códigos

| Código | Tabla (URL) | Frecuencia | Publicado | Último dato | Resultado |
|---|---|---|---|---|---|
| ARBALNOIW | a1-data.csv | Weekly | 04-Dec-2026 | 02-Dec-2026 (112.171) | OK |
| ARBALESBW | a1-data.csv | Weekly | 04-Dec-2026 | 02-Dec-2026 (157.367) | OK |
| ARBAAASTW | a1-data.csv | Weekly | 04-Dec-2026 | 02-Dec-2026 (229.349) | OK |
| ARBAAGFXW | a1-data.csv | Weekly | 04-Dec-2026 | 02-Dec-2026 (115.344) | OK |
| ARBALDOGIAGW | a1-data.csv | Weekly | 04-Dec-2026 | 02-Dec-2026 (73.754) | OK |
| AESAT | a3-es-balances-and-repo-agreements.csv | Daily | 04-Dec-2026 | 03-Dec-2026 (157.454) | OK |
| ARRRUNW | a3-omo-repo-unwinds.csv | Daily (calendario) | 04-Dec-2026 | calendario hasta 04-Dec-2028 | OK |
| AGSSHTOT / AGBTNHTOT / SEMISHTOT | a3.1-summary.csv | Monthly | 01-Dec-2026 | 30-Nov-2026 (210.702 / 164.683 / 46.019) | OK |
| A4 (ARFXORFXM, ARFXORFXT, ARFXORTCRA, ARFXORORA) | a4-data.csv | Monthly | 19-Nov-2026 | 30-Oct-2026 | OK |
| **AFROMOOCGS / AFROMOOSEM** | **a3-daily-open-market-operations.csv** | Daily | **07-Oct-2021** | 02-Sep-2020 / 24-Nov-2017 | **BLOQUEO 2** (solo existen en la tabla muerta que la propia orden prohíbe) |
| FIRMMCRTD, FIRMMCRID, FIRMMCRIH, FIRMMCRIL, FIRMMCRIV | f1-data.csv (fuente RBA) | Daily | 04-Dec-2026 | 03-Dec-2026 | OK |
| FIRMMCRIN | f1-data.csv (fuente RBA) | Daily | 04-Dec-2026 | 03-Dec-2026 (10) | OK |
| FIRMMBAB90D | f1-data.csv (fuente **ASX**) | Daily | 04-Dec-2026 | 03-Dec-2026 (4,94) | OK (ya publicada en el repo) |
| **FIRMMBAB180D** | f1-data.csv (fuente **ASX**) | Daily | 04-Dec-2026 | 03-Dec-2026 (5,24) | **BLOQUEO 3** (redistribución) |
| **FIRMMOIS3D / FIRMMOIS6D** | f1-data.csv (fuente **FENICS**) | Daily | 04-Dec-2026 | **01-Dec-2022** | **BLOQUEO 1** (columna vacía desde dic-2022) |
| **FIRMMTN1D** | f1-data.csv (fuente RBA) | Daily | 04-Dec-2026 | **17-May-2013** | **BLOQUEO 1** |
| **FIRMMTN6D** | f1-data.csv (fuente RBA) | Daily | 04-Dec-2026 | **25-Mar-2011** | **BLOQUEO 1** |
| FCMYGBAG2D/3D/5D/10D | f2-data.csv | Daily (fichero semanal) | 04-Dec-2026 | 02-Dec-2026 | OK |
| DGFACNFM, DGFACHM, DGFACBNFM, DGFACOPM, DGFAM3M, DGFABM12 | d1-data.csv | Monthly | 30-Nov-2026 | 31-Oct-2026 | OK |
| DMAM3S | d3-data.csv | Monthly | 30-Nov-2026 | 31-Oct-2026 (3.513,5) | OK |
| DMAMMB (a retirar) | d3-data.csv | Monthly | 30-Nov-2026 | 31-Oct-2026 (302,7) | OK; sustituto semanal ARBALNOIW + ARBALESBW = 269.538 al 02-Dec-2026 |
| MFS headline cash balance, ingresos, pagos | https://www.finance.gov.au/publications/commonwealth-monthly-financial-statements (página HTML por mes; último: octubre 2026, `/2026/mfs-october`, PDF `/sites/default/files/2026-11/mfs-oct-2026.pdf`) | Monthly | nov-2026 | oct-2026: ingresos 59,8 mm · pagos 71,7 mm · headline −13,6 mm | Viable (tabla HTML, sin CSV) |

Otras comprobaciones: A5 (a5-data.csv) último dato 30-Jun-2026 (publicación anual): no se usa, como dice la orden. Tabla vigente de compras outright: `a3-omo-outright-transaction-detail.csv` (publicada 04-Dec-2026; última compra AGS 02-Sep-2020, descuento 03-Dec-2015). El repo es público (GitHub API 200) y ya publica FIRMMBAB30D y FIRMMBAB90D (history/aud/*.csv, data/aud/rates.json).

## Bloqueos (necesitan decisión de Sander antes de la fase 2)

1. **Series diarias de F1 muertas.** FIRMMOIS3D y FIRMMOIS6D están vacías desde el 01-dic-2022; FIRMMTN1D desde 2013 y FIRMMTN6D desde 2011 (también en F1.1 mensual). Integrarlas las haría STALE desde el primer día, contra el criterio de terminado («ninguna serie diaria o semanal STALE») y contra «nunca presentar como actual un dato viejo». Afecta además a la serie que vota en la capa bancaria: «Tensión de financiación bancaria = 100 × (FIRMMBAB90D − FIRMMOIS3D)» no se puede calcular desde dic-2022.
2. **Alarma de compras outright.** AFROMOOCGS y AFROMOOSEM solo existen en `a3-daily-open-market-operations.csv`, muerta desde el 07-oct-2021, que el aviso 6.1 de la misma orden prohíbe usar. La tabla vigente equivalente es `a3-omo-outright-transaction-detail.csv` (códigos AROMOBFVD/AROMODFVD), pero son otros códigos.
3. **Redistribución (aviso 6.5).** FIRMMBAB180D es una columna de ASX y OIS es de FENICS: «gratis en el RBA para uso interno; no redistribuir». El repo y los JSON que leen los bots son públicos (GitHub raw). Añadir FIRMMBAB180D (u OIS) los publicaría por primera vez. BAB 1M/3M ya están publicados desde antes de esta orden.
