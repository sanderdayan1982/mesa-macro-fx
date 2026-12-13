# ACTA t689u · EUR · tipos BCE como serie escalonada (ecb_step) y WFS71:RECON_ILM · 13-dic-2026

Orden: lista de Sander vía Rumi (t691u), ejecutada bajo t683u/t687u. Sin cambio de metodología: no cambia ningún dato, señal, voto, umbral ni fórmula.

## 1 · rates.dfr / mro_rate / mlf_rate salían «stale desde 16-09»
- Causa: FM.B.U2.EUR.4F.KR.{DFR,MRR_FR,MLFR}.LEV solo tiene fila en las fechas de cambio (serie escalonada) y se evaluaba como diaria (edad 88 d).
- Fuente oficial: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html — el nivel rige hasta la siguiente decisión del Consejo de Gobierno (última 29-oct-2026, próxima 17-dic-2026; config calendar.ecb_gc_monetary_policy_2026).
- Arreglo: calendario real `ecb_step` (tipo step, igual que rba_step y boc_step_band) en ingest/quality.py; `"calendar": "ecb_step"` en las 3 series de config/eur.json; `_entries` de blocks_eur.py pasa `freshness_calendar`.

## 2 · central_bank.app_pepp_wfs71_reconciliation salía «unavailable»
- Causa: la serie WFS71:RECON_ILM estaba declarada (fuente derived) pero ningún código la calculaba. Las dos patas sí existen (history/eur/WFS71_TOTAL.csv e ILM.W.U2.C.A070100.U2.EUR.csv).
- Arreglo: `_with_wfs71_recon` en blocks_eur.py = WFS 7.1 (APP+PEPP+SMP) − ILM A070100 de la misma semana con `wfs_71.reconcile_weekly_vs_ilm` (tolerancia 200 mn). Si falta una pata no hay fila: sin dato, nunca 0.
- Fuente: https://www.ecb.europa.eu/press/annual-reports-financial-statements/wfs/2026/html/ecb.fs261208.en.html (posición 04-12: 3.233,8 bn) frente a ILM A070100 (3.233.883 mn): −83 mn, dentro de tolerancia.

## Pruebas
- ingest/tests_t689u_eur_ecb_step_wfs71.py (fixture fija, t634u): 5 tests OK.
