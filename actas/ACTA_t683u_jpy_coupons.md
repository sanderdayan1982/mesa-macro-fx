# ACTA t683u · JPY coupons_jgb_net retenida (stale) y clf_loans_daily

13-dic-2026 (WAT). Rama `t683u-jpy-coupons-event`.

## coupons_jgb_net (nuestro fallo, corregido)
- quality.json (main): status stale, calendar_status stale, último dato 2026-12-01. La serie se declaraba «daily» pero solo tiene dato los días de pago de cupón (ops_jpy: fechas de pago por línea); la regla genérica «edad ≤ 1,5 × periodo» la marcaba stale entre pagos aunque el próximo pago ya consta en jgb_coupons_net_next_4w (13.869 en el JSON).
- Arreglo (ingest/blocks_jpy_v04.py): con próximo pago conocido (jgb_coupons_net_ahead) la serie está al día (status y calendar_status fresh, next_publication = ese pago, nota «serie de eventos»). Sin próximo pago no se fuerza nada. El valor y la fecha no cambian. Test tests_t683u_jpy_coupons_event con entradas fijas.

## clf_loans_daily (por diseño, no se toca)
- El XLSX diario del BoJ (jd20261210.xlsx, leído desde la box) trae la fila «Loans» con las tres columnas en blanco: no hay uso. El código trata la celda en blanco del JPY como sin dato y NO como 0 (ingest/blocks_jpy.py: la regla «celda vacía = sin uso (0)» se aplica a CAD/AUD y excluye explícitamente al JPY). Convertirlo en 0 cambiaría qué entra en CLF_USED / LIQUIDITY_SCARCITY → metodología: necesita a Sander (una línea: «celda en blanco de Loans del BoJ = 0, sí/no»).
