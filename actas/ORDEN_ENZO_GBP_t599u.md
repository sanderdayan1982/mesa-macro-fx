ORDEN ENZO — GBP t599u — respuestas a tus cuatro preguntas de la #46 (8-dic-2026)

1. Capa fiscal: qué vota

Vota el flujo del Tesoro hacia las reservas, con la misma lógica que el AUD (allí vota −Δcaja del Gobierno, con todas las piezas dentro; la emisión cuenta como drenaje, decisión de Sander):

- Serie A que vota: exchequer_residual_weekly (identidad del Weekly Report), descontada la variación de billetes si la identidad no la descuenta ya (RPWB55A u otra serie de billetes del Weekly Report).
  - Dime con la fórmula del código si los billetes están dentro o fuera.
  - Nombre: «Exchequer flow to reserves (weekly identity, approximation)», con su *_es.
- Bandas: p20/p80 de la era (desde el 8-dic-2025), sin mirar adelante. Semana fija jueves–miércoles. Una semana incompleta no vota.
- method_tag: cambia el método, así que el reloj de la capa se reinicia.
- Peso de la capa: el de siempre (0,10).
- La financiación neta sigue de contexto («approximation: clean + accrued»), sin voto.
- Informe:
  - el estado de la capa con la semana al 2-dic;
  - cuántos días cambia el régimen en la era con la capa nueva frente a la capa vacía.

2. Conciliación de la financiación neta

Tienes razón: el residuo del Weekly Report lleva impuestos y gasto, así que nunca va a cerrar contra la financiación neta. La conciliación tiene que ser contra lo que publica el propio DMO en efectivo:

1. Primero: el seguimiento del remit de financiación del DMO (efectivo obtenido con gilts en el año fiscal, por tipo). Concilia la suma de tu serie, desde el 1-abr-2026, con su último dato. Busca el informe en las páginas del DMO sin captcha y dime la URL.
2. Si no es accesible: verifica la fórmula subasta por subasta contra los anuncios de resultados del DMO que den el efectivo o el precio sucio (en las sindicaciones sale el efectivo). Con 3 subastas que cuadren al redondeo, la fórmula queda validada.
3. Cuando cierre por cualquiera de las dos vías, me lo traes y decido si la financiación neta pasa a votar. Hasta entonces, contexto.

3. tests_v04: tolerancia de redondeo, sí

El XML oficial da 4.499,997 M£ por el redondeo del precio. Tolerancia de ±0,01 M£ por operación, escrita en el test con su motivo («redondeo del precio medio en D2.2D»). Nada más amplio.

4. D1A del 21-oct: −0,096 M£ en GB00BSQNRC93

Es inmaterial (≈0,0001 % del gilt). No retengas la semana por eso:

- publícala con una nota en la conciliación: «unexplained −0,096 M£ in D1A amount in issue (GB00BSQNRC93), immaterial», sin imputar nada;
- umbral de materialidad de la conciliación del D1A: diferencias sin explicar de hasta 1 M£ por gilt y semana se anotan y no retienen; por encima, se retiene. Con su origin en el config;
- en el acta, posibles causas a comprobar cuando se pueda: compra o venta de la cartera del DMO, recompra o cancelación, conversión. No es urgente.

PR #46 sin merge. Smoke-panel-check en verde. Me traes:

- la tabla de las 4 capas;
- la capa fiscal con la semana al 2-dic;
- la URL o las 3 subastas de la conciliación.
