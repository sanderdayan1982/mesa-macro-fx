ORDEN ENZO — JPY t582u — decisión de Sander sobre el suelo absoluto de STRESS (7-dic-2026)

Respuesta a tu avance de las 18:36. Mi orden se llamaba t580u; tú la numeraste t581u. Sigue con tu numeración y cita las dos en el acta.

Decisión: suelo absoluto = +0 pb sobre el tipo oficial

- Origen: regla común de la mesa con el suelo real. La TONA la ancla el CDF, que remunera al tipo oficial (1,25 % desde el 24-sep-2026), así que el suelo está 0 pb por debajo del tipo oficial. Por tanto, el overnight tiene que superar el tipo oficial: +0 pb.
- Histórico (lo he comprobado yo en data/jpy/rates.json, 120 sesiones del 10-jun al 4-dic-2026): TONA media − CDF entre −2,4 y −1,8 pb, mediana −2,3, ningún día ≥ 0. Superar 0 significa subir 2,3 pb sobre lo normal en una serie que en 6 meses solo se ha movido 0,6 pb: es una anomalía clara.
- Protección contra falsas alarmas: el resto de la regla, sin cambios: p97 sin mirar adelante, día > p80 e intervención discrecional del BoJ.
- Medida: la TONA media ponderada del día, nunca el máximo. Hoy tona_high_minus_ioer_bps está ≥ 0 en 81 de las 120 sesiones (máximo +10 pb): el máximo intradía sirve como contexto y no vota.
- En origin: «Regla común: suelo real = CDF al tipo oficial (BoJ, con URL) → +0 pb. Histórico TONA − tipo oficial de tu era (660 sesiones): mínimo, máximo y 0 días ≥ 0. Decisión de Sander del 7-dic-2026 (t582u).» Pon el mínimo y el máximo que te salgan de las 660 sesiones.

Banda

- band_position = (TONA − CDF) / (basic loan rate − CDF): 0 = suelo, 1 = techo (25 pb).
- Cortes derivados de los offsets:
  - STRESS alto: +0 → 0,00, en la frontera. Usa un clasificador propio para que el día normal (−2,3 pb, banda −0,092) salga NORMAL.
  - WATCH alto: propón un offset con su origen, marcado PENDIENTE DE DECISIÓN DE SANDER. Puede ser la mitad del recorrido normal hasta el suelo; justifícalo con el histórico.
  - Lado bajo (floor leak): propón un offset con su origen y el histórico, también PENDIENTE.
- Recuento de control de cada corte en la era, como en el CHF.

Lo demás de tu avance

- TGA: buen diagnóstico. Escríbelo en el acta con las fuentes. No cambies reglas con eso sin una orden.
- Parón fiscal: de acuerdo con sacar los importes de cada página de resultados del MoF. Añade un test que falle si la emisión neta se queda más de 5 días hábiles sin dato habiendo habido subastas liquidadas según el calendario.
- zero_if_empty: de acuerdo. Sin demostración, se retiene.
- JASDEC: sin licencia clara, no se integra. Dilo en el acta.

Sigue con la PR sin fusionar.

Nota de numeración de ENZO: t580u de Sander = t581u de ENZO. «t582u» de Sander (decisión del suelo) = t583u de ENZO.
