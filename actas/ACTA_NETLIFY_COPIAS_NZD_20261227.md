# ACTA — Netlify: las copias de webs guardadas en `logs/` no publican la página (2026-12-27)

**Hallazgo.** La regla `ignore` mira `*.html` en todo el repositorio. `data(nzd)` guarda en `logs/nzd/raw/` copias HTML de NZDM. Desde el 10-dic, 68 commits de datos de NZD publicaron el sitio sin cambiar ninguna página: unos 1.020 créditos de los 1.803 gastados por el equipo en el periodo.

**Cambio.** `netlify.toml`: la regla excluye `logs/`, `fixtures/` e `ingest/`. Las páginas y `netlify.toml` siguen publicando.

**Sin cambios.** Páginas, datos, metodología, umbrales, fuentes y workflows. Mesa Macro sigue congelada.

**Pruebas.** Nueva `ingest/tests_netlify_ignore_copias.py`: falla con la regla antigua y pasa con la nueva. `tests_netlify_ignore_t333u.py`, sin tocar, en verde.

**Autorización.** Sander, 27-dic-2026: «Sí, arréglalo».
