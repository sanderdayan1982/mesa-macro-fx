# ACTA t614u · punto 4 · prueba en seco del refresco de las 8 monedas en el CI de cada PR · 9-dic-2026

Orden: `actas/ORDEN_ENZO_t614u_salir_rojo_main.md` (t623u, literal; ya estaba en main y es idéntica a la guardada por ENZO).

## Por qué
El smoke y el panel-check comprueban el dato ya publicado. Dos roturas llegaron a main sin verse:
- la regla «else score: number» del schema (#46, eb3a4ba50) rompe `ingest.validate` del NZD en un refresco nuevo con `vote_gate` → score null;
- el CAD pierde `rates.json signals.label_es` en un refresco nuevo (refresh gate, runs 48165914091 y 48240485980).

## Qué se añade
- `tools/t614u_refresh_dryrun.py`: por moneda copia el árbol (sin .git) a un temporal y corre `python -m ingest.run --ccy X --lane all --no-rss`
  **sin red** (`unshare -rn`, espacio de red vacío; si no se puede cortar la red, la prueba falla). Cada proveedor cae a lo guardado
  (history/, logs/<ccy>/raw = última descarga, cachés), igual que un refresco con la fuente caída. Después pasa las barreras del refresco real:
  `ingest.validate --ccy X`, `tests_v04 --ccy activation`, `tests_t548u_en`, `t563u_refresh_gate --ccy X --run-tests --no-log`.
  Se corren todas aunque falle una; si la barrera t563u marca un test, ese test se vuelve a correr entero para dar todas sus líneas.
  `ingest.run` con rc 2 (errores de fuente) es lo esperado sin red; otro rc ≠ 0 es rotura. Al final comprueba que el checkout no cambió.
  Nada se publica ni se commitea.
- `.github/workflows/smoke-panel-check.yml`: job nuevo `refresh-dryrun (<ccy>)`, matriz de las 8 monedas sin fail-fast, en cada PR a main.
  Una moneda rota pone su job en rojo con `::error title=Refresco en seco <CCY> roto · <barrera>` y todas las líneas de error, y el resumen del job.
  El job `smoke` no cambia.
- `ingest/tests_t614u_refresh_dryrun.py` (nuevo): YAML válido de todos los workflows (lección #51), cableado del job, barreras = las del
  refresco real, todas las líneas de error, rc del ingest, sin red → falla. No se modifica ningún test existente ni ningún golden.

## Prueba sobre main viejo (8b1512ed5, antes de la #55) — `actas/t614u_prueba/main_viejo_8b1512ed5.txt`
- NZD: `SCHEMA banking signals/score -> None is not of type 'number'`, `SCHEMA rates signals/score -> None …` (regla #46) y, detrás,
  `text_en missing` de «… SIN DATO NUEVO» (el segundo bloqueo). → reproducido.
- CAD: `SCHEMA rates signals/score -> None …` y tests_t548u_en «19 campos *_es dependientes del dato ausentes»; en la copia,
  `data/cad/rates.json signals.label_es = None` con label «SIN DATO NUEVO». → reproducido (misma familia: vote_gate deja el score null).
- JPY: `SCHEMA fiscal signals/score -> None …` y el test de panel tests_jpy_t581u_panel en rojo. → en rojo.
- AUD (nuevo, no estaba en la lista): `SCHEMA central_bank signals/score -> None …`, nota del vote gate t514u «sf_repos_margin sin dato nuevo»
  sin inglés, 5 *_es dependientes ausentes, `tests_v04 --ccy activation`: «FAIL aud central_bank: no hist_dir».
- USD, EUR, GBP, CHF: verde.

## Sobre main 3f17b0198 (con la #55 del NZD) — `actas/t614u_prueba/main_3f17b0198_con_55.txt`
NZD pasa a verde. Siguen en rojo CAD (tests_t548u_en, *_es dependientes), JPY (panel: falta «Unexplained residual») y AUD (como arriba).

## Reglas
Sin `[skip netlify]`, sin secretos, sin IP, sin datos CME/ICE. Ningún lanzamiento manual. PR por el conector; fusión solo con la prueba en seco en verde.
