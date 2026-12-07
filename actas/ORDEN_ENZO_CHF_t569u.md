ORDEN PARA ENZO · CHF · t569u · se abre el CHF (con todo lo aprendido en el CAD, el AUD y el NZD)

Autoriza: Sander, 7-dic-2026. Es la siguiente moneda tras cerrar el NZD (verificado por Claude: main 958de26, 68 CHECK a 0).

0 · Base

Retoma ORDEN_ENZO_CHF_PROXIES.md entera (va adjunta). Sigue vigente y no se ha aplicado todavía: en data/chf siguen activas series que esa orden retira, como sight_deposits_domestic_monthly y mmdrc_3m_yield_monthly, y el punto 0 está sin hacer. Contiene:

- la regla A + B a 0,85/0,15;
- los arreglos previos del punto 0 (tipos del cubo semanal, zirepo, interestRates.xlsx como fuente del día, base duplicada, babilpobm, unidades MMDRC);
- las series que se retiran, las aproximaciones con validación en CALIBRACION_CHF.md y la lista «No usar».

Aplícala además de todo lo de abajo, desde el principio.

1 · Lo que Claude ha encontrado hoy en el CHF (main 958de26, datos del 4-dic, 18:44Z; web /chf/ revisada)

1. «Intervención» deducida de los depósitos: prohibido (punto 2.6 de la orden base). Hoy existen estas series:
   - fx_intervention_proxy_weekly: «salto semanal de depósitos no explicado por los Bills (compras de divisas…)»;
   - fx_intervention_suspect, con la bandera FX_INTERVENTION_SUSPECT;
   - fx_intervention_proxy_v04 y _partial.
   Ninguna puede llamarse ni usarse como intervención del SNB. Lo importa más ahora que nunca: el SNB lleva todo 2026 diciendo que está más dispuesto a intervenir, y un bot que lea «intervention suspect» lo dará por hecho.
   - Arreglo: retira la bandera. Si el residual se queda, que sea solo como contexto, sin voto, con el nombre «Unexplained weekly change in sight deposits (residual — NOT an estimate of FX intervention)» y su *_es.
   - La única fuente de intervención es la trimestral oficial (snbfxtr), como referencia B.
   - Test: ningún JSON ni el panel del CHF puede contener «intervention» fuera de la serie trimestral oficial y de esa advertencia.
2. Tensión de financiación: hoy usa «SARON − ancla (tipo oficial − 5 pb)». Se sustituye por el método común (punto 2.2): medida SARON − tipo oficial del SNB, en media de 5 días.
   - Era: desde el último cambio del marco de remuneración, con su anuncio:
     - tipo oficial al 0 % desde el 20-jun-2025;
     - descuento de 0,25 pp por encima del umbral;
     - factor del umbral 16,5 → 15 (comunicado del 26-ene-2026; confirma la fecha efectiva);
     - factor 15 → 13,5 efectivo el 1-ago-2026 (comunicado del 22-jun-2026).
   - Demuestra con la distribución de SARON − tipo antes y después de cada cambio cuál rompe la era. Si la era vigente tiene menos de 120 sesiones: ERA_THIN, ningún STRESS por percentil y test sintético.
   - Geometría de la banda: suelo = tipo − 0,25 (remuneración por encima del umbral); techo = tipo especial (tipo + 0,25).
   - Intervención discrecional del día: un repo CP del SNB (aporta) o el uso de la facilidad de escasez publicado. Las dos cosas son eventos sin importe del bloque diario de operaciones.
3. Panel en español y con marcas.
   - La cabecera dice «CALIDAD DATOS», «MODELO BC … TESORO … proxy», «⌂ MESA», «ESTADO» y «BC · CONFIRMADO · cinta al 11».
   - La pestaña AGENT tiene 28 palabras en español.
   - COMMAND tiene 57 marcas STALE, DEGRADED, PROXY o SAFE.
   Se aplica el estándar del panel en inglés y del panel limpio (puntos 2.8 y 2.9), y la barrera de publicación pasa a vigilar también el CHF.
4. Aviso «data generated 62h ago — check the refresh workflow» un lunes a las 09:50: cuenta horas de fin de semana. La frescura de la cabecera se mide en días hábiles, según el calendario de refresco del CHF, para las 8 monedas.
5. Fase del balance = None. Se definen las fases según el activo que crece (punto 2.6). En el SNB hay que separar:
   - las inversiones en divisas (activo);
   - la absorción con SNB Bills y repos CT (pasivo que drena);
   - los billetes.
   Cada fase con las fechas y los enlaces del SNB (por ejemplo, ventas de divisas en 2022–2023 y absorción con Bills y repos desde 2022).
6. zero_if_empty en el CHF: supplying_repos (snbbipo:FRGSF) y mm_operations_supplied_month (gmges CP). Demuestra con la fuente que la celda vacía es un 0 real; si no lo es, se retiene. GSGSF publica 0 de verdad desde 2019, según la orden base.
7. Series sin publicar: bond_tail_bp y bond_settlements_ahead salen «unavailable». O se calculan desde la EFV (resultados y calendario de emisiones), o no se publican.
8. net_liquidity = depósitos a la vista − caja de la Confederación: está mal planteada. La caja de la Confederación no forma parte de GI (va en UEB, mezclada), y en la lectura MMT su efecto ya está dentro de los depósitos. Retírala, o justifícala con la fuente y rotúlala como contexto.
9. calendar_unknown (8 series del CHF en tu regeneración local): di serie por serie qué calendario oficial existe:
   - calendario de subastas de SNB Bills en marketoperations.snb.ch;
   - calendario de emisiones de la EFV para MMDRC y bonos;
   - calendario de publicaciones del SNB.
   Solo se queda en calendar_unknown lo que no tenga calendario legible.
