# ACTA t694u · etiqueta en inglés de ecb_step (13-dic-2026)

- Causa: la PR #76 (t689u, EUR) añadió la etiqueta del calendario ecb_step en ingest/quality.py sin su gemela en inglés. Por eso tests_t563u_labels_en_static salía rojo en main.
- Arreglo: añadida la traducción en ingest/texts_en.py, el mismo mecanismo que usa boc_step_band. No cambia ni el código EUR ni los datos.
