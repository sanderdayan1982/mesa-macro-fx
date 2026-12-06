"""t562u (orden de Sander, 6-dic-2026) · regla GENERAL de las gráficas: un hueco en history CORTA la línea, nunca la une.
Archivo nuevo (no modifica ningún test existente). Abre cad/index.html, aud/index.html y nzd/index.html en un navegador sin interfaz y
llama a hchart() con series sintéticas: (1) un valor null intermedio, (2) un salto de fechas (p. ej. 2024-10-31 → 2025-01-31 en una serie
mensual, que es lo que pasaba con la tarjeta de China), (3) una serie continua (diaria con fines de semana, mensual completa, semanal),
que NO se corta. Además recorre los JSON de datos de CAD, AUD y NZD y cuenta cuántas series con history tienen huecos reales
(esas gráficas cambian visualmente: la línea se corta donde antes se unía). Y comprueba que la historia de China de Stats NZ no tiene
meses sin dato desde el primero (2024-07)."""
from __future__ import annotations

import csv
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


def py_breaks(dates):
    """mismo criterio que hchart (tools/panel_src/t562u_gap_rule.py)."""
    t = [date.fromisoformat(str(d)[:10]).toordinal() for d in dates]
    d = [b - a for a, b in zip(t, t[1:])]
    if len(d) < 2:
        return []
    m = statistics.median_high(sorted(d)) if len(d) % 2 == 0 else statistics.median(sorted(d))
    lim = 7 if m <= 1.5 else 11 if m <= 8 else 42 if m <= 35 else 110 if m <= 100 else m * 1.6
    b = [i + 1 for i, x in enumerate(d) if x > lim]
    return b if len(b) <= max(2, 0.05 * len(d)) else []


def scan_data():
    out = {}
    for c in ("cad", "aud", "nzd"):
        n = tot = 0
        ex = []
        for f in sorted(glob.glob(os.path.join(ROOT, "data", c, "*.json"))):
            try:
                j = json.load(open(f, encoding="utf-8"))
            except Exception:
                continue

            def walk(o, path):
                nonlocal n, tot
                if isinstance(o, dict):
                    h = o.get("history")
                    if isinstance(h, dict) and isinstance(h.get("dates"), list) and isinstance(h.get("values"), list) and len(h["dates"]) == len(h["values"]):
                        tot += 1
                        nul = sum(1 for v in h["values"] if v is None)
                        br = py_breaks(h["dates"]) if len(h["dates"]) > 2 else []
                        if nul or br:
                            n += 1
                            ex.append("%s:%s (null %d · saltos %d)" % (os.path.basename(f), path, nul, len(br)))
                    for k, v in o.items():
                        walk(v, path + "." + k if path else k)
                elif isinstance(o, list):
                    for i, v in enumerate(o[:200]):
                        walk(v, "%s[%d]" % (path, i))
            walk(j, "")
        out[c] = (n, tot, ex)
    return out