10. Calendario: la próxima evaluación de política monetaria del SNB es el jueves 10-dic-2026, a las 09:30 CET (rueda de prensa a las 10:00). Tiene que salir en calendar_next con la hora.

2 · Lo aprendido (obligatorio, desde el principio)

1. Ningún umbral a ojo: cada número lleva su origin (definición del SNB o distribución de la era vigente). No se mezclan eras.
2. Tensión de financiación, con el método común:
   - FRICTION: media de 5 días > p80 y > 0;
   - STRESS (entrada): > p97 sin mirar adelante + suelo absoluto por la geometría de la banda + dato del día > p80 + intervención discrecional del SNB en esos 5 días;
   - STRESS (salida): media < p90 o dato del día ≤ p80;
   - mínimo de 120 días de era;
   - test sintético si no hay episodios;
   - un percentil solo nunca da STRESS;
   - CSV de validación con los episodios reales del CHF.
3. Calendario y voto:
   - las derivadas heredan el calendario de su fuente;
   - vote_inputs completo;
   - una serie retenida no vota ni dibuja tarjeta, y va en la tabla «Withheld series» de SYSTEM.
4. Coherencia con el tipo oficial en las series con diferencial fijo: se retienen sin imputar.
5. Cada zero_if_empty, demostrado con la fuente.
6. Fases según el activo que crece, con las fechas y enlaces de los anuncios.
7. No contar dos veces: lo que se paga dentro del Estado (SNB ↔ Confederación) no drena por sí solo; el drenaje se mide donde ocurre.
8. Panel limpio: solo FRESCA o REFERENCIA; nada de STALE, DEGRADED, PROXY ni SAFE a la vista. Una aproximación aprobada se marca «aproximación» en el nombre.
9. Panel en inglés desde GEN_EN y CHART_EN; los JSON llevan los códigos más *_es para los bots. Niveles:
   - financiación: NORMAL/FRICTION/STRESS/CRISIS;
   - el resto: NORMAL/WATCH/STRESS/CRISIS;
   - SAFE pasa a NORMAL.
   Narrativa F1–F7 y log en inglés con las mismas plantillas. Los textos automáticos de quality.json (causas de retención) salen en inglés desde el generador.
10. Una gráfica por métrica:
    - history con fechas;
    - bandas de umbral;
    - las últimas 5 lecturas con momentum;
    - prolongación «trend if unchanged — not a forecast»;
    - barras para las métricas de calendario;
    - texto ≥ 10 px.
    Regla de huecos: un null o un salto de fecha corta la línea. Solo las series de la lista explícita charts.event_series (con el motivo de cada una) no cortan en un salto de fecha.
11. Umbrales no numéricos se pintan como texto; nunca NaN.
12. Series de eventos (subastas, liquidaciones, vencimientos): solo se retienen si ha pasado un evento programado del calendario oficial (margen de 1 día hábil). Sin calendario legible, la serie lleva calendar_unknown y no se retiene por silencio.
13. Ningún age_days negativo. Las liquidaciones futuras van en un campo scheduled, no como último dato.
14. Flujos semanales: semanas fijas, partial_week + sessions, y una semana incompleta no vota. Si hay dos medidas del mismo flujo, tabla de conciliación partida a partida con 0 sin explicar.
15. Boletín de agent.json:
    - dirección sacada del régimen confirmado;
    - el dato más fresco de cada capa;
    - «sin dato» en lugar de «—», y nunca repetido.
16. Tests:
    - los del CAD, AUD y NZD extendidos al CHF: 7 pestañas con navegador obligatorio, palabras en español, undefined, NaN, «_en missing», pastillas, paridad ES/EN, gráficas, idempotencia, palabras repetidas, unidades contra la fuente, label_en estático, identidad;
    - las otras monedas quedan idénticas byte a byte, salvo lo que se explique en el PR;
    - si una copia congelada tiene que cambiar, dime exactamente qué archivos y por qué antes de fusionar.
17. Smoke medido en main después del refresco, no solo en el PR.

3 · Huecos del sistema G8

Ninguno aplica al CHF. El hueco 1 (flujos de cartera tipo TIC) queda para el USD o para el final.

4 · Entrega

Rama nueva desde main y PR sin fusionar, con smoke-panel-check en verde: 7 pestañas del CAD, AUD, NZD y CHF.

Informe:

1. Los arreglos del punto 0 de la orden base, con la conclusión sobre los 5 tipos y interestRates.xlsx.
2. Las series retiradas, añadidas y mantenidas como referencia B.
3. La validación reproducida de cada aproximación (cumplimiento, base monetaria, MMDRC a 3 meses, hipotecas a 5 y 10 años), comparada con la referencia de la orden base. Si alguna sale claramente peor, no la actives.
4. La era de financiación con su anuncio, los cortes y los días de FRICTION y STRESS.
5. Las fases.
6. zero_if_empty serie por serie.
7. calendar_unknown serie por serie.
8. event_series del CHF.
9. Las excepciones de las gráficas.
10. Qué se hizo con las series de «intervención» y con net_liquidity.
11. quality.json de una ejecución real.
12. La tabla de las 4 capas.

Si falta un dato verificable, paras y preguntas. Si una decisión no está fijada aquí, propónla como constante marcada «PENDIENTE DE DECISIÓN DE SANDER» y para. Claude revisa y Sander decide la fusión. El CHF se cierra cuando Claude lo compruebe en la web publicada y en los 7 JSON de GitHub raw.
