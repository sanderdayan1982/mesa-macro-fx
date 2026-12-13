# ACTA t683u · tests_aud_t592u con cifras fijas sobre dato vivo

13-dic-2026 (WAT). Rama `t683u-aud-t592u-live-figures`. Mandato t683u: actualizar tests del código que se arregla, sin cambio de metodología.

- Al volver a publicar el AUD (run 49107672655, tras #67 y #68) la semana del dato pasó del 2-dic al 9-dic y tests_aud_t592u (cifras de la semana del 2-dic fijadas en el boletín vivo) se puso rojo en main: «boletín ES/EN sin el desglose».
- Regla t634u: un test sobre dato vivo no fija cifras. Ahora las cifras esperadas salen de components_weekly del propio JSON en la fecha de la serie (saldo fiscal puro, gestión de deuda, día de la semana) y se comparan con las del boletín (tolerancia 0,006 mm/bn). Comprobado que el test falla si se altera una cifra.
- El resto del test (conciliación de 18-nov, 25-nov, 2-dic con history/) no cambia. Sin cambio de cálculo, texto ni voto.
