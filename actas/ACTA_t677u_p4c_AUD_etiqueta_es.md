# ACTA t677u · punto 4 · AUD: segundo bloqueo de la barrera (signals/etiqueta_es)

Fecha: 13-dic-2026 (WAT). Rama `t677u-p4c-aud-etiqueta-es`. Orden: t677u punto 4 (diagnosticar con evidencia y arreglar donde el fallo sea nuestro).

- Tras #67 (etiqueta NEUTRAL de net_liquidity_wow_pct) el run 49106803789 bajó de 4 fallos a 1: «data/aud/central_bank.json/signals/etiqueta_es: ruta dependiente esperada ausente» (tests_t548u_en).
- Causa (hipótesis consistente con el código; el dato retenido no se publica y no se puede abrir): signals.etiqueta sale de REG_ES. INJECTION → «INYECCIÓN» (tilde) y NO SIGNAL → «SIN SEÑAL» no pasan _is_code, así que el anotador no escribía etiqueta_es y la ruta esperada desaparecía.
- Arreglo (ingest/narrative.py, 4 líneas): si etiqueta ya está en el vocabulario español conocido y no hay etiqueta_es, etiqueta_es = etiqueta. No toca cálculos, votos ni umbrales.
- Test tests_t677u_etiqueta_es_tilde (entradas fijas, t634u): falla sin el arreglo, pasa con él. tests_t548u_identity (42 salidas) y tests_t548u_en en verde sin tocar ningún golden ni test existente.
