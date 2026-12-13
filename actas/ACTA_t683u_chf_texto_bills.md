# ACTA t683u · texto CHF del boletín (SNB Bills sin dato)

13-dic-2026 (WAT). Rama `t677u-p4d-chf-bills-text`. Mandato t683u (Sander 13-dic 13:02 WAT): arreglo de texto sin cambio de metodología.

- Antes: «vencimientos semanales de SNB Bills por sin dato (stock …)». Ahora, sin dato: «sin dato de vencimientos semanales de SNB Bills (stock …)». Con dato el texto no cambia.
- Gemelo inglés: el boletín inglés (BUILDERS_EN) existe solo para CAD y AUD; CHF no tiene gemelo en el código, no hay texto inglés que cambiar. Crear un boletín inglés de CHF sería una función nueva, no un arreglo; queda anotado.
- Goldens t548u_identity: sin cambios (el fixture trae dato). Test tests_t683u_chf_bills_text con entradas fijas.
