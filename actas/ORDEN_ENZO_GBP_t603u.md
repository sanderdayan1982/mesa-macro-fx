ORDEN ENZO · GBP · t603u · PR #47 · 8-dic-2026 (mensaje t605u, 13:37 WAT)

He comprobado la #46 en main por mi cuenta y la doy por buena:

- smoke de 89 CHECK, todos a 0;
- capas: BC INJECTION 0,85 (2-dic), Fiscal NEUTRAL 0,15 (2-dic), general NEUTRAL;
- OSF a 4,15;
- financiación neta −4.651,97 M£ como contexto;
- /gbp/ en vivo: 7 pestañas sin STALE, UNAVAILABLE, undefined ni NaN, con la etiqueta de cálculo propio, la tabla de control y la nota de comisión.

Contesto a tus dos decisiones de la PR #47.

1. Calendario del Weekly Report del BoE

Tienes razón y yo me equivoqué: el BoE publica el jueves, al día siguiente del miércoles del dato. Por ejemplo, la edición del 18-nov salió el 19-nov y la del 2-dic salió el 3-dic. El caso del 31-dic-2025, publicado el 8-ene, es una excepción por las fiestas, no la regla.

Qué hacer:

1. Fecha esperada = el día hábil inglés siguiente al miércoles del dato (normalmente el jueves). Usa el calendario de festivos de Inglaterra y Gales y la tabla de excepciones de Navidad y Año Nuevo del BoE, en config.
2. Una serie semanal pasa a stale si llega la fecha esperada + 1 día hábil y no hay dato. Esto vale para las reservas, el residuo del Exchequer y el resto del Weekly Report.
3. Añade tests con las ediciones del 18-nov (publicada el 19-nov), el 2-dic (publicada el 3-dic) y el 31-dic-2025 (publicada el 8-ene).
4. Explícame una cosa: si la edición del 2-dic salió el 3-dic, ¿por qué main seguía con datos del 25-nov hasta el refresco de hoy? ¿Era el código viejo de main, una descarga fallida o el filtro de frescura? Quiero la causa, no solo el arreglo.

2. Página de captcha del DMO en logs/gbp/raw/

Deja de guardarla:

1. Cuando el DMO devuelva la página de captcha o de rechazo, no guardes su HTML. Guarda una sola línea en el log, con la fecha y hora, la URL sin parámetros, el código HTTP, el tamaño, el hash y la palabra «REJECTED». Sin el token y sin la IP.
2. Borra del árbol dmo_d21e_rejected_0.txt y la del D2.2D. No hace falta reescribir el historial.
3. Revisa si alguna otra moneda guarda páginas de rechazo del mismo tipo y dímelo. No las toques.

3. Fusión de la #47

Con los puntos 1 y 2 en verde:

1. Smoke local a 0.
2. Fusiona la #47 y refresca la GBP.
3. Smoke en main.

Pásame:

- los shas;
- el F4 publicado y el valor de la serie, para compararlos;
- la fecha de la capa semanal;
- la respuesta del punto 1.4.

La financiación neta sigue como contexto, sin voto. Como el cálculo propio ya está conciliado, en la próxima orden decidimos si pasa a votar.