def china_history_has_no_missing_months():
    p = os.path.join(ROOT, "history", "nzd", "STATSNZ:china_exports_3m.csv")
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    ds = [r["date"] for r in rows]
    exp = []
    y, m = int(ds[0][:4]), int(ds[0][5:7])
    ye, me = int(ds[-1][:4]), int(ds[-1][5:7])
    while (y, m) <= (ye, me):
        exp.append("%04d-%02d-01" % (y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    miss = [d for d in exp if d not in ds]
    check(not miss, "China (Stats NZ): meses sin dato en la historia: %s (si no existen en ninguna fuente, la gráfica debe cortar la línea)" % miss)
    for must in ("2024-11-01", "2024-12-01", "2025-11-01", "2026-01-01"):
        check(must in ds, "China: falta %s (t562u: recuperado de la página de la publicación)" % must)
    cal = list(csv.DictReader(open(os.path.join(ROOT, "history", "nzd", "STATSNZ:omt_release_calendar.csv"), encoding="utf-8")))
    last = [c for c in cal if c["month"] == "2026-10-01"]
    check(last and last[0]["next_release"] == "2026-12-18" and last[0]["published"] == "2026-11-19", "calendario Stats NZ: octubre 19-nov-2026, noviembre 18-dic-2026")
    nov25 = [c for c in cal if c["month"] == "2025-11-01"]
    check(nov25 and nov25[0]["published"] == "2025-12-19", "calendario Stats NZ: noviembre de 2025 se publicó el 19-dic-2025")


JS = """() => {
  const mk=(dates,values)=>({history:{dates,values}});
  const cnt=h=>{const d=document.createElement('div'); d.innerHTML=hchart(mk(h[0],h[1])); return {seg:d.querySelectorAll('polyline.seg').length, one:d.querySelectorAll('line.seg.one').length, gaps:(d.querySelector('desc[data-gaps]')||{dataset:{}}).dataset.gaps||'0', txt:d.innerText};};
  const mon=[],mv=[]; for(let i=0;i<12;i++){const dt=new Date(Date.UTC(2025,i+1,0)); mon.push(dt.toISOString().slice(0,10)); mv.push(i+1);}
  const monGap=mon.filter((_,i)=>i!==4&&i!==5), monGapV=mv.filter((_,i)=>i!==4&&i!==5);
  const dly=[],dv=[]; let d0=new Date(Date.UTC(2026,0,1)); for(let i=0;i<60;i++){ if(d0.getUTCDay()>0&&d0.getUTCDay()<6){dly.push(d0.toISOString().slice(0,10)); dv.push(i%7);} d0=new Date(d0.getTime()+864e5); }
  const wk=[],wv=[]; for(let i=0;i<20;i++){ wk.push(new Date(Date.UTC(2026,0,2)+i*7*864e5).toISOString().slice(0,10)); wv.push(i); }
  const wkGap=wk.filter((_,i)=>i!==8), wkGapV=wv.filter((_,i)=>i!==8);
  const china=['2024-07-31','2024-08-31','2024-09-30','2024-10-31','2025-01-31','2025-02-28','2025-03-31'];
  return {
    cont_monthly: cnt([mon,mv]), null_mid: cnt([mon,mv.map((v,i)=>i===5?null:v)]), null_end: cnt([mon,mv.map((v,i)=>i===11?null:v)]),
    date_gap_monthly: cnt([monGap,monGapV]), china_like: cnt([china,[1,2,3,4,5,6,7]]), daily_weekends: cnt([dly,dv]), weekly_cont: cnt([wk,wv]), weekly_gap: cnt([wkGap,wkGapV]),
    two_points: cnt([['2026-01-01','2026-02-01'],[1,2]]), all_null: cnt([mon,mv.map(()=>null)])
  };
}"""


def browser_part():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
            print("FAIL sin playwright: %s" % e)
            return 1
        print("SKIP sin playwright")
        return 0
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    with sync_playwright() as p:
        try:
            br = p.chromium.launch(headless=True)
        except Exception as e:
            if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
                print("FAIL sin chromium: %s" % e)
                return 1
            print("SKIP sin chromium")
            return 0
        for ccy in ("cad", "aud", "nzd"):
            pg = br.new_context(viewport={"width": 1500, "height": 1000}).new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))

            def route(r, ccy=ccy):
                fp = os.path.join(ROOT, r.request.url.split("/main/", 1)[1].split("?")[0])
                if os.path.isfile(fp):
                    r.fulfill(path=fp, headers={"access-control-allow-origin": "*", "content-type": "application/json"})
                else:
                    r.fulfill(status=404, body="")
            pg.route(RAW + "**", route)
            pg.goto("http://127.0.0.1:%d/%s/index.html" % (port, ccy), wait_until="networkidle", timeout=60000)
            pg.wait_for_timeout(1000)
            r = pg.evaluate(JS)
            check(r["cont_monthly"]["seg"] == 1 and r["cont_monthly"]["gaps"] == "0", "%s: mensual completa = 1 trazo, sin hueco (%s)" % (ccy, r["cont_monthly"]))
            check(r["null_mid"]["seg"] == 2 and r["null_mid"]["gaps"] == "1", "%s: un null intermedio corta la línea en 2 trazos (%s)" % (ccy, r["null_mid"]))
            check(r["null_end"]["seg"] == 1, "%s: un null al final no une nada (%s)" % (ccy, r["null_end"]))
            check(r["date_gap_monthly"]["seg"] == 2 and r["date_gap_monthly"]["gaps"] == "1", "%s: faltan 2 meses → la línea se corta, no se une (%s)" % (ccy, r["date_gap_monthly"]))
            check(r["china_like"]["seg"] == 2, "%s: caso China 2024-10 → 2025-01 se corta en 2 trazos (%s)" % (ccy, r["china_like"]))
            check(r["daily_weekends"]["seg"] == 1, "%s: una serie diaria con fines de semana NO se corta (%s)" % (ccy, r["daily_weekends"]))
            check(r["weekly_cont"]["seg"] == 1 and r["weekly_gap"]["seg"] == 2, "%s: semanal continua 1 trazo, con una semana que falta 2 (%s / %s)" % (ccy, r["weekly_cont"], r["weekly_gap"]))
            check(r["two_points"]["seg"] == 1, "%s: 2 puntos = 1 trazo" % ccy)
            check("gaps = no datum" in r["null_mid"]["txt"] and "gaps = no datum" not in r["cont_monthly"]["txt"], "%s: la leyenda avisa «gaps = no datum» solo si hay hueco" % ccy)
            check(not errs, "%s: errores de JS %s" % (ccy, errs[:2]))
            print("OK %s hchart: continuas 1 trazo, huecos cortan (null y fechas)" % ccy)
        br.close()
    return 0


def main():
    china_history_has_no_missing_months()
    res = scan_data()
    for c, (n, tot, ex) in res.items():
        print("DATOS %s: %d de %d series con history tienen hueco real (null o salto de fechas) → su gráfica ahora corta la línea%s" % (
            c.upper(), n, tot, "" if not ex else " · " + "; ".join(ex[:6])))
    if browser_part():
        return 1
    print("tests_t562u_gap_rule: %d fallos" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
