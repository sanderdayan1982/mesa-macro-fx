# ACTA_AGENTE_20270101 · PR 103 revisión de Claude (AUD columna RBA con retraso)

Fecha de comprobación: 2027-01-01. Fuente: copia local `logs/aud/raw/rba_a3-es-balances-and-repo-agreements.csv` (AORRLFCRT = 3864 el 30-sep-2026; vacía desde el 1-oct). Historia guardada: `history/aud/AORRLFCRT.csv` última fecha 2026-08-31, primera 2023-09-11.

## Diagnóstico
La relectura usaba `since=None` y podía meter historia anterior al 11-sep-2023. `last_table` se guardaba y no se miraba. La prueba buscaba palabras en `run.py`.

## Cambio
- Relectura desde la última fecha guardada, solo si `last_table` es la tabla A3 ES.
- Prueba que ejecuta `fetch_aud` con un archivo de ejemplo: entra septiembre, desde el 1-oct sigue sin dato (nunca 0), no entra 2023-09-01, AESAT no se reescribe.

## Comprobación
La prueba nueva falla en `main` (septiembre no entra) y pasa en esta rama.
