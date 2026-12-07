[t589u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — t590u — main en rojo por el CAD, golden del boletín JPY y decisión del QT (7-dic-2026)

1. Main en rojo por el refresco del CAD — PRIMERO

Lo he comprobado yo en main 97c208c: el smoke da 73 CHECK y 3 fallan (tests_cad_t531u_panel, tests_t537u_idempotencia y tests_t548u_en). El CAD de las 21:30Z dejó equivalence_note_en vacío y textos sin traducir.

- Arréglalo ya, en una PR pequeña solo del CAD, separada de la t589u. Smoke en main de nuevo a 0.
- Además: la barrera de publicación tenía que haberlo parado y no lo paró. Encuentra por qué:
  - si equivalence_note_en y esos textos no están en la lista de campos que revisa, añádelos;
  - mejor aún, que la barrera ejecute los mismos tres tests que han fallado antes de publicar.
- Test: un JSON del CAD con equivalence_note_en vacío no pasa la barrera y se revierte.
- Aplica la misma barrera a las 8 monedas.
- Después sigue con la t589u del CAD.

2. Golden del boletín JPY — OK
(se ejecuta en la PR #40 del JPY, no en esta PR)

3. QT del BoJ — decisión de Sander: dos series de contexto, sin voto
(se ejecuta en la PR #40 del JPY, no en esta PR)

Entrega

1. PR del CAD (punto 1): merge y refresco cuando esté en verde. Smoke en main a 0.
2. PR #40 del JPY: commit con los puntos 2 y 3, y smoke-panel-check en verde. No fusiones la #40: la reviso yo antes.
3. En el informe incluye: por qué no paró la barrera; el smoke de main; el boletín JPY final; las dos series nuevas en el panel.
