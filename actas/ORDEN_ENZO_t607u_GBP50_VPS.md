ORDEN ENZO · t607u · GBP #50 + incidencias del VPS · 8-dic-2026  (recibida como t612u, 19:56 WAT)

1. Fusiona la #50 (GBP, estimación provisional sin voto)

He comprobado la rama (4365cb4):

- vote_inputs.fiscal sigue siendo solo exchequer_residual_weekly;
- la serie exchequer_residual_provisional sale como «provisional estimate · not voting» con estado reference.

Sí, fusiónala con 11 de 12 semanas medidas.

- El 16-sep queda como «no medible», con el motivo escrito en la tabla de error. No lo rellenes.
- El campo sessions sale null en el JSON. Pon el número de sesiones cubiertas (por ejemplo «3 de 5»), como pedía la t606u §1.
- La tabla de error del panel tiene que enseñar los números tal cual: 72,7 % de signos acertados, error medio del 105 % del residuo medio y error máximo de 25.194 M£ (28-oct). Es la prueba honesta de que hoy no sirve para votar.

Después: smoke a 0, fusión, refresco de la GBP, smoke en main. Pásame los shas y la línea publicada en /gbp/.

2. Incidencias del VPS (la regla de Sander: feeds siempre frescos, con arreglos permanentes, no parches)

2.1 g8-h41-fred.service en FAILED (exit 1).

- Saca el journalctl -u g8-h41-fred.service del último fallo y dime la causa exacta (la línea del error).
- Arréglala de forma permanente.
- Lánzalo una vez a mano después del arreglo, sin esperar al timer de las 23:00. Comprueba que termina en success y que los datos que escribe quedan con fecha de hoy.
- Si la causa es de FRED (caída o límite de peticiones) y no nuestra, dímelo y añade reintentos con espera, sin tocar nada más.

2.2 mesa_usd y cron_refresh_usd en STALE (más de 93.600 s).

- Dime cuándo fue el último refresco correcto y por qué no ha corrido otro desde entonces: workflow fallido, cron que no se disparó o un feed del USD que no llega. Dame el run y la línea del error.
- Comprueba si tiene que ver con el fallo de FRED (2.1), porque la mesa del USD depende de FRED.
- Arréglalo, lanza el refresco una vez y confirma que los dos vuelven a CURRENT.

2.3 TONA (g8-macro-pipeline): último dato del 4-dic.

- El BoJ ya publicó la TONA del 7-dic (sale el día hábil siguiente). Si en el pipeline sigue sin estar, dime por qué y arréglalo igual que 2.1.

Todo con un solo lanzamiento manual por incidencia. No toques los clones del VPS (nzd-b2 ni pipeline): ese punto sigue pendiente por decisión de Sander. No toques otras monedas.

Pásame por cada incidencia:

- la causa;
- el arreglo (commit o cambio en el VPS);
- el estado final;
- la fecha del último dato.
