[t594u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — JPY t594u — la fórmula del saldo fiscal puro es la misma en AUD y JPY (8-dic-2026)

No hay diferencia de fórmula. Las dos monedas hacen lo mismo:

saldo fiscal puro = flujo del Tesoro hacia las reservas − emisión neta al sector privado (las dos con el signo de la mesa: − = drena)

Moneda Flujo del Tesoro (− = drena) Emisión neta (− = drena) Saldo fiscal puro AUD, semana al 2-dic −Δcaja = −8.190 +3.564 (vencieron más Notes de las emitidas: inyecta) −8.190 − (+3.564) = −11.754 JPY, 4-dic factor Tesoro = −37.400 −19.998 (emisión: drena) −37.400 − (−19.998) = −17.402

En los dos casos se resta la emisión neta con su signo. En el AUD parece que «suma» porque esa semana la emisión neta era positiva (inyectaba). Comprobación: flujo = saldo puro + emisión → AUD −11.754 + 3.564 = −8.190 ✓ · JPY −17.402 + (−19.998) = −37.400 ✓.

Decisión

1. treasury_ex_issuance_daily está bien (−17.402 en 100 millones = ¥−1,74 tn el 4-dic). Se queda con la etiqueta «Fiscal flow ex financing», como ya la has puesto.
2. fiscal_ex_debt_daily (−57.398) no puede ser el saldo puro: −57.398 = −37.400 + (−19.998), es decir, suma la emisión al factor en vez de restarla. Cuenta la emisión dos veces, el mismo error que la serie vieja del AUD. Dime:
   - de dónde sale;
   - si vota o se muestra en algún sitio (panel, boletín, F1–F7);
   - si es un error, corrígela o retírala, con test de conciliación (factor = saldo puro + emisión neta, 0 sin explicar).
3. Añade ese mismo test de conciliación a treasury_ex_issuance_daily.
4. Corrige el §14 del acta con esta explicación.

Sigue sin merge hasta mi revisión.
