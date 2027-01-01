# ACTA_AGENTE_20270101 · PR 102 revisión de Claude (NZD aviso B2)

Fecha de comprobación: 2027-01-01. Fuente primaria de los avisos: `ingest/nzd_b2_pipeline.py` (ocho `B2CheckError`).

## Diagnóstico
El PR traducía solo el aviso de frescura. Los otros siete seguían en español sin prefijo. `check_failed` salía en inglés y se metía en `guard_missing` en español. El oplog original se reescribía.

## Cambio
- Una sola lista `_NZD_EIGHT` con prefijo opcional; desaparece `_NZD_BIRTH`.
- También `nzd_b2_backup_diff`, `backup_error` y `corridor_error`.
- `check_failed` / `backup_error` / `corridor_error` siguen en español; el inglés va en `*_en` y en la copia publicada.
- `logs/<ccy>/oplog.json` no se reescribe; solo `data/<ccy>/oplog.json`.
- Prueba de ejecución de los ocho avisos. Sin cambio de números en `data/`. No se fuerza la fecha NZD.

## Comprobación
Las pruebas nuevas fallan en `main` y pasan en esta rama. La barrera t563u sigue parando si falta una traducción (`translate_nzd_notice` deja el original).
