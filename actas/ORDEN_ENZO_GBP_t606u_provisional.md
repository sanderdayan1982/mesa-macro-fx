ORDEN ENZO · GBP · t606u · Estimación fiscal provisional sin voto · 8-dic-2026  (recibida como t610u, 19:03 WAT)

He comprobado la #48 y la #49 en main por mi cuenta: 5d23f2e, smoke 93/0, capa fiscal NEUTRAL 0,15 sin cambios, y en /gbp/ en vivo se ven las 7 pestañas limpias y el desglose. La GBP queda cerrada. Esta orden añade una sola pieza, que no vota.

Decisión de Sander (8-dic)

Entre dos ediciones del Weekly Report se publica una estimación provisional del residuo del Exchequer, para tener una señal rápida. No vota. Solo podrá votar más adelante, si su error medido resulta diminuto.

Por qué no vota ya: con el histórico, suponer que la pieza 1 de esta semana es igual que la de la semana anterior falla por 4.696 M£ (18-nov), 3.092 (25-nov) y 188 (2-dic). El voto fiscal se movió entre −210 y +2.112. Con ese error, la estimación le daría la vuelta al signo.

1. La serie

fiscal.derived.exchequer_residual_provisional (M£, − = drena):

- Pieza 2: la financiación neta del Tesoro de las sesiones ya liquidadas desde el último miércoles con dato oficial, con nuestro cálculo y el método DMO. Sin cupones.
- Pieza 1: la pieza 1 de la última semana oficial (fiscal_flow_ex_financing_weekly). Escríbelo en la nota del método.
- Se recalcula en cada refresco diario. Cuando sale la edición oficial, se cierra esa semana.

Campos: valor, fecha, sesiones cubiertas (por ejemplo «3 de 5»), método, y la etiqueta «estimación provisional · no vota».

2. Medir el error cada semana

Cuando llega la edición oficial de una semana:

1. Guarda en el histórico: semana, estimación provisional final (con las 5 sesiones), residuo oficial, error (oficial − estimación) y si acertó el signo.
2. Calcula sobre las semanas acumuladas el error absoluto medio, el error máximo y el % de signos acertados.
3. Reconstruye las 12 semanas del histórico común con el mismo método, sin mirar el dato de la propia semana, para tener ya el error de partida.

3. En el panel

En la tarjeta fiscal, debajo del desglose:

- una línea con la estimación provisional, por ejemplo: «estimación provisional · no vota: −X M£ (3 de 5 sesiones; pieza 1 = semana al 2-dic)»;
- una tabla pequeña de error: semanas medidas, error medio, error máximo y % de signos acertados.

Con estilo de contexto (gris), nunca con píldora de régimen.

4. Lo que no cambia

- vote_inputs.fiscal sigue siendo solo exchequer_residual_weekly.
- Sin method_tag.
- Ningún cambio de régimen, de goldens ni de otras monedas.

5. Tests

- exchequer_residual_provisional no está en vote_inputs;
- con las 5 sesiones, pieza 2 = net_treasury_financing_weekly de esa semana;
- el error se calcula como oficial − estimación;
- la reconstrucción del histórico no usa la pieza 1 de la propia semana.

6. Criterio para que vote (no lo apliques; me lo reportas)

Cuando haya 8 semanas medidas (contando las reconstruidas), pásame el error medio, el error máximo y el % de signos. Para proponer el voto exijo dos cosas:

- signo acertado en ≥ 90 % de las semanas;
- error medio ≤ 25 % del valor absoluto medio del residuo oficial.

Si no se cumplen, sigue sin votar.

7. Qué me pasas

- Los shas, el smoke local y el smoke en main.
- La estimación provisional de hoy.
- La tabla del error de las 12 semanas reconstruidas.
- La línea publicada en /gbp/.
