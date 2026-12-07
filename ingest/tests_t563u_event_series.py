"""t563u (orden de Sander, 6-dic-2026, decisión t509u) · series de eventos o escalones por LISTA EXPLÍCITA (config charts.event_series),
no por umbral automático. Archivo nuevo (no modifica ningún test existente).
1) config de CAD, AUD y NZD: cada entrada de charts.event_series lleva kind, reason y reason_en, y hay event_series_origin (t519u);
   cada clave existe en data/<ccy>/ y su chart lleva event_series = true; ninguna serie fuera de la lista lo lleva.
2) navegador (cad/aud/nzd): (a) una serie FUERA de la lista con saltos de fecha dibuja la línea cortada, aunque tenga muchos saltos (el
   umbral de t562u la habría tratado como evento); (b) la misma serie DENTRO de la lista (chart.event_series) no se corta por los saltos;
   (c) en una serie de la lista, un null sí corta.
3) informa de qué gráficas cambian respecto a la regla de t562u (umbral max(2, 5 %))."""
from __future__ import annotations

import functools
import glob
import http.server
import json
import os
import statistics
import sys
import threading
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/"
FAILS = []


def check(ok, msg):
    if not ok:
        FAILS.append(msg)
        print("FAIL", msg)


def raw_breaks(dates):
    t = [date.fromisoformat(str(d)[:10]).toordinal() for d in dates]
    d = [b - a for a, b in zip(t, t[1:])]
    if len(d) < 2:
        return [], d
    m = sorted(d)[len(d) // 2]
    lim = 7 if m <= 1.5 else 11 if m <= 8 else 42 if m <= 35 else 110 if m <= 100 else m * 1.6
    return [i + 1 for i, x in enumerate(d) if x > lim], d


def config_and_data():
    changes = {}
    for c in ("cad", "aud", "nzd"):
        cfg = json.load(open(os.path.join(ROOT, "config", "%s.json" % c), encoding="utf-8"))
        ch = cfg.get("charts") or {}
        ev = ch.get("event_series")
        check(isinstance(ev, dict) and ev, "%s: falta config charts.event_series" % c)
        check(isinstance(ch.get("event_series_origin"), str) and "t563u" in ch["event_series_origin"], "%s: falta charts.event_series_origin (t519u)" % c)
        for k, v in (ev or {}).items():
            check(isinstance(v, dict) and v.get("kind") in ("event", "step") and v.get("reason") and v.get("reason_en"), "%s %s: sin kind/reason/reason_en" % (c, k))
        # t566u · orden de Sander 7-dic-2026
        quality = json.load(open(os.path.join(ROOT, "data", c, "quality.json"), encoding="utf-8"))
        held = {(r["bloque"], r["clave"]) for r in quality.get("retenidas", [])}
        held.update((r["block"], r["key"]) for r in quality.get("withheld", []))
        seen, changed = set(), []
        for f in sorted(glob.glob(os.path.join(ROOT, "data", c, "*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            if not isinstance(d, dict):
                continue
            blk = d.get("block") or os.path.basename(f)[:-5]
            for sec in ("series", "derived", "series_v04"):
                for key, e in (d.get(sec) or {}).items() if isinstance(d.get(sec), dict) else []:
                    if not (isinstance(e, dict) and e.get("history") and e.get("chart")):
                        continue
                    k = "%s.%s.%s" % (blk, sec, key)
                    flag = bool(e["chart"].get("event_series"))
                    if k in (ev or {}):
                        seen.add(k)
                        check(flag, "%s %s: está en la lista pero su chart no lleva event_series" % (c, k))
                    else:
                        check(not flag, "%s %s: chart.event_series sin estar en la lista" % (c, k))
                    br, dd = raw_breaks(e["history"]["dates"]) if len(e["history"]["dates"]) > 2 else ([], [])
                    old_cut = bool(br) and len(br) <= max(2, 0.05 * len(dd))
                    new_cut = bool(br) and not flag
                    if old_cut != new_cut:
                        changed.append("%s (%s → %s, %d saltos)" % (k, "corta" if old_cut else "une", "corta" if new_cut else "une", len(br)))
        for k in (ev or {}):
            block, _, key = k.split(".", 2)
            if k not in seen and (block, key) in held:
                print("%s %s: retenida, sin gráfica: correcto" % (c, k))
                continue
            check(k in seen, "%s %s: la lista nombra una serie sin gráfica en data/%s" % (c, k, c))
        changes[c] = changed
    return changes


JS = """() => {
  const cnt=(dates,values,ev)=>{const d=document.createElement('div'); d.innerHTML=hchart({history:{dates,values},chart:ev?{event_series:true}:{}}); return d.querySelectorAll('polyline.seg').length;};
  // serie irregular: 30 puntos con muchos saltos de fecha (más de max(2, 5 %): el umbral t562u la habría tratado como evento)
  const ds=[],vs=[]; let t=Date.UTC(2026,0,5); for(let i=0;i<30;i++){ ds.push(new Date(t).toISOString().slice(0,10)); vs.push(i%5); t+= (i%3===0?20:1)*864e5; }
  const mon=[],mv=[]; for(let i=0;i<12;i++){ mon.push(new Date(Date.UTC(2025,i+1,0)).toISOString().slice(0,10)); mv.push(i); }
  const g=mon.filter((_,i)=>i!==6), gv=mv.filter((_,i)=>i!==6);
  return {off_many: cnt(ds,vs,false), on_many: cnt(ds,vs,true), off_one: cnt(g,gv,false), on_one: cnt(g,gv,true), on_null: cnt(mon,mv.map((v,i)=>i===5?null:v),true)};
}"""


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
            print("FAIL sin playwright: %s" % e)
            return 1
        print("SKIP sin playwright")
        return 0
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass
    h = functools.partial(Q, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        try:
            br = p.chromium.launch(headless=True)
        except Exception as e:
            if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
                print("FAIL sin chromium: %s" % e)
                return 1
            print("SKIP sin chromium")
            return 0
        for c in ("cad", "aud", "nzd"):
            pg = br.new_context().new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))

            def route(r):
                fp = os.path.join(ROOT, r.request.url.split("/main/", 1)[1].split("?")[0])
                if os.path.isfile(fp):
                    r.fulfill(path=fp, headers={"access-control-allow-origin": "*", "content-type": "application/json"})
                else:
                    r.fulfill(status=404, body="")
            pg.route(RAW + "**", route)
            pg.goto("http://127.0.0.1:%d/%s/index.html" % (srv.server_address[1], c), wait_until="networkidle", timeout=60000)
            pg.wait_for_timeout(800)
            r = pg.evaluate(JS)
            check(r["off_many"] > 1, "%s (a): serie fuera de la lista con muchos saltos de fecha debe cortar la línea (%s)" % (c, r))
            check(r["off_one"] == 2, "%s (a): serie fuera de la lista con un salto de fecha = 2 trazos (%s)" % (c, r))
            check(r["on_many"] == 1 and r["on_one"] == 1, "%s (b): serie de la lista no se corta por saltos de fecha (%s)" % (c, r))
            check(r["on_null"] == 2, "%s (c): en una serie de la lista un null sí corta (%s)" % (c, r))
            check(not errs, "%s: errores de JS %s" % (c, errs[:2]))
            print("OK %s: fuera de la lista corta en cada salto; en la lista solo con null" % c)
        br.close()
    srv.shutdown()
    return 0


def main():
    ch = config_and_data()
    for c, xs in ch.items():
        print("CAMBIAN %s respecto a t562u: %d gráficas%s" % (c.upper(), len(xs), "" if not xs else " · " + "; ".join(xs)))
    if browser():
        return 1
    print("tests_t563u_event_series: %d fallos" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
