ORDEN ENZO · t614u · JPY: opción (A) · 9-dic-2026 (t624u, verbatim)

Bien parado. Tienes razón en las dos cosas y me corrijo: foreign_jgb_flow_weekly es contexto, no vota (la repatriación que vota es portfolio_repatriation_4w), y la fuente no retrocedió. El fallo era nuestro: la frescura se medía por edad y no por el calendario.

Opción (A), en una PR

1. foreign_jgb_flow_weekly usa el calendario real del MoF, el que ya está en la config. Queda fresca hasta la publicación del 10-dic (00:50 WAT), sin tocar ningún corte.
2. La t611u se extiende solo a las series que desaparecen de verdad: las que están en history/ y la descarga no las trae. Se publica el último dato oficial con held_source_regression y se abre una incidencia en /mesa/. Las que salen por estar atrasadas siguen la regla de la t514u, que queda como está.
3. Revisión común a las 8 monedas: lista las series semanales o de evento que todavía usan la regla genérica de antigüedad aunque tengan calendario oficial en su config. Pásame la lista. Corrige solo esta del JPY; el resto lo decidimos con la lista delante.

Después:

1. Smoke a 0. Con esto tests_flows_jpy debe pasar a verde.
2. Fusiona.
3. Refresca el JPY una vez.
4. Smoke en main.

Pásame:

- los shas;
- el estado de la serie en /jpy/;
- el JPY (NEUTRAL 0,226 o lo que salga, con el motivo si cambia);
- la lista del punto 3.

Luego sigue el orden de la t614u: la #54, la prueba en seco en el CI y el CAD.

estado.json: visto y de acuerdo. Lo compruebo contigo en la vigilancia de mañana.
