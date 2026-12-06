# ACTA t519u + t520u · CAD · tres arreglos con método (6-dic-2026)

Rama `t519u-cad-metodo` · PR sin fusionar · AUD parado hasta que Sander verifique este PR publicado.
Validación día a día: [`validation/cad_funding_t519u.csv`](../validation/cad_funding_t519u.csv) (`python -m ingest.replay_funding_cad_t519u`).

## t519u · orden
Ningún umbral a ojo: cada corte viene de la definición oficial del BoC o de la distribución de la era en Valet, con `origin` en `config/cad.json`.
1. Prime: comprobación de coherencia con el objetivo.
2. FUNDING STRESS medido contra el objetivo (era desde 30-ene-2025, media 5 d, NORMAL/FRICCIÓN/ESTRÉS/CRISIS, histéresis).
3. Fase del balance según qué activo crece, con fechas de anuncio del BoC.

## t520u · decisiones de Sander aplicadas
- Percentiles: interpolación lineal (`series.percentile_value`, el mismo método del motor).
- Era (n=459 diarios; m5 n=455): diario p80 4,4 · p97 6,26 · máx 12 (31-jul-2026); m5 p70 3,4 · p80 4,4 · p90 5,2 · p97 5,876 (era completa; corte vivo 5,882 con n=454) · máx 7,6 (05-ago-2026).
- (a) CRISIS = solo band_position ≥ 0,5 durante 3 días seguidos. Rama SLF INACTIVA: «sin serie diaria en Valet; V36634 solo semanal».
- (b) Intervención = acción del día dentro de la ventana de 5 días (no el saldo vivo):
  1. OR ejecutada (SPRA_OUT > 0) · ACTIVO.
  2. Repo a plazo con adjudicación mayor que la anterior del mismo plazo (TERM_REPO_RESULTS; 2 semanas / 1 mes / 3 meses) · ACTIVO.
  3. Aviso de mercado del BoC con operaciones adicionales/ampliadas · INACTIVO (texto libre, sin serie diaria verificable).
- (c) Sin mirar adelante (cortes con datos hasta el día anterior). ESTRÉS solo con era ≥ 120 días hábiles; antes máximo FRICCIÓN con era_thin = true (hasta 28-jul-2025: 115 NORMAL, 5 FRICCIÓN). De los 44 días ESTRÉS: 0 antes del mínimo, 44 después.
- (d) El episodio 29-jul→07-ago-2026 sale ESTRÉS y está justificado (3 OR con CORRA aún por encima). La regla no cambia.
- (e) Escenarios L1/L4, alertas corra_stress/corra_watch, puerta de precio del régimen y etiqueta del bloque de tipos leen la misma medida `rates.funding_stress_5d`. Se retira la ventana de 750 días para esta medida; CORRA − depósito y CORRA − objetivo diario quedan como contexto sin nivel. F6 de la narrativa lee la medida nueva.

### Recuento (CSV, reglas t520u)
Nuevo: NORMAL 272 · FRICCIÓN 139 · ESTRÉS 44 · SIN DATO 4. Antiguo: CRISIS 246 · ESTRÉS 64 · FRICCIÓN 135 · NORMAL 14.

### Días ESTRÉS justificados (todos con intervención en la ventana y CORRA por encima del objetivo; las reservas nunca bajaron de 50 mm)
- 03-sep→06-oct-2025: vencimiento de bonos del 1-sep, OR en septiembre y cierre de trimestre; el BoC anunció repos a 2 semanas el 19-sep.
- 04–06-nov-2025: OR del 31-oct, 03-nov y 04-nov.
- 26–30-mar-2026: cierre de trimestre, con intervención.
- 16–20-abr y 29–30-abr-2026: con intervención.
- 30-jun→07-jul-2026: cierre de trimestre.
- 31-jul→07-ago-2026: 3 OR con CORRA aún por encima.

Niveles concretos: 03-dic-2026 FRICCIÓN (m5 4,4, se mantiene por histéresis) · oct-nov-2025: 31-oct FRICCIÓN, 03-nov FRICCIÓN, 04–06-nov ESTRÉS, 07-nov FRICCIÓN · 29-jul-2026 NORMAL, 31-jul→07-ago ESTRÉS.

## Prime
Diferencial oficial 220 pb desde 22-jul-2015. Se retiene si se aparta y el objetivo no cambió en los 7 días previos, sin imputar. Causa: «la fuente publica un valor incoherente con el objetivo (4,45 con objetivo 2,50)».
02-dic 4,45/2,50 → retenida (quality.json) · 25-nov 4,70/2,50 → fresca. Las otras 7 series bancarias no tienen diferencial fijo y no llevan la comprobación.

