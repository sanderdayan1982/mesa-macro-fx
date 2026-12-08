#!/usr/bin/env bash
# smoke.sh — comprobaciones de mesa-macro-fx para la compuerta del agente de mantenimiento.
# Escribe una línea «CHECK <nombre> <rc>» por comprobación (no se detiene en el primer fallo): la compuerta compara
# la rama del agente con la base y bloquea si alguna comprobación que pasaba deja de pasar.
#   bash tools/smoke.sh > checks.txt
set -u
cd "$(dirname "$0")/.."
PY="${PYTHON:-$(command -v python3 || command -v python)}"
run() { local name=$1; shift; "$@" > /dev/null 2>&1; echo "CHECK $name $?"; }
run compile "$PY" -m compileall -q ingest tools
for c in usd eur jpy gbp cad aud nzd chf; do
  run "validate_$c" "$PY" -m ingest.validate --ccy "$c"
done
# t567u: the glob includes tests_t567u_event_withhold and tests_t567u_bulletin_sindato.
for t in ingest/tests_*.py; do
  m=$(basename "$t" .py)
  # t532u · orden expresa de Sander 6-dic-2026: el test del panel CAD no puede pasar en SKIP; el navegador es obligatorio.
  # t535u · orden expresa de Sander 6-dic-2026: solo este test deja ver su salida (las 7 pestañas y la píldora); se mantiene CHECK.
  # t536u · orden expresa de Sander 6-dic-2026: el test del panel AUD también deja ver su salida (7 pestañas) y lleva el navegador obligatorio.
  # t557u · orden de Sander 6-dic-2026 (ORDEN_ENZO_NZD_PROXIES): el panel NZD (7 pestañas) igual, con el navegador obligatorio.
  # t562u · orden de Sander 6-dic-2026: el test de la regla general de huecos (CAD, AUD, NZD) también necesita el navegador.
  # t563u · orden de Sander 6-dic-2026: el test de la lista explícita de series de eventos (CAD, AUD, NZD) también necesita el navegador.
  if [ "$m" = "tests_cad_t531u_panel" ] || [ "$m" = "tests_aud_t536u_panel" ] || [ "$m" = "tests_nzd_t557u_panel" ] || [ "$m" = "tests_chf_t569u_panel" ] || [ "$m" = "tests_jpy_t581u_panel" ] || [ "$m" = "tests_gbp_t597u_panel" ] || [ "$m" = "tests_t562u_gap_rule" ] || [ "$m" = "tests_t563u_event_series" ]; then
    env T531U_REQUIRE_BROWSER=1 "$PY" -m "ingest.$m"
    echo "CHECK $m $?"
  else
    # t564u: tests_t564u_refresh_gate_revert emite su CHECK sin salida del test.
    run "$m" "$PY" -m "ingest.$m"
  fi
done
# t608u · orden de Sander 8-dic-2026: la barrera previa de refresh-usd (tests_v04 --ccy activation, revisa las 8 monedas) entra en el smoke:
# smoke-panel-check la corre en cada PR y main se pone en rojo en el momento, no tres días después en el refresco de la USD (STALE desde el 5-dic).
run "tests_v04_activation" "$PY" -m ingest.tests_v04 --ccy activation
run "config_json" "$PY" -c 'import glob, json; [json.load(open(f)) for f in glob.glob("config/*.json")]'
run "agent_gate_tests" "$PY" -m unittest -q tools.test_agent_gate
# t563u · orden de Sander 6-dic-2026: la misma barrera de publicación que los workflows de refresco, sobre los JSON actuales de las 8 monedas.
for c in usd eur jpy gbp cad aud nzd chf; do
  run "refresh_gate_$c" "$PY" tools/t563u_refresh_gate.py --ccy "$c" --no-log
done
