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

El cambio del boletín es a propósito (t587u/t588u). Regenera solo la entrada jpy/liquidity_bulletin.json de las golden py3.13 y py3.11, como en t565u y t572u. Ninguna otra golden.

3. QT del BoJ — decisión de Sander: dos series de contexto, sin voto

En la era (606 sesiones), el ajuste no cambia ningún estado: 0 días en el BC, 0 en el Tesoro y 0 en el régimen. Por eso:

- Entran las dos series como contexto, sin voto:
  - «BoJ JGB runoff (redemptions of BoJ-held JGBs − purchases)»;
  - «Treasury funds ex BoJ JGB redemptions».
- El boletín puede usar la frase del 4-dic tal como la propones, con las dos cifras (bruto y sin el efecto).
- El voto fiscal no se toca: la refinanciación al BoJ sigue contando como drenaje fiscal (decisión de Sander: el mercado lee la emisión como liquidez).
- El script del QT entra en el repo con sus tests, incluida la conciliación: 1,33 tn por fecha de valor, 0,09 tn por el JGBi n.º 21 y un resto de 0,007 tn por redondeo.
- Sí al 3-nov-2025 en los festivos de config/jpy.json. Revisa la lista de festivos contra la oficial del Gobierno de Japón de 2024 a 2027 y añade un test.
- Sí a archivar los «mei» del BoJ desde 2024, si están publicados y son gratuitos.

Entrega

1. PR del CAD (punto 1): merge y refresco cuando esté en verde. Smoke en main a 0.
2. PR #40 del JPY: commit con los puntos 2 y 3, y smoke-panel-check en verde. No fusiones la #40: la reviso yo antes.
3. En el informe incluye:
   - por qué no paró la barrera;
   - el smoke de main;
   - el boletín JPY final;
   - las dos series nuevas en el panel.
