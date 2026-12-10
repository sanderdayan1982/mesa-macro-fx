# ACTA t634u p2 · CAD: emisión neta del 3-dic, −5.000 → −500 · 10-dic-2026

Orden: `actas/ORDEN_ENZO_t634u_p2_CAD_emision.md` (de Sander, 10-dic-2026).

## 1. Cifra real: −500 (C$ millones). El −5.000 era el valor incompleto
`net_issuance_private_v2_daily` del 3-dic = −emitido privado + vencimientos netos (bonos + letras) + cupones netos + recompras.
Fuentes oficiales del Banco de Canadá (Valet, lectura del 10-dic ~22:00 WAT):
- Emisión del 3-dic: bono a 5 años `CA135087V434`, subasta 2-dic, liquidación 3-dic, 5.000, compra del BoC 0 → −5.000
  (grupo `AUC_BOND_RESULTS`).
- Vencimiento del 3-dic: letra de gestión de caja (CMB) `CA1350Z7FU32`, subasta y emisión 27-nov, 6 días, vto 3-dic, 4.500, compra del BoC 0 → +4.500
  (grupo `AUC_TBILL_C_RESULTS_DETAILS`). En circulación según `GOC_OUTSTANDING`: 4.500 el 27-nov, 30-nov, 1-dic y 2-dic; ausente el 3-dic.
  La página de tenencias del BoC no tiene esa ISIN (0).
- Otros vencimientos o cupones liquidados el 3-dic: ninguno (`bond_redemptions_net_daily` y `bond_coupons_net_daily` valen 0; sin recompras).
- Total: −5.000 + 4.500 = **−500**. Un ×10 exacto por casualidad: no hay error de unidades ni de lectura.

## 2. Causa del cambio (−5.000 → −500, refresco del 10-dic 21:47 WAT)
Fuente y lectura estaban bien; cambió qué foto de `GOC_OUTSTANDING` se usa para el 3-dic:
- `net_daily_history` toma, para cada día d, la última foto con as_of ≤ d. La foto del 3-dic ya no trae lo que vence ese mismo día, así que el 3-dic se calculó sin el vencimiento de 4.500 (−5.000).
- `_merge_outstanding_archive` guarda solo la última foto de cada mes: al llegar la del 8-dic sustituyó a la del 3-dic, y el 3-dic volvió a leerse con la del 30-nov, que sí trae la CMB → −500.
- La CMB no figura en `AUC_TBILL_RESULTS` (es otro grupo, `AUC_TBILL_C_*`), por eso `issued_private` no la ve: ver §5.
- `history/cad/issued_private.csv` (5.000 el 3-dic) y `matured_private.csv` no cambiaron; la diferencia viene solo de `tbill_maturities_net_daily`.

## 3. Anotación (opción «−500 es la buena»)
`data/cad/revisions.json` y `logs/cad/revisions.json`: entrada nueva `net_issuance_private_v2_daily` · 2026-12-03 · −5.000 → −500 · Δ +4.500 · fuente (los tres grupos Valet y la página de tenencias) · regla `t634u_derived_recompute` · nota ES/EN. Es un recálculo derivado, no una revisión del dato publicado por el Banco de Canadá; así consta en la nota. No se toca ningún test, golden, config ni código.

## 4. Voto y régimen: no cambian
Mismas entradas, mismo momento (10-dic ~22:05 WAT, con red), copia A = valor antiguo −5.000 (ruta de lectura antigua reproducida) y copia B = valor actual −500:

| Capa | A (−5.000) | B (−500) |
|---|---|---|
| Banco central | GREEN · 1,01 | GREEN · 1,01 |
| Fiscal | YELLOW · −0,105 | YELLOW · −0,105 |
| Banca | YELLOW · 0,0 | YELLOW · 0,0 |
| Tipos | GREEN · 1,25 | GREEN · 1,25 |
| Régimen | NEUTRAL · YELLOW · 0,746 | NEUTRAL · YELLOW · 0,746 |

De los 13 JSON, solo cambia `fiscal.json/derived/net_issuance_principal_5d` (tarjeta de principal a 5 días: 6.821,795 → 11.321,795 en la ventana del 1-dic y `change_abs` 5.000 → 500). Es solo de presentación (t595u: «nothing here votes»). A y B tienen el mismo hash de `daily_log`. as_of de las capas: banco central, fiscal y régimen 2-dic · banca 9-dic · tipos 10-dic.

## 5. Hallazgo aparte (NO se corrige aquí; fuera de la orden)
El emitido de `v2` sale de `AUC_TBILL_RESULTS` y `AUC_BOND_RESULTS`; las CMB (`AUC_TBILL_C_RESULTS_DETAILS`) no se leen como emisión, pero su vencimiento sí entra por `GOC_OUTSTANDING` cuando la CMB está viva en una foto mensual. Resultado: asimetría. La CMB `CA1350Z7FU32` (emisión 27-nov, −4.500) falta el 27-nov, y su vencimiento (+4.500) ya cuenta el 3-dic. Neto de la semana correcto, reparto diario no: el 27-nov sale 0,0 en vez de −4.500. Las CMB que nacen y vencen entre dos fotos mensuales no entran por ningún lado (neto 0, pero sin timing). Arreglo propuesto, en otra orden: leer `AUC_TBILL_C_RESULTS_DETAILS` como emisión (con `AUC_TBILL_C_BOC_PURCHASE`) y como vencimiento, y no depender de la foto mensual para los vencimientos de letras.
