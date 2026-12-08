[t587u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]
ORDEN ENZO — JPY t587u — tres arreglos que salen del primer informe del especialista JPY (7-dic-2026)

El especialista JPY leyó el panel de las 15:05 WAT, anterior al merge de la #39. He comprobado en main 18e1666 cuáles de sus avisos siguen vivos:

- Ya resueltos por la #39: pesos, capa de cartera, emisión del MoF, retenidas en quality.json, umbrales de la TONA, calendario de subastas y compras (45 eventos oficiales, sin «no verificable») y conciliación mensual (ya compara diciembre con diciembre).
- TIBOR: sigue solo para uso interno, como se decidió.

Quedan tres. PR sin merge, como siempre.

1. Boletín de agent.json (liquidity_bulletin)

Incumple la regla 17 (el dato más fresco de cada capa):

- cb_message cita las compras de JGB «liquidado ¥260,3 bn el 2026-11-27», pero hubo compras liquidadas el 3-dic (+¥0,18 tn). Usa la última liquidación con su fecha.
- Formato: «drenaje de ¥17.180,0 bn» debe ser «¥17,18 tn». Regla para todo el boletín: a partir de 1.000 miles de millones, se escribe en billones (tn) con 2 decimales.
- Revisa que la inyección prevista del día salga de la proyección del BoJ del fichero diario y no de otro cálculo. El especialista vio +¥430.000 M en el boletín frente a +¥640.000 M en la proyección del BoJ para el 7-dic.
- Test: la fecha de cada cifra del boletín es la más reciente que hay en su JSON.

2. Crédito de octubre con dos interanuales

En banking.json aparecen loans_yoy_pct = 5,6 % (bancos grandes y regionales, dato publicado) y loans_yoy_pct_calc = 5,16 % (calculado, «all surveyed banks»). Para el lector son el mismo dato con dos valores.

- Vota y se muestra solo el publicado (5,6 %), con su ámbito en la etiqueta.
- El calculado:
  - sale del panel y del boletín si no aporta nada;
  - si se queda, va como contexto, con el ámbito exacto en el nombre («incl. shinkin»), y la diferencia se explica en el acta.

3. Atribución del QT dentro del factor Tesoro (PENDIENTE DE DECISIÓN DE SANDER)

El especialista tiene razón con JPY_10 (Market Operations in Fiscal 2025): el factor «Treasury funds and others» en bruto incluye el pago al BoJ de sus JGB que vencen. El Gobierno los paga con deuda nueva colocada en el mercado, y ese drenaje es en realidad el QT del BoJ. En el año fiscal 2025 el factor fue −89,7 billones en bruto y −8,5 billones sin ese efecto.

Hoy el panel lo atribuye todo al Tesoro (el boletín dice «el Tesoro drena ¥3,74 tn» el 4-dic).

Propuesta, con datos y marcada PENDIENTE:

- Serie nueva del BC: «BoJ JGB runoff (redemptions of BoJ-held JGBs − purchases)», diaria, − = drena. Sale del fichero diario del BoJ (desglose de operaciones y factor Tesoro); el método está en JPY_10.
- Serie nueva del Tesoro: «Treasury funds ex BoJ JGB redemptions» = factor bruto + vencimientos de JGB del BoJ, con su conciliación al 0 sin explicar.
- En el informe:
  - cuánto drenaje se movería del Tesoro al BC en los últimos 20 y 250 días hábiles;
  - si cambiaría el estado de alguna capa o el régimen en la era;
  - cómo quedaría el boletín del 4-dic.
- El voto fiscal no cambia sin mi decisión. Ya vota con la emisión neta al sector privado sin las tenencias del BoJ. Di también si la parte de deuda nueva que va a refinanciar al BoJ cuenta hoy como drenaje fiscal, y cuánto pesa.

Entrega

- Una PR sin merge, con smoke-panel-check en verde y smoke local a 0.
- En el informe:
  - el boletín antes y después;
  - el crédito, cómo queda;
  - la tabla del punto 3 con la propuesta.
- No toques otras monedas.
