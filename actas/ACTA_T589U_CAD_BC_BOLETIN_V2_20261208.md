# ACTA t589u · CAD · capa BC, boletín, emisión neta v2 — 2026-12-08 (WAT)

Estado: punto 1 hecho en la rama `t589u-cad-bc-boletin-v2`; puntos 2 y 3 PARADOS (contradicción y conciliación que no cierra a 0). PR no abierto.

## Punto 1 · causa del retraso de la capa BC
- Valet no tenía la observación del 2026-12-02 de V36636/V44201362 en ninguna de las corridas weekly/all del 4–6 dic
  (weekly 2026-12-04 19:00Z, weekly 12-05 01:36Z y nueve «all» 12-05 21:12Z → 12-06 15:20Z: todas `central_bank as_of=2026-11-25`, errors=[]).
  La config ya dejaba constancia: «verificado en Valet 2026-12-05 (t510u)» con el dato del 25-nov. El 2026-12-07 por la noche Valet ya lo sirve (81 270 / 65 167).
- Causa en el código/calendario: solo la línea weekly (vie 19:00Z) y «all» refrescan `central_bank`; la daily (lun–vie 21:30Z) no.
  Si Valet publica después de la última corrida weekly, la capa espera un ciclo entero. No es caché (Cache-Control max-age=30, X-Generated fresco) ni error de fuente.
- Corrección: `ingest/run.py` `fetch_cad`: la línea daily también refresca la capa BC; `central_bank.valet_checked_at` se sella solo cuando la descarga de Valet sale sin error.
- Margen en config con origen: `sources.valet.params.bc_layer_lag_margin_business_days = 1` y `bc_layer_lag_origin` (orden t589u).
- Regla: `ingest/bc_lag_cad.py`. Test: `ingest/tests_t589u_bc_lag.py` (regresión daily, regla, en vivo). Con el run.py anterior, la regresión falla.
- Segundo bloqueo encontrado: la nota «confirmado sin cambio» del registro de revisiones (ops_cad) no tenía inglés. Con ella, la barrera t563u falla y revierte el refresh. Se añade a `TEXT_EN` («confirmed unchanged», «revised»).
- Tercer bloqueo, NO corregido (requiere orden): con datos nuevos, `tests_t548u_en` §3 falla porque el fixture t593u trata como estáticos campos que dependen del dato:
  - `central_bank.derived.sovereign_bonds_wow_pct.level_es`;
  - `regime.regimes.fiscal.{regime_es, confirmed_es, raw_regime_es, state.confirmed_es}`.

  La barrera revertiría el refresh. Para arreglarlo hay que ampliar DATA_DEPENDENT_ES y regenerar el fixture: es un test existente, así que PARO.

## Puntos 2 y 3 · PARADOS
- Semana del 1-dic:
  - v1 (`net_issuance`) = −3 732;
  - v2 (`net_issuance_v2_5d`) = +15 971,301. El 1-dic suma amortizaciones netas de 10 161,795 y cupones netos de 9 149,506 (+19 311,301).
- Contradicción: el punto 2 pide «−C$3,73 mm (drena)» en el boletín (esa cifra es la v1). El punto 3 saca la v1 del boletín y pone la v2, que da «+C$15,97 mm (inyecta)».
- Conciliación del 1-dic contra la cuenta RG en el BoC (datos del RG):
  - depósitos a plazo 25 000 → 5 000 (+20 000 a la cuenta en el BoC);
  - amortizaciones y cupones privados −19 311,301;
  - esperado +688,699;
  - saldo de cierre 24 888,127 → 23 987,378 (Δ −900,749);
  - sin explicar −1 589,448 (otros cobros y pagos fiscales que no tenemos en los datos).

  No se imputa, así que no cierra a 0.
- Goldens: no se ha regenerado ninguno. `tests_t548u_identity` sigue OK.
