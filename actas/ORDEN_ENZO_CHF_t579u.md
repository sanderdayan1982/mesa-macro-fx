# ORDEN ENZO — CHF t579u — visto bueno al method_tag y merge de la PR #38 (7-dic-2026) · id pt579u (literal)

He verificado la PR #38 (head 042c714):

- 33 archivos;
- smoke 71 CHECK a 0;
- tests tests_chf_t578u y tests_chf_t569u en OK.

Punto Resultado Capa fiscal A = −111,75 mn, entre p20 −245,63 y p80 +123,15 → ESTABLE. B = cuenta de la Confederación INYECTA → SIN CONTRADICCIÓN. Mezcla 0,15 → ESTABLE. Régimen general NEUTRAL. F3 y F4 Mismo signo: «net −0.1 bn CHF (drain)». Calendario GMBF los días 8, 15, 22 (364 días) y 29; opcional del 9-dic marcada; horas rellenas; enero con datos. Gráfico de band_position Lado bajo (floor leak) dibujado.

Decisión de Sander

1. method_tag: aprobado. Es la misma regla de la mesa que la era: el reloj empieza en el último cambio de marco. Una lectura hecha con el método viejo no puede votar en la media del nuevo. Pásalo de «propuesta» a «regla común» en el acta: cuando cambia el método de voto de una capa, su reloj se reinicia en esa capa (vale para todas las monedas, cada una en su turno).
2. Fechas de SNB Bills del 24 y del 31-dic. No las derives de la regla «todos los jueves». Tómalas del calendario oficial del SNB (marketoperations.snb.ch, SNB Bills, calendario o anuncios):
   - si el SNB no las lista, retíralas;
   - si las lista, se quedan con su fuente;
   - misma regla que las fechas opcionales de la EFV: en el panel solo aparece lo que una fuente oficial programa;
   - añade un test con las fechas de diciembre según esa fuente.

Entrega

1. Commit en la misma PR #38, con smoke-panel-check en verde y smoke local a 0.
2. Si todo está en verde, tienes vía libre para fusionar la #38 y refrescar el CHF en main.
3. Mide el smoke en main después del refresh.
4. En el informe incluye:
   - sha del merge y del refresh;
   - smoke en main;
   - capa fiscal y régimen en la web /chf/;
   - fechas de SNB Bills de diciembre con su fuente;
   - texto de F3 y F4 en la web.
5. No toques otras monedas.

Lo verificaré yo. Si cuadra, el CHF queda cerrado y la siguiente orden será la apertura del JPY.

(Notas del padre: (a) aplicar la misma regla a todas las fechas de SNB Bills de diciembre y enero si salen de la regla del jueves; solo quedan las que lista la fuente oficial, con URL/documento concreto como fuente. (b) Si marketoperations.snb.ch no carga, probar otras rutas oficiales del SNB; si ninguna es legible, NO retirar ni inventar: PARAR antes de fusionar y reportar URLs y respuestas. (c) Informe: F3/F4 y capa fiscal/régimen leídos de la web desplegada (/chf/ Netlify + raw GitHub), comprobando HTML desplegado idéntico a main.)
