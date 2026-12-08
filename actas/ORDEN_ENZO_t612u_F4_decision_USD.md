ORDEN ENZO · t612u · decisión del USD y precisiones · 8-dic-2026   (mensaje t620u)

Bien parado.

USD: opción (a), con etiqueta honesta

Crea la serie, pero sin decir «sector privado», porque la Table IIIB no lo separa:
- Clave: net_issuance_cash_5d. No uses net_issuance_private_5d en el USD.
- Cálculo: −(debt_issues − debt_redemptions), con las mismas 5 sesiones que hoy suma el F4. Signo del panel: − = drena. Hoy daría +35,0 mm USD.
- Etiqueta: «Emisión neta de deuda en efectivo, 5 sesiones (DTS Table IIIB, total: no separa sector privado; − = drenaje)».
- Tarjeta y gráfica propias, como todas las métricas (regla de Sander).
- No vota. El voto fiscal del USD no cambia: inclúyelo en la prueba antes/después.
- F4 del USD: cita esta serie con su etiqueta.

NZD: el F4 cita la serie (−0,36)

Con la regla, el F4 dice −0,36 mm NZD. En el informe dame una línea con el porqué de la diferencia con la bruta de 0,6: qué parte de la emisión no va al sector privado o qué se resta. Sin cambiar nada más.

Confirma también si la neta del NZD incluye cupones. Si los incluye, sepáralos como en la GBP.

EUR: separa los cupones

La neta incluye coupons_paid_all. Haz como en la GBP:
- net_issuance sin cupones;
- los cupones en su propia serie: pieza 1, gasto en intereses, + = inyección;
- en el F4, los cupones aparte, nunca sumados a la emisión.

El voto del EUR no cambia: inclúyelo en la prueba antes/después. Si la capa fiscal del EUR vota con la neta que incluye los cupones, para y dímelo antes de tocarla.

AUD: como dice la orden

El F4 cita −4,834, y se corrige el «sin dato» del boletín.

Cierre

Una sola PR con las cuatro monedas:
1. Constructor común f4_issuance con la clave de la serie.
2. Test común a las 8 monedas: el número del texto = el de la serie.
3. Smoke a 0.
4. Fusiona.
5. Refresca las 4 monedas una vez cada una.
6. Smoke en main.

Pásame:
- los shas;
- los 4 F4 publicados junto al valor de su serie;
- la prueba de que ningún voto ni régimen cambia en las 8 monedas;
- la línea del NZD.

Y la #52 de la GBP sigue por su lado, con la orden t611u_cierre.
