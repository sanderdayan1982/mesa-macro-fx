> Lote 1 (26-dic-2026): replay of the Fed vote on Fed operations only (WALCL − ON RRP; Treasury cash out). Same method, fixtures and rule as usd_v03. The sign guard of the Treasury is applied by the engine after these cuts and is not in this file.

# USD — engine v0.3 (era 2022-06-01, 223 semanas; ventanas ancladas a la era; persistencia 7/0 días; regla de acuerdo)


## central_bank — niveles: phase, reserves_status, rrp_status · flujos: fed_operations_band, primary_credit_panic

| peso nivel | p20 / p50 / p80 (puntuación operativa = media 2 s; bruta) | cortes INJ ≥ (salida) / DRAIN ≤ (salida) | INJ / NEUTRAL / DRAIN | balance | cambios · racha media | B 12s: ρ (p boot) · DRAIN−N t · INJ−N t |
|---|---|---|---|---|---|---|
| 1.0 ★ | -0.50 / -0.12 / 0.25 (-0.50 / -0.12 / 0.25) | +0.25 (+0.12) / -0.50 (-0.31) | 26 / 50 / 24 % | 0.24 | 59 · 3.7 | 0.027 (0.761) · 1.92 · 2.31 |
| 0.5 | -0.37 / -0.06 / 0.12 (-0.42 / -0.06 / 0.12) | +0.12 (+0.06) / -0.37 (-0.25) | 25 / 50 / 25 % | 0.25 | 64 · 3.4 | 0.019 (0.833) · 1.06 · 1.98 |
| 0.25 | -0.34 / -0.03 / 0.07 (-0.42 / -0.03 / 0.06) | +0.07 (+0.03) / -0.34 (-0.19) | 25 / 48 / 26 % | 0.25 | 67 · 3.3 | 0.012 (0.887) · 1.18 · 2.00 |
| 0.0 | -0.40 / 0.00 / 0.00 (-0.40 / 0.00 / 0.00) | +0.05 (+0.05) / -0.40 (-0.20) | 15 / 60 / 24 % | 0.15 | 66 · 3.3 | -0.024 (0.780) · 0.68 · 0.96 |

Peso seleccionado: **1.0** — no weight has a bootstrap-significant B at 12 weeks — v0.2 arithmetic kept (1.0); shares are era-relative whatever the weight
Persistencia (peso seleccionado): none → INJ 33 % / DRAIN 24 % / cambios 95 · consecutive_7_0 → INJ 24 % / DRAIN 13 % / cambios 44 · mean_7_0 → INJ 26 % / DRAIN 24 % / cambios 59 · mean_7_7 → INJ 33 % / DRAIN 33 % / cambios 47

## fiscal — niveles: structural_ntf_60d · flujos: daily_surprise

| peso nivel | p20 / p50 / p80 (puntuación operativa = media 2 s; bruta) | cortes INJ ≥ (salida) / DRAIN ≤ (salida) | INJ / NEUTRAL / DRAIN | balance | cambios · racha media | B 12s: ρ (p boot) · DRAIN−N t · INJ−N t |
|---|---|---|---|---|---|---|
| 1.0 ★ | 0.62 / 0.96 / 1.21 (0.54 / 0.97 / 1.28) | +1.22 (+1.11) / +0.61 (+0.81) | 25 / 51 / 24 % | 0.24 | 57 · 3.8 | -0.093 (0.287) · 0.51 · -0.21 |
| 0.5 | 0.40 / 0.68 / 0.88 (0.33 / 0.70 / 0.93) | +0.88 (+0.79) / +0.39 (+0.54) | 25 / 52 / 23 % | 0.23 | 72 · 3.1 | -0.106 (0.171) · 0.45 · 0.08 |
| 0.25 | 0.24 / 0.54 / 0.74 (0.19 / 0.59 / 0.76) | +0.74 (+0.64) / +0.24 (+0.42) | 25 / 51 / 25 % | 0.25 | 81 · 2.7 | -0.113 (0.119) · -0.37 · -1.13 |
| 0.0 | 0.14 / 0.39 / 0.58 (0.03 / 0.45 / 0.62) | +0.58 (+0.49) / +0.13 (+0.27) | 23 / 51 / 26 % | 0.23 | 84 · 2.6 | -0.107 (0.134) · -0.54 · -1.18 |

Peso seleccionado: **1.0** — no weight has a bootstrap-significant B at 12 weeks — v0.2 arithmetic kept (1.0); shares are era-relative whatever the weight
Persistencia (peso seleccionado): none → INJ 26 % / DRAIN 25 % / cambios 77 · consecutive_7_0 → INJ 12 % / DRAIN 15 % / cambios 44 · mean_7_0 → INJ 25 % / DRAIN 24 % / cambios 57 · mean_7_7 → INJ 33 % / DRAIN 31 % / cambios 46

## Régimen general (regla de acuerdo, pesos {'central_bank': 1.0, 'fiscal': 1.0})

INYECCIÓN 4 % · NEUTRAL parcial 75 % · NEUTRAL conflicto 11 % · DRENAJE 9 % · cambios 56 · racha media 3.9 semanas

## Parche de config (regime.dual)

```json
{
 "version": "0.3",
 "status": "calibrated by replay 2026-12-25 (engine v0.3, era 2022-06-01, 223 weeks)",
 "era_start": "2022-06-01",
 "anchor_percentiles": true,
 "level_weight": 1.0,
 "persistence": {
  "entry_days": 7,
  "exit_days": 0,
  "mode": "mean"
 },
 "agreement_only": true,
 "agreement_only_until_weeks": 150,
 "weights": {
  "central_bank": 0.6,
  "fiscal": 0.4
 },
 "general_thresholds": {
  "injection": 0.5,
  "drain": -0.5
 },
 "block_thresholds": {
  "central_bank": {
   "injection_enter": 0.25,
   "injection_exit": 0.125,
   "drain_enter": -0.5,
   "drain_exit": -0.31,
   "level_weight": 1.0,
   "evidence": {
    "injection": "frecuencia_de_era",
    "drain": "frecuencia_de_era"
   },
   "rule": "era p80/p20 (exit p67/p33) of the 7-day mean score, nearest attainable, exit after 0 days inside"
  },
  "fiscal": {
   "injection_enter": 1.215,
   "injection_exit": 1.11,
   "drain_enter": 0.615,
   "drain_exit": 0.815,
   "level_weight": 1.0,
   "evidence": {
    "injection": "frecuencia_de_era",
    "drain": "frecuencia_de_era"
   },
   "rule": "era p80/p20 (exit p67/p33) of the 7-day mean score, nearest attainable, exit after 0 days inside"
  }
 }
}
```
