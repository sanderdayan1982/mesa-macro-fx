[t590u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]

<!-- Numeración: la orden es la t591u de Sander; en la numeración de ENZO llega como t590u. Esta rama ejecuta solo los puntos 2 y 3 (AUD). El punto 1 (generador común del boletín de las 8 monedas) va aparte, cuando main esté en verde. -->

ORDEN ENZO — t591u — boletín de las 8 monedas + AUD (7-dic-2026)

Va después de la t590u (main en verde primero).

1. El boletín de agent.json falla igual en varias monedas: arréglalo para las 8 de una vez

Los especialistas han visto el mismo tipo de fallo en tres monedas; yo lo he comprobado en main:

Moneda Fallo CAD «emisión neta… C$+3,73 mm, drena» con net_issuance = −3.732; fecha del Tesoro 25-nov con la fiscal ya al 2-dic (t589u) AUD cb_message: «El RBA drena liquidez», pero cb_direction = INJECTION. treasury_message: «emisión neta en 5 sesiones: sin dato», pero fiscal.json da −4.681,9. F4: «neta +4,7 mm», con signo contrario a fiscal.json (− = drena). JPY Compras del BoJ con fecha vieja y formato «¥17.180,0 bn» (arreglado en la #40)

No lo arregles moneda a moneda: corrige el generador común del boletín y aplícalo a las 8. Reglas (todas con test por moneda):

1. Un neto, un signo: el signo de cada neto en el boletín, F1–F7 y el panel es el de su JSON (− = drena).
2. El verbo sale de la dirección: «inyecta», «drena» o «neutral» se toman de cb_direction y treasury_direction, nunca de un cálculo propio del texto. Test: el verbo y la dirección coinciden.
3. «Sin dato» solo si el JSON no tiene el dato: si la serie existe y es fresca, se cita.
4. El dato más fresco de cada capa, con su fecha.
5. Formato bn/tn (o mm en CAD y AUD) con la misma regla en el boletín y en el panel.

Las golden de los 8 boletines cambiarán a propósito: dime la lista exacta antes de regenerarlas.

2. AUD: la serie que vota en la capa fiscal puede contar dos veces la emisión

La capa fiscal del AUD vota con fiscal_flow_z (hoy −0,74), y esa z sale de fiscal_flow_net_approx (−4.626 al 2-dic). Según el especialista, esa serie suma −Δcaja del Gobierno + emisión neta, pero la caja del Gobierno en el RBA ya incluye el efectivo de la emisión (su propia nota lo reconoce). Si es así, la emisión cuenta dos veces y el voto fiscal sale inflado hacia el drenaje.

- Demuéstralo con la fórmula del código y una semana conciliada: la del 2-dic, con caja +8.190, emisión de la semana y vencimiento de Treasury Notes de 9.500 del 27-nov.
- Si hay doble conteo:
  - corrige la serie, con la misma regla de la mesa: la emisión neta cuenta como drenaje, una sola vez;
  - recalcula la z con la era;
  - dime cuántos días cambia el estado fiscal y el régimen;
  - aplica method_tag (el reloj de la capa se reinicia);
  - PR sin merge y me lo traes antes.
- Si no hay doble conteo, explícalo con la conciliación y cambia la nota de la serie para que no vuelva a confundir.

3. AUD: separar los vencimientos del RBA en AGS de los de semis

Hoy rba_bond_holdings_change_month junta AGS (Commonwealth) y semis (estados). Los vencimientos de AGS en manos del RBA son la pieza «QT del banco central dentro del Tesoro»; las ventas y vencimientos de semis son drenaje directo del RBA.

- Sepáralos en dos series con la fuente del RBA (tabla A3.1 o la que corresponda), como contexto y sin voto.

Entrega

- PRs sin merge, con smoke-panel-check en verde y smoke local a 0.
- En el informe incluye:
  - el boletín de las 8 monedas antes y después;
  - la demostración del punto 2 con la semana del 2-dic;
  - las dos series del punto 3.
