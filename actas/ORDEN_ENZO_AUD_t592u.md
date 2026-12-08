[t592u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — t592u — respuesta a t590u (JPY) y t591u (AUD) (7-dic-2026)

JPY, PR #40

Bien:

- golden solo del boletín JPY;
- dos series de QT de contexto;
- conciliación cerrada;
- festivos 2024–2025 completados con test;
- «mei» archivados.

Cuando entre la #41 (CAD), haz merge de main en la #40 y pásame el smoke-panel-check en verde. No la fusiones: la reviso yo.

AUD, PR #42

Buena demostración: el voto fiscal sale solo de −Δcaja (z −0,742 de −8.190) y no cuenta dos veces la emisión. La serie fiscal_flow_net_approx sí la cuenta dos veces (−4.626 = −11.754 + 2 × 3.564), pero no vota.

Decisión: redefinirla, no retirarla.

- Pasa a ser «Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)», con su *_es: −Δcaja − emisión neta de la semana. Con la semana al 2-dic: −11.754.
- Es justo la pieza 1 (saldo fiscal puro) que piden los especialistas. Va de contexto, sin voto (el voto sigue con −Δcaja, decisión de Sander).
- La semana debe cuadrar con 0 sin explicar, con test.
- Recalcula sus versiones de 4 y 13 semanas con la fórmula nueva y cambia la nota.
- En el boletín del AUD, en la línea del Tesoro, añade el desglose: «saldo fiscal puro −11,75 mm · gestión de deuda +3,56 mm (semana al 2-dic)».
- Series AGS / semis de la A3.1: bien. Pon votes: false explícito en las dos.
- Arregla también el calendario rba_monthly_m1: la A3.1 salió el 1-dic, no el 31-dic. Test: la fecha de publicación de la A3.1 coincide con la del RBA.

PR #42 sin merge hasta que la revise.

Para las demás monedas (dentro del generador común del boletín, t591u punto 1)

Allí donde el panel ya tenga caja del Gobierno y emisión neta en la misma frecuencia (CAD con el RG y la emisión; NZD con el flujo fiscal semanal; CHF con la cuenta de la Confederación mensual y la emisión del mes; JPY con treasury_ex_issuance_daily), propón la misma serie de contexto «Fiscal flow ex financing», con su conciliación.

- No la implementes sin mi visto bueno, moneda a moneda.
- Dime en cuáles se puede con datos publicados y en cuáles no.
