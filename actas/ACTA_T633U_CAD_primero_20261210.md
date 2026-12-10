# ACTA t633u · CAD primero (PR #56) · 10-dic-2026

Orden: `actas/ORDEN_ENZO_t633u_CAD_primero.md` (t631u/t633u, de Sander, 10-dic-2026 21:28 WAT).

## 1. Estado de la #56 y rutas que cubre
- Rama `t613u-cad-signal-label-es`, commit `bac098347`, test nuevo `ingest/tests_t613u_cad_signal_label_es.py`. Se fusionó `main` en la rama (merge normal, sin rebase ni force-push): `127c23249` y después `f7de99296`.
- Arregla la ruta 1: la señal NORMAL (y FUNDING STRESS / FUNDING CRISIS) del CAD sin `rates.json/signals/label_es`. Es lo que bloquea hoy cada refresco en `tests_t548u_en` (§3).
- NO cubre la ruta 2 (fuente caída: vote_gate «sin dato nuevo»). Prueba en seco del CAD en la rama (local, sin red): `ingest.run`, `ingest.validate` y `tests_v04 --ccy activation` en PASS; `tests_t548u_en` y por tanto `t563u_refresh_gate --run-tests` en FAIL con 19 campos `*_es` de `data/cad/fiscal.json/derived/*/level_es` ausentes. Es el rojo del arreglo común del AUD (t627u, punto 2). Esta PR no lo toca (ni se añade aquí).
- CI de la PR (run 48641165903): el job informativo `refresh-dryrun (cad)` sale en rojo con los mismos 19 campos y ninguna otra barrera roja.

## 2. Ruta normal con red (refresco real en copia temporal, sin publicar), mismas entradas, sin y con el arreglo
- `before` = main, `after` = main + #56. Ambos con `ingest.run --ccy cad --lane all --no-rss` el 10-dic ~21:31 WAT.
- before: `ingest.validate` OK · `tests_v04 activation` OK · `tests_t548u_en` FAIL (`rates.json/signals/label_es` ausente) · t563u FAIL.
- after: las cuatro barreras PASS (t563u con tests de panel, idempotencia y t548u_en: 0 fallos).
- Diferencia entre before y after en los 13 JSON de `data/cad/` (sin `generated_at`/`hash`): solo `rates.json signals.label_es: ausente → "NORMAL"` y marcas de tiempo de `oplog.json`/`notify_state.json`.

| Capa | Voto before | Voto after | Score | Etiqueta |
|---|---|---|---|---|
| Banco central | GREEN | GREEN | 1.01 | INJECTION |
| Fiscal | YELLOW | YELLOW | −0.105 | NEUTRAL |
| Banca | YELLOW | YELLOW | 0.0 | YELLOW |
| Tipos | GREEN | GREEN | 1.25 | NORMAL |
| Régimen | NEUTRAL · YELLOW · 0.746 | NEUTRAL · YELLOW · 0.746 | | |

- Contra lo último publicado (8-dic 07:15Z: FLOOR_FRICTION · YELLOW · 0.496, rates 0.25): el régimen cambia a NEUTRAL 0.746 al publicar, pero NO por el arreglo (before y after dan lo mismo con las mismas entradas): lo causa el dato nuevo, CORRA del 8-dic (media 5 d de CORRA − objetivo de 3,8 a 2,0 pb).

## 3. Smoke (103 comprobaciones en la rama; 102 en main d8b5e1c/f7de992)
- Rojos en la rama: `tests_chf_t578u`, `tests_nzd_t557u`, `tests_t611u_gbp`, `tests_t611u_iltr_backup`. Exactamente los mismos en main (smoke local de main: 102 comprobaciones, mismos 4 rojos). La rama añade 1 comprobación (el test nuevo, en verde). Rojos nuevos: 0. Los tres rojos distintos de `tests_nzd_t557u` son ajenos al CAD (CHF F3/F4 signo neto, GBP t611u filas 469≠468, ILTR backup tolerancia 0) y no se tocan aquí.
- CI de la PR (run 48641165903, smoke): mismos 4 rojos, 103 comprobaciones.
