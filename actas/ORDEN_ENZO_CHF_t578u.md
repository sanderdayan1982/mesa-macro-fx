# ORDEN ENZO — CHF t578u — cierre definitivo del CHF (7-dic-2026)

(Texto literal del mensaje de Sander, id pt578u)

He verificado yo t576u/t577u en main 13f3f8f:

- smoke 70/70 a 0;
- tests CHF 20 OK;
- web /chf/ con band_position NORMAL 0,03.

Quedan cinco puntos para cerrar el CHF. Los he comprobado yo en data/chf y en los calendarios oficiales de la EFV. Son una sola PR, sin merge.

1. Gráfico de band_position: faltan las líneas del lado bajo

Hoy solo dibuja WATCH_high 0,17 y STRESS_high 0,33. Añade:

- FLOOR LEAK WATCH 0.00
- FLOOR LEAK −0.17

Ambas se derivan de los offsets en tiempo de ejecución, igual que las del lado alto. Aplica el mismo estándar de gráfico de siempre.

2. F4 usa el signo contrario a F3

- F3 dice «net issuance to the private sector … −0,1 mm (− = drain)».
- F4 dice «gross 0,4, maturities 0,3, net +0,1 mm».

Es el mismo flujo de la semana al 4-dic (447,15 liquidado − 335,4 vencido) con dos convenciones de signo distintas.

Unifica con la de F3, que es la regla de la mesa: neto al sector privado, − = drena. F4 debe decir «net −0.1 bn CHF (drain)». Esto vale para el texto en inglés, para el *_es y para cualquier otro sitio que pinte ese neto (agent.json, panel, boletín).

Añade un test: el signo del neto en F3 y en F4 es el mismo.

3. La parte A de la capa fiscal no mide un flujo

Hoy la parte A sale de la variación, con signo invertido, de la cobertura de las subastas de letras de 80–100 días (components.direction = 0,997 a 1-dic). Eso marca INYECTA.

Pero la cobertura de una subasta es demanda o precio, no dinero que entra o sale de las reservas. El flujo real de la semana drena: emisión neta −111,75 mn, 4 semanas −237,81 y 13 semanas −951,26. El especialista lo detectó y no usó la capa. Tiene razón.

Por la regla MMT de la mesa, la capa fiscal mide flujos Tesoro ↔ sector privado, igual que en NZD y AUD:

- Parte A (semanal): emisión neta al sector privado de semanas completas (net_issuance_private_weekly), con el signo de la mesa (− = drena).
  - Aplica semana fija, partial_week + sessions; una semana incompleta no vota.
  - Mantén la tabla de conciliación con 0 sin explicar.
- Bandas: p20/p80 de la era desde el 20-jun-2025 sobre esa serie. Mismo método aprobado en t572u; solo cambia la serie.
- Parte B (mensual): se queda la cuenta de la Confederación en el SNB (su bajada inyecta, porque pasa de UEB a GI). Sigue con CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO.
- La cobertura de las subastas queda como tarjeta de contexto (demanda): no vota.
- El origin debe decir «sustituye a la cobertura de letras (t572u) porque no es un flujo; t578u». En el acta, la misma nota.

En el informe necesito:

- p20 y p80 de la serie nueva;
- el estado de la capa con datos al 4-dic (A, B, mezcla 0,85/0,15 y flag FISCAL_DIVERGENTE si sale);
- el régimen resultante.

Si el régimen cambia, dilo en la primera línea.

4. Calendario fiscal incompleto

Comparado con CHF_13b/13c (calendarios oficiales EFV 2026):

a. Subasta opcional de bonos del 9-dic (11:00 Zurich): no aparece.

- Ponla como «Confederation bond auction — optional date, EFV confirms the day before».
- Cuando la EFV publique el anuncio de la víspera, pasa a confirmada con los bonos y la fecha de liquidación.
- Si no hay anuncio el 8-dic, se retira.
- Regla general para todas las fechas opcionales de la EFV.

b. GMBF del 22-dic (364 días, liquida el 24-dic): falta en scheduled_mmdrc_auctions. Parece que el filtro de 80–100 días, pensado para la serie de rendimiento a 3 meses, se aplica también al calendario.

- El calendario debe incluir todas las subastas de GMBF, sea cual sea el plazo.
- El filtro solo se queda en mmdrc_3m_auction_yield.

c. time_local vacío:

- subastas de letras de la Confederación: «10:30–11:00 Zurich»;
- subasta de SNB Bills: «11:00–11:30 Zurich».

d. Añade los calendarios 2027 de la EFV (publicados el 16-nov-2026: https://www.efv.admin.ch/de/daten-publikationen) para que enero no quede vacío.

e. Tests:

- las fechas de GMBF de diciembre coinciden con el PDF oficial (1, 8, 15, 22 y 29-dic);
- la fecha opcional aparece marcada como opcional.

5. Regla común (déjala escrita en el acta para el resto de monedas)

- Un neto de flujo fiscal se publica con una sola convención de signo en todo el panel.
- Ninguna capa de flujo vota con una variable de demanda o de precio.

Entrega

- PR sin merge.
- Smoke a 0, smoke-panel-check en verde y goldens sin cambio, salvo lo que toque este punto. Si cambian, lista cuáles y por qué.
- En el informe:
  - diff de config;
  - el estado nuevo de la capa fiscal con sus números;
  - captura del texto de F3 y F4;
  - las fechas del calendario 8–31-dic;
  - archivos y tests tocados.
- No toques otras monedas.

Lo verificaré yo antes del merge. Con esto el CHF queda cerrado y pasamos a JPY.
