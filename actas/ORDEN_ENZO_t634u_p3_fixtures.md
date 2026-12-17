# ORDEN ENZO · t634u · punto 3 (recibida 10-dic-2026, de Sander vía Mac 561d276c) — texto literal

3. Los 4 rojos de main: tests que dependen del dato vivo

tests_t595u_cad_fiscal_split, tests_t611u_gbp (469 filas frente a 468) y tests_t611u_iltr_backup fijan cifras del dato publicado. Cualquier revisión o republicación oficial los rompe, aunque el código esté bien. Lo de la GBP, de hecho, es una buena noticia: el BoE ha vuelto a publicar el fichero de ILTR completo (469 filas).

Regla nueva, común a todas las monedas:

- un test que comprueba lógica usa un fichero fijo (fixture) guardado en ingest/fixtures/, nunca el dato vivo;
- los tests de frescura y coherencia sí miran el dato vivo, pero sin cifras fijas.

Qué hacer:

1. Pasa esos tres tests a fixtures con el dato del día en que se escribieron. Es un cambio autorizado de tests existentes; ponlo en el comentario: «t634u: de dato vivo a fixture».
2. GBP: con el fichero del BoE completo otra vez, confirma que held_source_regression ya no aparece y que el ILTR sale con boe_xlsx como fuente.
3. tests_chf_t578u (signo del F3/F4 del CHF): dime la causa antes de tocarlo. ¿Es el test común del F4 de la t612u o un cambio del dato? Si es un fallo real del signo, arréglalo con la regla común (− = drena).

Smoke en main: 0 rojos antes de la #54.
