# Diff de las 5 salidas congeladas (t548u golden, t572u/t574u): «(SAFE)» → «(NORMAL)» en el F6 en español

## chf/agent.build.json (py3.13): 3 líneas cambian; idéntica tras sustituir «(SAFE)»→«(NORMAL)» salvo el hash: True
- línea 31: `…"F6. Precio del dinero: SARON − tipo SNB −4,0 pb (SAFE), el mercado paga po…` → `…"F6. Precio del dinero: SARON − tipo SNB −4,0 pb (NORMAL), el mercado paga …`
- línea 34: `… "narrative": "Datos hast…` → `… "narrative": "Datos hast…`
- línea 2407: `… "hash": "124935b1fe283365",…` → `… "hash": "4b6f29b348ea0c46",…`
## eur/agent.build.json (py3.13): 3 líneas cambian; idéntica tras sustituir «(SAFE)»→«(NORMAL)» salvo el hash: True
- línea 31: `… Rate, tipo de la facilidad de depósito) −5,5 pb (SAFE), el mercado paga po…` → `… Rate, tipo de la facilidad de depósito) −5,5 pb (NORMAL), el mercado paga …`
- línea 34: `… "narrative": "Datos hast…` → `… "narrative": "Datos hast…`
- línea 2881: `… "hash": "9999ba7745c5cda3",…` → `… "hash": "3b470498143b3e5f",…`
## gbp/agent.build.json (py3.13): 3 líneas cambian; idéntica tras sustituir «(SAFE)»→«(NORMAL)» salvo el hash: True
- línea 31: `…ing Overnight Index Average) − Bank Rate −1,4 pb (SAFE), el mercado paga po…` → `…ing Overnight Index Average) − Bank Rate −1,4 pb (NORMAL), el mercado paga …`
- línea 34: `… "narrative": "Datos hast…` → `… "narrative": "Datos hast…`
- línea 2192: `… "hash": "55dcaab69545e8d1",…` → `… "hash": "f7b4351ec793de28",…`
## nzd/agent.build.json (py3.13): 3 líneas cambian; idéntica tras sustituir «(SAFE)»→«(NORMAL)» salvo el hash: True
- línea 31: `… del dinero: interbancario a un día − OCR 9,0 pb (SAFE), el mercado paga po…` → `… del dinero: interbancario a un día − OCR 9,0 pb (NORMAL), el mercado paga …`
- línea 34: `… "narrative": "Datos hast…` → `… "narrative": "Datos hast…`
- línea 2598: `… "hash": "71a3ace622cea7c9",…` → `… "hash": "e7cb5cba921dfaf1",…`
## usd/agent.build.json (py3.13): 3 líneas cambian; idéntica tras sustituir «(SAFE)»→«(NORMAL)» salvo el hash: True
- línea 31: `…te) − IORB (Interest on Reserve Balances) 3,0 pb (SAFE), el mercado paga po…` → `…te) − IORB (Interest on Reserve Balances) 3,0 pb (NORMAL), el mercado paga …`
- línea 34: `… "narrative": "Datos hast…` → `… "narrative": "Datos hast…`
- línea 2764: `… "hash": "377e09991ae42bb6",…` → `… "hash": "f123ee5e3078cece",…`

Las otras 37 salidas (8 monedas: boletines, CAD/AUD anotados, labels_es_missing, agent.build de CAD, AUD y JPY) quedan idénticas byte a byte (comprobado con diff programático, py3.11 y py3.13).