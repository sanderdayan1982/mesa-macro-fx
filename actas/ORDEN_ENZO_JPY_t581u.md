ORDEN PARA ENZO · JPY · t580u · se abre el JPY (con todo lo aprendido en CAD, AUD, NZD y CHF)

Autoriza: Sander, 7-dic-2026. Es la siguiente moneda tras cerrar el CHF. El cierre lo verificó Claude: main 2a915b6, smoke 71/71 a 0, web /chf/ revisada.

0 · Base

Retoma ORDEN_ENZO_JPY_PROXIES.md (5-dic) entera; va adjunta. Sigue vigente y no se ha aplicado. En main 2a915b6:

- los pesos del régimen siguen en BC 0,35 · tipos 0,35 · fiscal 0,20 · banca 0,10;
- no existe la capa «Flujos de cartera» (repatriación) ni su voto 0,10;
- las capas no publican el estado B CONFIRMA / SIN CONTRADICCIÓN / CONTRADICE / SIN DATO NUEVO.

Aplícala desde el principio, además de todo lo de abajo. Incluye:

- el punto 0: versiones jp/jx/jd, el histórico solo con definitivos, la ruta viva del BoJ y los signos del 3-dic;
- las retiradas;
- la regla A + B a 0,85/0,15;
- el diagnóstico de la «TGA» japonesa (punto 4);
- la transmisión por precio (TIBOR y papel comercial de JASDEC, si es gratis y semanal);
- la repatriación semanal del MoF como quinta capa, con peso 0,10;
- la lista «No usar».

1 · Lo que Claude ha encontrado hoy en el JPY

Main 2a915b6, JSON generados el 7-dic a las 14:05Z.