## Fases
- QE 27-mar-2020 → 31-oct-2021.
- ESTABLE 01-nov-2021 → 24-abr-2022.
- QT 25-abr-2022 → 04-mar-2025.
- REPOSICIÓN desde 05-mar-2025, con hitos 15-oct-2025 (repos a 2 semanas), 16-dic-2025 (letras) y bonos previstos en 2027.

Cada fase lleva el enlace al anuncio del BoC en su origin. Antes: QE (bonos +0,57 % semanal > 0,5); ahora: REPOSICION.

## Verificación
Hay un test nuevo, `ingest/tests_cad_t519u_metodo.py`. El smoke da 29/29 checks con 0 (28 previos + el nuevo) y el test de la regla t514u da 0 marcas. Los validate de las 8 monedas y los tests de las otras monedas salen en verde. No se ha modificado ningún test existente.

## PENDIENTE DE DECISIÓN DE SANDER
- Criterio de aviso de mercado: inactivo por no tener serie diaria. ¿Se carga a mano?
- Rama SLF de CRISIS: inactiva (V36634 solo semanal).
- El criterio de repo a plazo ampliado salta a menudo y filtra poco.
- En quality.json aparecen 10 derivados semanales del balance retenidos por estar viejos (Valet aún no publicó el 02-dic; último dato 25-nov). No lo causa esta rama: es la regla t514u, que funciona como debe.

## t521u · revisión de Sander del PR #21 (6-dic-2026)

### 1 · F6 en español
F6 usa ahora el `nivel` de `rates.funding_stress_5d`: «… (media de 5 días) 4,4 pb (FRICCIÓN) …».
El test `ingest/tests_cad_t521u.py` busca WATCH, STRESS y CRISIS en las narrativas CAD de esta medida. «CRISIS» se escribe igual en español, así que solo se admite cuando el nivel es CRISIS.

### 2 · Suelo de ESTRÉS
Para entrar en ESTRÉS se tienen que cumplir todas estas condiciones:
- media5 > p97 de la era, sin mirar adelante;
- media5 ≥ +5 pb (`funding_stress.stress_floor`, con origin en la banda publicada: depósito = objetivo − 5 desde el 30-ene-2025, comunicado del 29-ene-2025);
- dato del día > p80 de la era (el mismo corte de la víspera);
- intervención en los 5 días.

La histéresis de salida no cambia.

Resultado: ESTRÉS 44 → **34** (NORMAL 272 · FRICCIÓN 149 · SIN DATO 4). El total coincide con el de Claude, pero los días son otros:
- Salen 10 días, del 03-sep al 16-sep-2025:
  - del 03-sep al 09-sep (5 días), por la media5, que va de 2,8 a 4,8;
  - del 10-sep al 16-sep (5 días), que antes solo eran ESTRÉS por histéresis desde el 03-sep. No había intervención en su ventana, así que ya no entran.
- Se quedan los 5 de arrastre (05-nov, 06-nov-2025, 30-mar, 20-abr y 07-jul-2026). Son días con el dato ≤ p80, pero siguen en ESTRÉS por la histéresis de salida (media5 > p90), que la orden deja como está. La regla de entrada no los toca.

Días ESTRÉS:
- 17-sep→06-oct-2025 (13 días);
- 04–06-nov-2025;
- 26–30-mar-2026;
- 16–20-abr y 29–30-abr-2026;
- 30-jun, 02–07-jul-2026;
- 31-jul→07-ago-2026.

El CSV lleva las columnas nuevas `suelo_abs_ok` y `dia_sobre_p80`.

### 3 · Calendario heredado por las derivadas
Con `blocks.inherit_calendar`, la próxima publicación de una derivada es la más tardía de sus orígenes, y la derivada solo pasa a stale si alguno de sus orígenes lo está.

Heredan `boc_weekly_b2` (próxima publicación 2026-12-11):

| Derivada | Orígenes |
|---|---|
| net_liquidity, net_liquidity_wow_pct | total_assets, government_account, reverse_repo |
| reserves_wow_pct | reserves |
| active_drains | government_account, reverse_repo |
| currency_drain | notes_in_circulation |
| reserves_ex_currency_effect | reserves, notes_in_circulation |
| sovereign_bonds / liquidity_repos / notes_in_circulation / bills _wow_pct | su serie |

Heredan `boc_daily_t1`:

| Derivada | Orígenes |
|---|---|
| overnight_minus_deposit_bps | overnight_rate, deposit_rate |
| overnight_minus_policy_bps | overnight_rate, policy_rate |
| band_position | overnight_rate, deposit_rate, bank_rate |
| policy_minus_3m_bps | policy_rate, bill_3m |
| curve_10y_2y_bps | bond_10y, bond_2y |
| corra_dispersion_bps | corra_p95, corra_p5 |
| corra_iqr_bps | corra_p75, corra_p25 |
| funding_stress_5d | overnight_rate, policy_rate |

