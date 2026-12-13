# ACTA t686u · NZD: textos en inglés de las series mantenidas (barrera t563u)

13-dic-2026 (WAT). Rama `t686u-nzd-held-labels-en`.

- Tras #73 (B2 desde el VPS), el refresco NZD 49110735724 se retuvo en la barrera t563u por textos sin inglés.
  - Faltaba el estado «MANTENIDA (SERIE NO LLEGÓ)» de las 4 series de swaps y de mortgage_2y_approx, que mantienen su último dato oficial (t614u).
  - Faltaba el «level=series» de las incidencias quality.source_regressions, que no es un nivel.
  - En la ejecución local faltaba también el origin_en de las fases QT/QE del balance (config/nzd.json).
- Arreglo (solo textos):
  - ES_TO_EN: «MANTENIDA (SERIE NO LLEGÓ)» → «HELD (SERIES DID NOT ARRIVE)» y «MANTENIDA (FUENTE RETROCEDIÓ)» → «HELD (SOURCE REGRESSED)».
  - El anotador no traduce «level» dentro de source_regressions.
  - origin_en de las fases QE y QT en config/nzd.json.
- Verificación local (lane daily + ingest.gate + tools/t563u_refresh_gate.py --run-tests, con el panel en Chromium): 0 GATE FAIL. 0 series retenidas por calendario; los 4 swaps quedan held_source_regression con incidencia.
- tests_t548u_identity, tests_t548u_en y tests_t563u_labels_en_static en verde, sin tocar goldens.
