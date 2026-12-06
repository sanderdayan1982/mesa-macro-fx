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
