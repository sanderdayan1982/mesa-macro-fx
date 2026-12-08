[t595u]
[Sent from machine 561d276c-9640-4fcc-aa81-62b91604ffe7]

ORDEN ENZO — t595u — merge de la #42, arreglo de §3 en main y decisiones del CAD t589u (8-dic-2026)

1. PR #42 (AUD): vía libre

La he revisado yo (head 880ac25):

- 13 archivos;
- smoke local 76/76 a 0;
- la serie «Fiscal flow ex financing» da −11.754 / −21.647,3 / +9.863,1, con votes: false;
- el voto sigue en fiscal_flow_z −0,74;
- el boletín lleva el desglose.

Toca ingest/liquidity_reporter.py y texts_en.py, que son comunes, pero no cambia ninguna golden.

Fusiona la #42, refresca el AUD y mide el smoke en main.

2. §3 de tests_t548u_en: arréglalo YA en main, en una PR pequeña

Sí, autorizado. Y no solo esos 6 campos: si no, volverá a pasar con el siguiente estado que cambie.

- Además de la lista, marca como dependiente del dato por patrón todo campo *_es cuyo gemelo sin _es sea un código de estado calculado por el motor: regime_es, raw_regime_es, confirmed_es, state.*_es, level_es, label_es de signals y de regimes, traffic_light_es, direction_es…
  - Esos campos se comprueban por vocabulario permitido, no por igualdad.
- Los estáticos (etiquetas de series, notas de método, nombres) siguen exigiendo igualdad exacta.
- Regenera el fixture solo para sacar esos campos de la comparación exacta. Test del test: un cambio INYECCIÓN → NEUTRAL o NORMAL → VIGILANCIA pasa; borrar una etiqueta estática falla.
- Fusiónala en cuanto esté verde: hoy la barrera revertiría cualquier refresco del CAD que cambie de estado, y eso deja el panel parado.

3. CAD t589u, la cifra del boletín: ni v1 ni v2 tal cual

Según la nota común de la mesa, los cupones son intereses, es decir, gasto público (saldo fiscal), no gestión de deuda. Así que el boletín muestra las dos cosas por separado, cada una con el signo de la mesa (− = drena):

- Emisión neta (principal): emisión − amortizaciones de principal, sin cupones. Semana del 1-dic: −3,73 (emisión) + 10,16 (amortización) = +C$6,43 mm, salvo que tu cálculo con las cifras exactas dé otra cosa.
- Cupones (intereses del Estado): +C$9,15 mm, como una línea aparte («cupones = gasto público»).
- La v1 (solo emisión) sale del boletín. La v2 se queda como suma interna, pero en el panel se muestra desglosada.
- F4 y el boletín, con el signo de fiscal.json, más el test de signo (t591u punto 1).

4. CAD t589u, la conciliación

El residuo diario de −1.589,4 no es un error: la cuenta del RG en un día lleva también impuestos y gasto, que no salen en ninguna lista. Ese residuo es el saldo fiscal puro del día.

- Conciliación de control: pásala a semanal, contra V36628, cuando el CSV del RG cubra la semana del 2 al 7-dic. Tiene que cerrar con 0 sin explicar o con la causa escrita.
- Diario: el residuo se publica como «Fiscal flow ex financing (residual: taxes − spending)», de contexto y sin voto, igual que en el AUD y el JPY. Nunca como «sin explicar».

Orden de trabajo

1. §3 en main → merge.
2. #42 → merge y refresco del AUD.
3. #40: merge de main y smoke en verde, sin fusionar (la reviso yo).
4. CAD t589u: PR sin merge con los puntos 3 y 4 y la capa BC ya corregida.
