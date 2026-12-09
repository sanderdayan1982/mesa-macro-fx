ORDEN ENZO · t614u · Fusión de la #57 (JPY) y el plan para las 92 series · 9-dic-2026 (t626u)

1. Sí: fusiona la #57 con esos dos rojos

- tests_flows_jpy es circular: solo se pone en verde cuando el refresco publique con el código nuevo.
- tests_nzd_t557u es anterior y ajeno a esta PR: es el de las B2.
- Los cambios en mesa/index.html y publish_clean.py se quedan, porque sin ellos la incidencia nueva no se ve.
- guard_missing, solo en el ITS del JPY por ahora. En las descargas incrementales una serie sin datos nuevos no ha desaparecido, así que no se cablea en otras monedas.

Después:

1. Fusiona.
2. Refresca el JPY una vez.
3. Smoke en main: tests_flows_jpy tiene que pasar a verde, y solo queda tests_nzd_t557u.

Pásame los shas, el run, el estado de la serie en /jpy/ y el régimen del JPY.

2. Orden de trabajo después de la #57

1. B2 del NZD (t625u): la causa y el arreglo, sin lanzar nada hasta que lo apruebe. Con eso main queda a 0.
2. La #54 (F4), con main a 0.
3. Una PR común para las 92 series de tu lista, por este orden de prioridad:
   - a. JPY net_issuance_private_weekly: vota y tiene el mismo umbral de 10,5 días, así que es lo primero.
   - b. USD: las 5 derivadas wow_pct de la H.8 heredan la frescura de su serie de origen. No pueden salir stale si su origen está fresco.
   - c. EUR (ILM/WFS) y GBP (Weekly Report): calendario oficial con un día hábil de margen, como ya se hace con el residuo del Exchequer.
   - d. Eventos con umbral de 600 días: EUR de_*, JPY policy_rate/ioer/subastas y AUD tn_wa_yield. Pasan a serie de evento con la fecha del próximo evento oficial, y se marcan como retraso si ese evento pasa sin dato.
   - e. El resto de la lista: el mismo criterio. Si tiene calendario oficial en su config, se usa el calendario. La regla de antigüedad queda solo para las series sin calendario.
   En la PR quiero la prueba antes/después de los votos y regímenes de las 8 monedas. Si un voto cambia por la frescura (una serie que antes salía stale y ahora cuenta), para y dímelo con la lista.
4. La prueba en seco de las 8 monedas en el CI (t614u, punto 4).
5. El CAD (label_es, t613u punto 2).

Un lanzamiento manual por PR. No toques los clones del VPS.
