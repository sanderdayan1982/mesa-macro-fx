# ACTA t694u · NZD: OCR, ODR y ORRF sin acceso directo a la RBNZ (13-dic-2026)

Orden de Sander (13-dic-2026): la OCR sale de NZD_OCR.csv del pipeline. ODR = OCR y ORRF = OCR + 50 solo si la RBNZ lo documenta (URL en el acta). Si no lo documenta, se mantiene el último dato bueno, marcado.

## Diagnóstico

- refresh-nzd 49112137110 (13-dic, 13:58 WAT) quedó bloqueado por la barrera t563u. Falló `tests_nzd_t557u_panel` por falta de la tarjeta de coherencia OCR, porque OCR, ODR y ORRF no tenían dato en el runner.
- Esas tres series (B2 INM.DP1.N, DD1.N y DD2.N) venían del B2 directo de la RBNZ. La RBNZ devuelve 403 al runner, y el fichero del VPS no las traía. La historia oficial termina el 04-12.
- Hallazgo: la RBNZ subió la OCR 25 pb hasta el 3,00 % el 9-dic (en vigor el 10-dic). Fuente: https://www.rbnz.govt.nz/en/news-and-events/news/2026/12/ocr-increased-by-25-basis-points-to-3-percent. El panel aún enseñaba 2,75 % (relleno hacia delante). Coincide con NZD_OCR.csv del pipeline (BIS WS_CBPOL): 3,00 desde el 2026-12-10.

## Decisión (escalera t687u, paso 1: fuente oficial documentada)

- **ODR = OCR.** La RBNZ dice: «we set the OCR — the interest rate that banks earn on their deposits with us». URL: https://www.rbnz.govt.nz/monetary-policy/about-monetary-policy/the-official-cash-rate
- **ORRF = OCR + 50 pb.** La RBNZ dice: «Overnight Reverse Repo Rate which is OCR plus 50 basis points». URL: https://www.rbnz.govt.nz/financial-markets/domestic-markets/domestic-markets-media-releases-listing-page/2026/reserve-bank-financial-markets-statement-october-2026

## Arreglo (ingest/nzd_b2_pipeline.py: complete_corridor; ingest/run.py: _nzd_b2_from_pipeline)

1. Mandan los ficheros oficiales del B2 que el VPS publica: NZD_OCR_RBNZ.csv, NZD_ODR_RBNZ.csv y NZD_ORRF_RBNZ.csv, del mismo libro y por Series Id.
2. Si no están, la OCR se toma de NZD_OCR.csv. Solo se usan días hábiles posteriores al último dato oficial y nunca posteriores a la fecha de hoy en Auckland. «-» o vacío significa sin dato, nunca 0. La historia oficial no se reescribe.
3. ODR y ORRF se derivan con la regla documentada, solo en fechas posteriores a su último dato oficial. El tramo derivado queda en el oplog (NZD_B2_SOURCE.corridor), con fechas y la URL de la regla.
4. Si falta NZD_OCR.csv, no se deriva nada y se mantiene el último dato oficial con su fecha.

No cambia ninguna fórmula, umbral ni voto. Solo cambia la fuente del dato.

## Pruebas

- ingest/tests_t694u_nzd_ocr_corridor.py: 5 tests con fixture en línea.
- Local: OCR 3,00, ODR 3,00 y ORRF 3,50 al 2026-12-11, los tres frescos. Barrera t563u --run-tests: rc 0, 0 GATE FAIL.

## Pendiente

Swaps (DS01, DS02, DS10, DS61): se publican cuando el job del VPS los suba. Ver el PR de g8-macro-pipeline t694u.