No heredan, y el motivo:
- fiscal_flow_weekly_valet, 4w y 13w: ya tenían el calendario `boc_weekly_b2` de V36628.
- Diarias de grupos de Valet sin calendario configurado; siguen con la regla diaria genérica y hoy salen frescas:
  - settlement_daily_chg, settlement_5d_chg, settlement_20d_chg;
  - term_repo_*, overnight_ops_net_daily;
  - net_issuance*, rg_am_*;
  - bond_* y tbill_* de holdings, boc_share_*, boc_holdings_*.
- Banca: las *_mom_pct y *_base100 son REFERENCIA mensual (regla t514u). transmission_signal y volume_confirmation son composites.
- band_check, repo_pressure, balance_sheet_phase, *_next_*w y mmt_note: tarjetas o composites, sin serie propia.

Las otras monedas no cambian: `entry()` sigue igual, y `inherit_calendar` solo se llama desde las funciones del CAD.

### 3.3 · Voto y panel
`publish_rule.score_inputs` relaciona cada componente del score con las entradas que usa, y `vote_inputs` las incluye todas:
- central_bank: + net_liquidity, net_liquidity_wow_pct, reserves_wow_pct;
- fiscal: + fiscal_flow_weekly_valet;
- rates: + funding_stress_5d, curve_10y_2y_bps, policy_minus_3m_bps.

Lo comprueba un test, que falla si un componente queda fuera de vote_inputs o si una entrada de voto está en retenidas.

Caso real:
- con ejecución el 06-dic y último dato el 25-nov, las 10 derivadas salen FRESCAS;
- con ejecución el 12-dic sin dato nuevo, salen retenidas con debía publicarse 2026-12-11.

En la ejecución local de hoy, retenidas solo tiene la prime.

### 4 · Decisiones de Sander
- Aviso de mercado: no se carga a mano y queda inactivo.
- SLF: inactiva; solo se reactiva por orden nueva.
- Repo a plazo ampliado: se queda. Con los suelos ya no produce ESTRÉS por sí solo.

Las tres decisiones están anotadas en `config/cad.json` (`decision_t521u`).

### Verificación
- Smoke: 30/30 a 0, con el nuevo `tests_cad_t521u`.
- Regla t514u: 0 marcas.
- validate de las 8 monedas y tests de las otras monedas: en verde.
- Ningún test existente modificado.

## t522u · salida de ESTRÉS (6-dic-2026)

Se baja de ESTRÉS a FRICCIÓN cuando se cumple cualquiera:
- la media de 5 días ≤ p90 de la era (sin mirar adelante), como hasta t521u; o
- el dato del día ≤ p80 de la era (el mismo corte de la víspera que la condición 3 de entrada, t521u).

Origen: lo que mantiene el estado debe ser lo mismo que lo provoca. El resto de la histéresis (FRICCIÓN hasta media5 ≤ p70) no cambia. En `config/cad.json` → `funding_stress.stress_exit`.

Resultado: ESTRÉS 34 → **29** (NORMAL 272 · FRICCIÓN 154 · SIN DATO 4). Caen exactamente los 5 días de arrastre que pedía la orden:
- 05-nov-2025 (diario +2, p80 2,56) y 06-nov-2025 (diario +2, p80 2,6);
- 30-mar-2026 (diario +2, p80 3,04);
- 20-abr-2026 (diario +3, p80 3,4);
- 07-jul-2026 (diario +3, p80 3,8).

El 04-nov-2025 sigue ESTRÉS (diario +4 > p80 2,4). El 03-dic-2026 sigue FRICCIÓN (m5 4,4). El episodio 31-jul→07-ago-2026 sigue ESTRÉS.

Días ESTRÉS que quedan (29):
- 17-sep→06-oct-2025 (13 días: 17–19, 22–26 y 29-sep, 01–03 y 06-oct);
- 04-nov-2025;
- 26–27-mar-2026;
- 16–17-abr y 29–30-abr-2026;
- 30-jun, 02–03 y 06-jul-2026;
- 31-jul→07-ago-2026.

Test nuevo: `ingest/tests_cad_t522u.py` (04-nov ESTRÉS, 05-nov FRICCIÓN).

**Bloqueo, sin tocar el test:** `ingest/tests_cad_t521u.py` sigue exigiendo 34 días de ESTRÉS. Con la regla nueva son 29, así que ese test falla. La regla de la mesa prohíbe modificar un test existente sin orden expresa, así que no lo he cambiado. El smoke no puede quedar a 0 hasta que Sander autorice actualizar esa cifra a 29.

## t523u · cifra del test t521u (6-dic-2026)

Orden expresa de Sander: en `ingest/tests_cad_t521u.py` el número esperado de días de ESTRÉS pasa de 34 a 29, con un comentario que remite a t522u. Nada más del test cambia. La cifra 34 era correcta con la regla de t521u; el 29 es la consecuencia de la salida de ESTRÉS aprobada en t522u.
