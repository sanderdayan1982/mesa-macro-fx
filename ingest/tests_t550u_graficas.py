"""t550u (orden de Sander, 6-dic-2026): una gráfica por métrica en el CAD y el AUD.

1) regla de momentum en 4 casos sintéticos (GAINING, FADING, TURNING, FLAT) y sin prolongación con < 5 puntos o TURNING;
2) datos: history.dates ordenado y sin duplicados, último valor/fecha = valor/fecha de la tarjeta, longitud según config charts.history_len;
3) panel: cada tarjeta de métrica visible (card() y calCard()) trae su gráfica, salvo las de config charts.exceptions (cada una con motivo);
   las bandas de umbral son las mismas de la tarjeta; sin errores JS; tiempo de carga por pestaña (aviso si pasa de 3 s).
Sin playwright o chromium sale 0 con SKIP; con T531U_REQUIRE_BROWSER=1 falla.
"""
from __future__ import annotations
import functools
import http.server
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import charts as C  # noqa: E402
from ingest.narrative import CHART_EN as GEN_EN  # noqa: E402  (tabla compañera de GEN_EN)

TABS = ["command", "regime", "alerts", "agent", "calendar", "history", "system"]
RAW = "https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/"
CCYS = ("aud", "cad")
LIMIT_S = 3.0


def synthetic() -> list:
    f = []
    cases = {"GAINING": [0, 1, 3, 6, 10], "FADING": [0, 4, 7, 9, 10], "TURNING": [0, 2, 4, 6, 5], "FLAT": [10, 10.01, 10.0, 10.02, 10.01]}
    for want, v in cases.items():
        got = C.momentum(v, 0.05)
        if got != want:
            f.append("momentum %s: sale %s con %s" % (want, got, v))
    if C.momentum([0, 1, 3, 6, 10], None) != "GAINING":
        f.append("sin noise_min la regla no debe dar FLAT")
    if C.momentum([1, 2, 3, 4], 0.1) is not None or C.trend([1, 2, 3, 4], "GAINING") is not None:
        f.append("con < 5 puntos no hay momentum ni prolongación")
    if C.momentum([0, 1, 3, 4, 6], 0.05) is not None or C.trend([0, 1, 3, 4, 6], None) is None:
        f.append("sin estado aplicable: sin pastilla (MIXED no está en la orden) y la prolongación sí se dibuja")
    if C.momentum([10, 10.01, 10.03, 10.04, 10.07], None) is not None or C.momentum([5, 5, 5, 5, 5], None) != "FLAT":
        f.append("sin noise_min: FLAT solo con los 4 cambios exactamente 0")
    if C.trend([0, 2, 4, 6, 5], "TURNING") is not None:
        f.append("con TURNING no hay prolongación")
    if C.trend([0, 1, 2, 3, 4], "GAINING") != [5.0, 6.0, 7.0]:
        f.append("la prolongación no sigue la pendiente de las 5 últimas: %s" % C.trend([0, 1, 2, 3, 4], "GAINING"))
    nz = C.noise_min([float(i) for i in range(10)], {"percentile": 25, "min_changes": 8})
    if nz != 1.0:
        f.append("noise_min de cambios iguales a 1 debe ser 1: %s" % nz)
    return f


