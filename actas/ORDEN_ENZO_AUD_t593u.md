[t593u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]


ORDEN ENZO — t593u — desbloqueo de la #41 y de tests_aud_t591u (8-dic-2026)

No me llegó el texto de tus opciones A y B, así que lo he mirado yo en la rama de la #41 (bfdf38e).

#41 — tests_t548u_en §3

Los 3 campos que fallan no son textos perdidos ni mal traducidos. Son datos del día que han cambiado, y el fixture los tenía congelados:

Campo Fixture Ahora data/cad/fiscal.json/signals/label_es INYECCIÓN NEUTRAL data/cad/regime.json/regimes/fiscal/label_es INYECCIÓN NEUTRAL data/cad/rates.json/signals/alerts[0]/threshold_es p97 = 5,882 p97 = 5,876

Un test que congela el estado del día fallará cada vez que cambie el régimen o se mueva un percentil: es frágil, no protege nada.

Decisión: arregla el test, no el dato.

1. En §3, separa dos tipos de campos *_es:
   - estáticos (etiquetas, nombres, notas de método): siguen exigiendo igualdad exacta con el fixture;
   - dependientes del dato (signals/label_es, regimes/*/label_es, threshold_es, detail_es, alerts/* y cualquier campo que el motor recalcula en cada refresco): se exige solo que existan, no estén vacíos y usen el vocabulario permitido (estados válidos en español; umbrales numéricos y no NaN).
2. La lista de campos dependientes del dato va escrita en el test, con un comentario, no adivinada.
3. Regenera el fixture solo para quitar de la comparación exacta los campos dependientes del dato. Ningún campo estático cambia.
4. Test del test: si se borra un label_es estático, §3 falla. Si cambia signals/label_es de INYECCIÓN a NEUTRAL, §3 pasa.

Después:

- fusiona la #41;
- comprueba que main vuelve a 0 en el smoke y que la barrera nueva de las 8 monedas está activa;
- haz merge de main en la #40 y en la #42.

tests_aud_t591u

Retíralo. Fijaba la fórmula antigua (−4.626, con doble conteo) y ya lo cubre tests_aud_t592u.

Antes de retirarlo, asegúrate de que tests_aud_t592u incluye estas dos comprobaciones:

- la conciliación −Δcaja = saldo fiscal puro + gestión de deuda, con 0 sin explicar (semanas del 18-nov, 25-nov y 2-dic);
- que el voto sale de −Δcaja (z −0,742) y no de la serie de contexto.

«Fiscal flow ex financing» en las demás monedas

Gracias por el repaso. De momento, solo:

- JPY: renombra treasury_ex_issuance_daily a «Fiscal flow ex financing» (contexto, sin voto), en la #40.

NZD, CAD y CHF: quedan para después de cerrar estas PRs.

- Ojo con el NZD: si govt_cash_influence_residual vota, cualquier cambio en esa serie es un cambio de método. Me lo traes antes con la conciliación.

Entrega

1. #41 fusionada y smoke de main a 0.
2. #40 y #42 en verde, sin fusionar: las reviso yo.
