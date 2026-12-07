# ORDEN CAD t589u (Sander → ENZO, 2026-12-07, texto del brief)

Rama nueva desde main, PR SIN merge, solo CAD, sin tocar otras divisas.

1. Capa BC semanal un ciclo atrasada: central_bank.json reserves y liquidity_repos están en 25-nov, pero Valet ya publicó el 2-dic (81,27 / 65,17). Averigua por qué (código, calendario, caché o fuente) y corrígelo. Test nuevo: la capa no puede ir por detrás de la última fecha semanal publicada en Valet, con 1 día hábil de margen.
2. Signo y frescura del boletín: debe decir «−C$3,73 mm (drena)» con la fecha más fresca. Tests nuevos: fiscal.json, F3/F4 y el boletín llevan el mismo signo; la fecha del boletín es la más fresca de la capa.
3. Emisión neta v2: mostrar la medida v2 completa, con su label_en y *_es. La v1 sale del panel y del boletín y queda solo interna como «incompleta (excl. cupones/amortizaciones)». Conciliar la semana del 1-dic de v2 contra la cuenta del Gobierno en el BoC (el RG retiró C$20 mm el 1-dic), con 0 sin explicar y test.

Goldens: si cambia alguno, lista cuáles y por qué y PARA antes de regenerar. Smoke del PR con todos los CHECK = 0. PR con create_pull_request (cursor-github). Guardar orden y acta en actas/. «Si algo no se puede hacer exactamente como está escrito, PARA y repórtame.»