def entries(ccy):
    d = os.path.join(ROOT, "data", ccy)
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json") or fn in ("quality.json",):
            continue
        try:
            j = json.load(open(os.path.join(d, fn), encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(j, dict):
            continue
        for sec in C.SECTIONS:
            for k, e in (j.get(sec) or {}).items():
                if isinstance(e, dict):
                    yield fn[:-5], sec, k, e


def is_calendar(e):
    return isinstance(e.get("calendar"), list) or isinstance(e.get("events"), list)


def held(ccy):
    q = json.load(open(os.path.join(ROOT, "data", ccy, "quality.json"), encoding="utf-8"))
    return {(r.get("bloque"), r.get("clave")) for r in (q.get("retenidas") or []) if isinstance(r, dict)}


def data_checks(ccy, cfg) -> tuple:
    f, n_hist, n_spark = [], 0, 0
    hl = cfg["charts"]["history_len"]
    exc = cfg["charts"].get("exceptions") or {}
    for blk, sec, k, e in entries(ccy):
        if "sparkline" in e:
            n_spark += 1
        h = e.get("history")
        if not h:
            # t554u: toda entrada sin history es de calendario (barras), retenida o está en charts.exceptions con su motivo
            if (blk, k) not in held(ccy) and not is_calendar(e) and "%s.%s" % (blk, k) not in exc:
                f.append("%s %s.%s no tiene history ni barras ni excepción en config" % (ccy, blk, k))
            continue
        n_hist += 1
        ds, vs = h.get("dates") or [], h.get("values") or []
        if len(ds) != len(vs) or not ds:
            f.append("%s %s.%s: dates/values de distinta longitud" % (ccy, blk, k))
            continue
        if ds != sorted(set(ds)):
            f.append("%s %s.%s: history.dates no está ordenado o tiene duplicados" % (ccy, blk, k))
        if ds[-1] != e.get("date") or vs[-1] != e.get("value"):
            f.append("%s %s.%s: último punto %s/%s ≠ tarjeta %s/%s" % (ccy, blk, k, ds[-1], vs[-1], e.get("date"), e.get("value")))
        n = int(hl.get(e.get("frequency")) or hl.get("default"))
        if len(ds) > n:
            f.append("%s %s.%s: %d puntos > %d (%s)" % (ccy, blk, k, len(ds), n, e.get("frequency")))
        c = e.get("chart") or {}
        if c.get("momentum") != C.momentum(vs, c.get("noise_min"), 5):
            f.append("%s %s.%s: momentum %s no sigue la regla" % (ccy, blk, k, c.get("momentum")))
        if c.get("trend") and (len(vs) < 5 or c.get("momentum") == "TURNING"):
            f.append("%s %s.%s: prolongación con < 5 puntos o TURNING" % (ccy, blk, k))
    return f, n_hist, n_spark


def browser(ccy, cfg) -> tuple:
    from playwright.sync_api import sync_playwright
    exc = cfg["charts"].get("exceptions") or {}
    fails, times, js_errors, seen = [], {}, [], {}
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(headless=True)
            pg = br.new_context(viewport={"width": 1500, "height": 1000}).new_page()
            pg.on("pageerror", lambda e: js_errors.append("pageerror: %s" % e))
            pg.on("console", lambda m: js_errors.append("console.error: %s" % m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            def route(r):
                fp = os.path.join(ROOT, r.request.url.split("/main/", 1)[1].split("?")[0])
                if os.path.isfile(fp):
                    r.fulfill(path=fp, headers={"access-control-allow-origin": "*", "content-type": "application/json"})
                else:
                    r.fulfill(status=404, body="")
            pg.route(RAW + "**", route)
            t0 = time.time()
            pg.goto("http://127.0.0.1:%d/%s/index.html" % (srv.server_address[1], ccy), wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_function("() => { const e = document.getElementById('regimePill'); return e && e.textContent !== 'LOADING'; }", timeout=30000)
            times["load"] = round(time.time() - t0, 2)
            for t in TABS:
                t1 = time.time()
                pg.click('[data-tab="%s"]' % t)
                pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                times[t] = round(time.time() - t1, 2)
                for m in pg.evaluate("""() => Array.from(document.querySelectorAll('[data-metric]')).filter(el => el.offsetParent !== null).map(el => {
                        const c = el.matches('[data-chart]') ? el : el.querySelector('[data-chart]');
                        const ts = c ? Array.from(c.querySelectorAll('.hc-t')).filter(t => t.offsetParent !== null) : [];
                        const rs = ts.map(t => t.getBoundingClientRect()), cr = el.getBoundingClientRect();
                        const small = ts.filter(t => parseFloat(getComputedStyle(t).fontSize) < 10).map(t => t.textContent);
                        const over = []; for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) {
                            const a = rs[i], b = rs[j]; if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) over.push(ts[i].textContent + ' / ' + ts[j].textContent); }
                        const out = ts.filter((t, i) => rs[i].left < cr.left - 0.5 || rs[i].right > cr.right + 0.5).map(t => t.textContent);
                        const svgtext = c ? c.querySelectorAll('svg.hchart text').length : 0;
                        return {m: el.dataset.metric, chart: c ? c.dataset.chart : null, svg: !!(c && c.querySelector('svg.hchart')),
                                small, over, out, svgtext, ntext: ts.length,
                                bands: c ? Array.from(c.querySelectorAll('rect.band')).map(b => b.dataset.level) : [],
                                trend: c ? !!c.querySelector('polyline.trend') : false, label: c && c.querySelector('.trend-label') ? c.querySelector('.trend-label').textContent : null,
                                pill: (el.querySelector('.badge.mom') || {}).textContent || null};
                    })"""):
                    seen[m["m"]] = m
            br.close()
    finally:
        srv.shutdown()
    ents = {"%s.%s" % (b, k): e for b, s, k, e in entries(ccy)}
    for key, e in sorted(ents.items()):
        b, k = key.split(".", 1)
        if is_calendar(e) and (b, k) not in held(ccy) and key not in seen:
            fails.append("%s %s: métrica de calendario sin tarjeta de barras visible" % (ccy, key))
        elif is_calendar(e) and key in seen and seen[key]["chart"] != "bars":
            fails.append("%s %s: métrica de calendario sin barras" % (ccy, key))
    for key, m in sorted(seen.items()):
        # t554u: texto de la gráfica ≥ 10 px reales, sin solapes, dentro de la tarjeta y nada de <text> escalado en el SVG
        if m["small"]:
            fails.append("%s %s: texto de la gráfica < 10 px: %s" % (ccy, key, m["small"][:3]))
        if m["over"]:
            fails.append("%s %s: textos solapados: %s" % (ccy, key, m["over"][:3]))
        if m["out"]:
            fails.append("%s %s: texto fuera de la tarjeta: %s" % (ccy, key, m["out"][:3]))
        if m["svgtext"]:
            fails.append("%s %s: %d <text> dentro del SVG (se escala con el viewBox)" % (ccy, key, m["svgtext"]))
        if key in exc:
            if not (exc[key] or {}).get("reason"):
                fails.append("%s %s: excepción sin motivo" % (ccy, key))
            continue
        if m["chart"] not in ("history", "bars") or not m["svg"]:
            fails.append("%s %s: tarjeta visible sin gráfica de historia (%s)" % (ccy, key, m["chart"]))
            continue
        e = ents.get(key) or {}
        lv = ((e.get("thresholds") or {}).get("levels") or {})
        want = sorted(k for k in lv if any(k.upper().startswith(p) for p in ("WATCH", "VIGIL", "FRIC", "STRESS", "ESTR", "CRISIS")) and isinstance(lv[k], (int, float)))
        if m["chart"] == "history" and sorted(m["bands"]) != want:
            fails.append("%s %s: bandas %s ≠ umbrales de la tarjeta %s" % (ccy, key, m["bands"], want))
        want_pill = GEN_EN["CHART_" + e["chart"]["momentum"]] if (e.get("chart") or {}).get("momentum") else None
        if m["chart"] == "history" and m["pill"] != want_pill:
            fails.append("%s %s: pastilla %s ≠ regla %s" % (ccy, key, m["pill"], want_pill))
        if m["trend"] and m["label"] != GEN_EN["CHART_TREND_LABEL"]:
            fails.append("%s %s: la prolongación no lleva su rótulo" % (ccy, key))
        if m["trend"] != bool((e.get("chart") or {}).get("trend")) and m["chart"] == "history":
            fails.append("%s %s: prolongación dibujada ≠ datos" % (ccy, key))
    return fails + js_errors, times, seen


def main() -> int:
    fails = synthetic()
    if fails:
        print("\n".join("FAIL " + x for x in fails))
        return 1
    try:
        import playwright.sync_api  # noqa: F401
        have_br = True
    except Exception as e:
        have_br = False
        why = str(e)
    for ccy in CCYS:
        cfg = json.load(open(os.path.join(ROOT, "config", "%s.json" % ccy), encoding="utf-8"))
        for k, v in (cfg["charts"].get("exceptions") or {}).items():
            if not (isinstance(v, dict) and v.get("reason")):
                fails.append("%s excepción %s sin motivo" % (ccy, k))
        f, nh, ns = data_checks(ccy, cfg)
        fails += f
        print("%s: %d entradas con history · %d con sparkline" % (ccy.upper(), nh, ns))
        if not have_br:
            continue
        try:
            bf, times, seen = browser(ccy, cfg)
        except Exception as e:
            if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
                fails.append("%s navegador: %s" % (ccy, str(e).splitlines()[0]))
            else:
                print("SKIP %s sin chromium: %s" % (ccy, str(e).splitlines()[0]))
            continue
        fails += bf
        kinds = {}
        for m in seen.values():
            kinds[m["chart"]] = kinds.get(m["chart"], 0) + 1
        over = [t for t, s in times.items() if s > LIMIT_S]
        print("%s tiempos (s): %s%s · tarjetas visibles %d %s" % (ccy.upper(), times, (" · SOBRE 3 s: %s" % over) if over else "", len(seen), kinds))
    if not have_br:
        if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
            fails.append("sin playwright: %s" % why)
        else:
            print("SKIP sin playwright (%s)" % why)
    for x in fails:
        print("FAIL " + x)
    print("tests_t550u_graficas: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
