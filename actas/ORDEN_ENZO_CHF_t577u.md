# ORDEN ENZO — CHF t577u — cortes de band_position y merge de la PR #37 (7-dic-2026)

(Texto literal del mensaje de Sander, id pt577u)

He revisado la PR #37 (head f4420dd) contra origin/main. Son 23 archivos:

- stress_floor_bps = 5, con el origin literal;
- band_position anclada en tipo − 5 pb;
- el corte de ESTRÉS derivado en tiempo de ejecución.

Todo correcto. Quedan tus tres puntos abiertos. Esta es la decisión.

1. Cortes de band_position

Los cuatro cortes salen de herramientas publicadas por el SNB, igual que el de ESTRÉS. No se escriben a mano. Se calculan en tiempo de ejecución desde los offsets en pb sobre el tipo oficial, con banda = [tipo − 5, Sondersatz]. Hoy la banda mide 30 pb.

| Corte | Nivel del SARON | Origen | Valor hoy |
|---|---|---|---|
| stress_above | tipo + stress_floor_bps (+5) | regla común (t576u) | 0,3333 (ya hecho) |
| watch_above | tipo + 0 (el SARON llega al tipo oficial) | tipo oficial del SNB; coincide con la nota «+5 = at policy (friction)» de saron_minus_absorption_rate_bps | (0 + 5) / 30 = 0,1667 |
| watch_below | por debajo de tipo − 5 (el SARON cae bajo el repo a una semana) | repo a una semana a tipo − 5 pb (CHF_05) | < 0 |
| stress_below | tipo − 10 o menos (el SARON en el ajuste fino a un día) | repo de ajuste fino a −10 pb, suelo duro (CHF_05) | (−10 + 5) / 30 = −0,1667 |

- Los offsets van en config con su origen: 0, −5 y −10 pb. Los cortes se derivan de ellos y del Sondersatz. Si el SNB cambia el tipo especial, los cortes se recalculan solos.
- El lado alto es tensión de financiación. El lado bajo es exceso de liquidez que se escapa del ancla (FLOOR_LEAK). Los textos del panel (en inglés) y los *_es lo dicen así. No uses «stress» para el lado bajo en el texto: usa «floor leak».
- Dato de control. Lo he medido yo en history/chf/snbgwdzid:SARON.csv contra el tipo oficial:
  - en la era desde el 20-jun-2025 (371 sesiones): 41 días de WATCH bajo (SARON entre −6 y −8 pb), 0 de STRESS bajo, 0 de WATCH alto y 0 de STRESS alto;
  - el último día (4-dic, −4 pb, 0,0333) queda SAFE.
  - Si tu cálculo no da esas cifras, para y repórtalo.

2. watch_above

Queda resuelto en el punto 1: 0,1667, por debajo del corte de ESTRÉS de 0,3333.

3. Regeneración con backfill y oplog.json

Acepto los dos oplog.json regenerados por el motor, siempre que se cumpla todo esto:

- la fecha de los datos siga siendo el 4-dic;
- ninguna serie cambie de valor en fechas ya publicadas.

En el informe incluye un resumen del diff de los oplog: qué cambia (filas nuevas, sellos de tiempo u otra cosa). Mantén revertidos los logs/chf/raw.

Tests

Añade a ingest/tests_chf_t569u.py:

- los 4 cortes derivados;
- un test de los cuatro estados en la frontera: −11 pb → STRESS bajo; −6 → WATCH bajo; −5 → SAFE; 0 → WATCH alto; +5 → STRESS alto;
- un test de que no queda ningún corte tecleado en band_position.

Entrega

1. Commit en la misma PR #37.
2. smoke-panel-check en verde y smoke local a 0.
3. Si todo está en verde, tienes vía libre para fusionar la #37 y refrescar main (refresh CHF normal).
4. Después del refresh, mide el smoke en main, no solo en la PR.
5. En el informe incluye: sha del merge y sha del refresh; smoke en main; estado de la tarjeta band_position en la web (/chf/), que debe ser SAFE con 0,0333; el recuento de control del punto 1; el resumen de los oplog.

No toques otras monedas. Lo verificaré yo en el repo y en la web antes de cerrar.