1. Intervención deducida: prohibida, como en el CHF. Hoy existen:
   - la bandera fx_intervention_suspect / FX_INTERVENTION_SUSPECT (16 veces en regime_history.json);
   - el escenario «FX Intervention Footprint» en regime.json;
   - textos como «Treasury surprise = realized − projected (intervention / tax-day detector)».
   En Japón la intervención es un tema vivo. Un bot que lea «intervention suspect» lo dará por hecho.
   - Única fuente: el MoF. Publica el total mensual de intervención el último día hábil del mes y el detalle diario cada trimestre (https://www.mof.go.jp/english/policy/international_policy/reference/feio/index.html). Entra como referencia B ex post, con su fecha.
   - Retira la bandera y el escenario. El residual del Tesoro se queda solo como contexto, sin voto, con el nombre «Unexplained Treasury flow (residual — NOT an estimate of FX intervention)» y su *_es.
   - El flujo en sí sigue contando donde ocurre (factor Tesoro → reservas), porque es dinero real. Lo que se prohíbe es llamarlo intervención sin confirmación del MoF.
   - Test: ningún JSON ni el panel del JPY contiene «intervention» fuera de la serie oficial del MoF y de esa advertencia.
2. La capa fiscal diaria lleva parada desde el 2-nov. Están STALE con fecha 2026-11-02:
   - net_issuance_private_daily y net_issuance_private_5d;
   - mof_issued_gross y mof_redeemed_net;
   - coupons_jgb_net;
   - treasury_ex_issuance_daily.
   Es un mes sin emisión neta del MoF por fecha de liquidación. Diagnostica en el proveedor del MoF (páginas de resultados de subasta y calendario) por qué se paró, arréglalo y reconstruye el hueco con datos publicados, sin rellenar.
   - Regla común del CHF: la parte A fiscal vota con el flujo (emisión neta semanal al sector privado, − = drena, semanas completas), nunca con demanda o precio.
   - Si el método de voto cambia, aplica method_tag: el reloj de la capa se reinicia.
3. Series de eventos del BC marcadas STALE.
   - Compras de JGB por tramo: jgb_purch_upto1y (5-nov), 1to3y (5-nov), 3to5y (20-nov), 5to10y (20-nov), 10to25y (19-oct), over25y (20-nov), iib (29-oct) y jgb_purch_face_minus_cash.
   - pooled_supplied (30-sep).
   Las compras del BoJ siguen un calendario oficial (el plan trimestral de compras de JGB del BoJ). Van a charts.event_series con su motivo y solo se retienen si pasó una operación programada sin dato (margen de 1 día hábil). Sin calendario legible, calendar_unknown.
   - Demuestra con la fuente si las operaciones contra colateral común (pooled_supplied) siguen existiendo o terminaron. Si terminaron, se retiran con el anuncio del BoJ.
4. zero_if_empty en el JPY: jgb_purchases_daily, pooled_collateral_ops_daily, clf_loans_daily y slf_daily. La orden base dice que en el fichero diario del BoJ una celda vacía es «no hubo operación». Demuéstralo serie por serie con la nota del fichero y con un día de operación conocido. Si no se puede demostrar, se retiene.
5. Tensión de financiación sin el método común. Hoy existen tona_minus_policy_bps (−2,3 pb al 4-dic), band_position, friction_confirmed y floor_leak, pero no hay método escrito. Aplica el método común (punto 2.2).
   - Medida: TONA − tipo oficial del BoJ, media de 5 días.
   - Lección del CHF, obligatoria: el suelo de la geometría es el instrumento que de verdad ancla el overnight, no el que parece ancla sobre el papel. En el CHF el suelo real era el repo diario a −5 pb y no la remuneración a −25 pb; me equivoqué y hubo que corregirlo.
     - En el JPY, demuestra con documentos del BoJ (con URL) qué sostiene la TONA. Lo esperado es la remuneración de la cuenta corriente (Complementary Deposit Facility, al tipo oficial), con la TONA unos pb por debajo porque prestan entidades sin acceso a esa remuneración. Pero verifícalo, y verifica también si hay alguna operación de absorción.
     - El techo es el tipo del préstamo complementario (basic loan rate, hoy 1,50 % con tipo oficial 1,25 %).
   - Suelo absoluto de STRESS: con la regla de la mesa («el overnight se aleja por arriba del tipo oficial al menos lo que el suelo real está por debajo»). Propónlo marcado PENDIENTE DE DECISIÓN DE SANDER, con el histórico completo de TONA − tipo oficial (mínimo, máximo, cuántos días ≥ 0 y cuántos ≥ el suelo propuesto), como hice yo en el CHF.
   - band_position: de dos lados, anclada en el suelo real. Los cortes se derivan de offsets en pb con su origen, nunca tecleados. Lado alto: WATCH y STRESS. Lado bajo: «FLOOR LEAK WATCH» y «FLOOR LEAK», nunca «stress». El gráfico dibuja los dos lados.
   - Era: desde el último cambio de marco (no cada subida de tipo), demostrado con la distribución antes y después. Si tiene menos de 120 sesiones: ERA_THIN y test sintético.
   - Fechas a comprobar en el BoJ: fin de la política de tipos negativos y del control de la curva (19-mar-2024); subidas posteriores hasta el 1,25 % actual (efectivo el 24-sep-2026, según rates.json).
6. Panel en español y con marcas.
   - La cabecera dice «CALIDAD DATOS», «⌂ MESA» y «ESTADO», con tooltips en español.
   - jpy/index.html tiene marcas STALE, DEGRADED o PROXY.
   - collateralized_minus_uncollateralized_bps es «proxy».
   - call_1m y call_1m_minus_policy_bps están STALE desde el 30-nov.
   Aplica el estándar del panel en inglés y del panel limpio (puntos 2.8 y 2.9). La serie que no se publique a diario se retiene o sale; el «proxy» se aprueba como aproximación con validación o se retira.
7. Fases del balance = por transacciones (punto 2.6). En el BoJ hay que separar:
   - la reducción de compras de JGB (plan de reducción decidido en julio de 2024 y revisado después; cita cada anuncio);
   - los préstamos (programas de fondos y colateral común);
   - los ETF y J-REIT, si hay plan de venta, con su anuncio;
   - los billetes.
   Umbrales: mediana de valores absolutos del periodo, como en el CHF, con origin.
8. Calendario.
   - Próxima reunión de política monetaria del BoJ: jueves 17 y viernes 18-dic-2026; decisión el día 18. Hoy sale sin hora. El BoJ no fija hora de publicación: pon «no fixed time (on conclusion, usually around midday JST)» y la rueda de prensa del gobernador con la hora que publique el BoJ.
   - Añade, cada uno desde su calendario oficial:
     - subastas de JGB y de letras del MoF, con fecha de liquidación;
     - el plan trimestral de compras del BoJ;
     - el total mensual de intervención del MoF (último día hábil);
     - los flujos semanales de cartera del MoF (jueves 08:50 JST).
   - Las fechas «tentativas» de un calendario se marcan así hasta que la fuente las confirme (regla de las fechas opcionales del CHF).
   - Zona horaria: Tokio = WAT + 8 h, sin horario de verano.
9. calendar_unknown (7 series del JPY en el último recuento): di serie por serie qué calendario oficial existe. Solo se queda en calendar_unknown lo que no tenga calendario legible.
10. Sumas de listas completas. Una suma sobre una lista completa (subastas del MoF, operaciones del BoJ) sin filas en un periodo cubierto es un 0 real. Si la lista no cubre el periodo, se retiene. Demuéstralo para cada suma del JPY.

2 · Lo aprendido (obligatorio, desde el principio)

1. Ningún umbral a ojo. Cada número lleva su origin (documento del BoJ o del MoF, o distribución de la era). No se mezclan eras. Lo que no fije esta orden va como «PENDIENTE DE DECISIÓN DE SANDER», y paras.
2. Tensión de financiación, método común:
   - FRICTION: media de 5 días > p80 y > 0;
   - STRESS (entrada): > p97 sin mirar adelante + suelo absoluto (geometría del suelo real) + dato del día > p80 + intervención discrecional del BoJ en esos 5 días (operación de mercado no programada o uso extraordinario de una facilidad, como evento);
   - STRESS (salida): media < p90 o dato del día ≤ p80;
   - mínimo de 120 sesiones de era; test sintético; un percentil solo nunca da STRESS; CSV de validación.
3. band_position de dos lados, con cortes derivados (t576u/t577u). Lado bajo = «floor leak», nunca «stress». Comparaciones con un clasificador propio si las fronteras lo piden. Test de fronteras y test de que no queda ningún corte tecleado.
4. Capas de flujo (t578u):
   - votan solo con flujos, nunca con demanda o precio (cobertura, rendimiento de subasta = tarjeta de contexto);
   - un neto se publica con una sola convención de signo en todo el panel (F1–F7, tarjetas, boletín); test de signo;
   - si cambia el método de voto de una capa, su reloj se reinicia (method_tag).
5. Calendario y voto:
   - las derivadas heredan el calendario de su fuente;
   - vote_inputs completo;
   - una serie retenida no vota ni dibuja tarjeta y va en «Withheld series» de SYSTEM;
   - en el calendario del panel solo aparece lo que programa una fuente oficial, con la fuente en cada evento;
   - horizonte hasta el final del mes siguiente.
6. Coherencia con el tipo oficial en series con diferencial fijo; si no cuadra, se retienen sin imputar.
7. Cada zero_if_empty y cada suma de lista completa, demostrados con la fuente.
8. Fases por transacciones, con fechas y enlaces de los anuncios.
9. No contar dos veces. Lo que se paga dentro del Estado (BoJ ↔ Gobierno) no drena por sí solo. El drenaje se mide donde ocurre (factor Tesoro). Las letras o JGB que compra el BoJ al MoF no son emisión al sector privado.
10. Panel limpio: solo FRESCA o REFERENCIA; nada de STALE, DEGRADED, PROXY ni SAFE a la vista. Una aproximación aprobada lleva «approximation» en el nombre.
11. Panel en inglés desde GEN_EN y CHART_EN. Los JSON llevan códigos + *_es.
    - Niveles de financiación: NORMAL/FRICTION/STRESS/CRISIS. El resto: NORMAL/WATCH/STRESS/CRISIS. SAFE → NORMAL.
    - F1–F7, el log y los textos de quality.json, en inglés desde el generador.
    - Barrera de publicación activa también para el JPY.
12. Una gráfica por métrica:
    - history con fechas y bandas;
    - las últimas 5 lecturas con momentum;
    - «trend if unchanged — not a forecast»;
    - barras para las métricas de calendario;
    - texto ≥ 10 px.
    Regla de huecos, con charts.event_series explícita y con el motivo de cada serie.
13. Umbrales no numéricos como texto; nunca NaN.
14. Series de eventos: se retienen solo si pasó un evento programado oficial sin dato (1 día hábil de margen). Sin calendario, calendar_unknown.
15. Ningún age_days negativo. Lo futuro va en scheduled.
16. Flujos semanales: semanas fijas, partial_week + sessions; una semana incompleta no vota. Tabla de conciliación con 0 sin explicar.
17. Boletín de agent.json:
    - dirección sacada del régimen confirmado;
    - el dato más fresco de cada capa;
    - «sin dato» en lugar de «—», nunca repetido.
18. Frescura de la cabecera en días hábiles, según el calendario de refresco del JPY.
19. Tests:
    - los del CAD, AUD, NZD y CHF extendidos al JPY: 7 pestañas con navegador obligatorio, español, undefined, NaN, «_en missing», pastillas, paridad ES/EN, gráficas, idempotencia, unidades contra la fuente, label_en estático, identidad, signo de los netos, fronteras de la banda y fechas del calendario contra el documento oficial guardado;
    - las otras monedas quedan idénticas byte a byte, salvo lo que se explique en el PR;
    - si una golden tiene que cambiar, dime cuál y por qué antes de fusionar.
20. Smoke medido en main después del refresco, no solo en el PR.

3 · Huecos del sistema G8

- Hueco 3 (repatriación japonesa): se resuelve aquí con la quinta capa de la orden base.
- Hueco 1 (flujos de cartera tipo TIC): queda para el USD o para el final.

4 · Entrega

Rama nueva desde main y PR sin fusionar, con smoke-panel-check en verde (7 pestañas de CAD, AUD, NZD, CHF y JPY).

Informe:

1. El punto 0 de la orden base (versiones, signos del 3-dic, ruta viva).
2. Series retiradas, añadidas y mantenidas como referencia B.
3. La capa de flujos de cartera: URL, columnas, signos, semanas cargadas, banda neutral con su justificación y pesos nuevos.
4. El diagnóstico de la «TGA» (punto 4 de la orden base).
5. La causa y el arreglo del parón fiscal desde el 2-nov.
6. Qué se hizo con las series y escenarios de «intervention».
7. Financiación:
   - documento del BoJ que demuestra el suelo real;
   - era con su anuncio;
   - suelo absoluto propuesto con el histórico (PENDIENTE DE DECISIÓN DE SANDER);
   - cortes de la banda;
   - días de FRICTION y STRESS.
8. Fases.
9. zero_if_empty y sumas de lista completa, serie por serie.
10. calendar_unknown y event_series, serie por serie.
11. Calendario del 8-dic al 31-ene con la fuente de cada evento.
12. quality.json de una ejecución real.
13. La tabla de las 5 capas (estado, puntuación, último dato).

Si falta un dato verificable, paras y preguntas. Claude revisa y Sander decide la fusión. El JPY se cierra cuando Claude lo compruebe en la web publicada (7 pestañas) y en los 7 JSON de GitHub raw.
