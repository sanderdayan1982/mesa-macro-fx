"""t557u · orden de Sander 6-dic-2026 (ORDEN_ENZO_NZD_PROXIES, panel NZD en inglés con las 7 pestañas y el estándar t550u):
el panel NZD generado (nzd/index.html, tools/panel_src/build_nzd_panel.py) se abre en un navegador sin interfaz y se recorren las
7 pestañas (COMMAND, REGIME, ALERTS, AGENT, CALENDAR, HISTORY, SYSTEM). Mismas reglas que tests_aud_t536u_panel.py (texto en inglés,
sin SAFE suelto, sin español, sin undefined, sin pastillas unavailable/stale/degraded, sin errores de JS) y además, propio del NZD:
la marca era_thin del funding, las etiquetas de aproximación, el aviso estacional fiscal, la fase REPLENISHMENT, la coherencia OCR,
la etiqueta «QT to NZDM: does not drain ESAS reserves» solo en las ventas a la NZDM y huecos (no ceros) en la gráfica del funding.
Archivo nuevo: no modifica ningún test existente.
t564u · Un NaN visible en cualquiera de las 7 pestañas falla igual que undefined.
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import threading

try:
    from ingest import texts_en as TE
except ImportError:  # ejecutado como script desde ingest/
    import texts_en as TE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABS = ["command", "regime", "alerts", "agent", "calendar", "history", "system"]
# t547u/t548u · orden expresa de Sander 6-dic-2026: el panel se ve entero en inglés. WATCH y STRESS ya son niveles válidos (ingleses);
# fallan SAFE, cualquier palabra de nivel o de régimen en español, un «undefined» visible, un «[x_en missing]» (código sin inglés) y,
# además, cualquier línea que delate texto español (ingest/texts_en.looks_spanish). Los titulares de noticias (fuente externa) no cuentan.
BARE = re.compile(r"\b(SAFE|undefined|NaN)\b|_en missing|\b(FRICCI[ÓO]N|VIGILANCIA|ESTR[ÉE]S|REPOSICI[ÓO]N|NORMALIZACI[ÓO]N|ESTABLE|INYECCI[ÓO]N|DRENAJE|ESCASEZ|CONTRACCI[ÓO]N|EXPANSI[ÓO]N|NEUTRO)\b")
# t532u · orden expresa de Sander 6-dic-2026: REPOSICION sin tilde no puede pintarse (REPOSICIÓN sí).
# t547u/t548u: ya no se pinta ni REPOSICIÓN ni REPOSICION (lo caza BARE); la fase se ve en inglés: REPLENISHMENT.
# t549u · orden expresa de Sander 6-dic-2026: media, alta, baja, semanas, semana, aproximado, aproximada, DIVERGENTE, «Banco central», capa, dato, saldo, caja, objetivo, vencimientos, liquidez
EXTRA_ES = re.compile(r"\b(media|alta|baja|semanas|semana|aproximado|aproximada|DIVERGENTE|Banco central|capa|dato|saldo|caja|objetivo|vencimientos|liquidez)\b", re.I)
# t551u: códigos españoles entre paréntesis (los códigos ingleses como «(FLOOR_FRICTION)» no cuentan)
CODE_ES = re.compile(r"\([A-Z0-9_]*(DIVERGENTE|TRANSMISION|INYECCION|DRENAJE|ESCASEZ|FRICCION|REPOSICION|NORMALIZACION|VIGILANCIA|ESTRES)[A-Z0-9_]*\)")
REPO = re.compile(r"(?!x)x")
RAW = "https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/"


def scan(texts: dict) -> list:
    """texts: pestaña → texto pintado. Devuelve los fallos (palabra suelta con su contexto)."""
    out = []
    for tab, txt in texts.items():
        for m in BARE.finditer(txt):
            out.append("pestaña %s: «%s» suelto en «…%s…»" % (tab.upper(), m.group(0), txt[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
        for m in REPO.finditer(txt):
            out.append("pestaña %s: «REPOSICION» sin tilde en «…%s…»" % (tab.upper(), txt[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
        # t549u (orden de Sander): palabras españolas añadidas al escaneo, con límite de palabra; las citas literales («…») y las URL no cuentan
        clean = re.sub(r"«[^»]*»|https?://\S+", " ", txt)
        # t551u (orden de Sander): un código español entre paréntesis, p. ej. «(TRANSMISION_DIVERGENTE)», también falla
        for m in CODE_ES.finditer(clean):
            out.append("pestaña %s: código español «%s» en «…%s…»" % (tab.upper(), m.group(0), clean[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
        for m in EXTRA_ES.finditer(clean):
            out.append("pestaña %s: palabra española «%s» en «…%s…»" % (tab.upper(), m.group(0), clean[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
        # t547u/t548u: nada en español en el panel (línea a línea)
        for line in clean.splitlines():
            if TE.looks_spanish(line):
                out.append("pestaña %s: texto en español «%s»" % (tab.upper(), line.strip()[:160]))
    return out


# t546u · orden expresa de Sander 6-dic-2026: el test de las 7 pestañas falla si una tarjeta de serie muestra una pastilla unavailable, stale o degraded.
PILL_BAD = ("unavailable", "stale", "degraded")


def scan_pills(cards: dict) -> list:
    out = []
    for tab, tab_cards in cards.items():
        for card in tab_cards:
            for pill in card["pills"]:
                label = pill.strip().lower()
                if label in PILL_BAD:
                    out.append(f'pestaña {tab.upper()}: tarjeta «{card["title"]}» con pastilla «{label}»')
    return out


def main() -> int:
    # sonda: el escáner debe detectar la palabra suelta y no confundirse con el código entre paréntesis
    # t547u/t548u · sondas: SAFE, español, undefined y código sin inglés fallan; WATCH/STRESS y los códigos entre paréntesis no
    for bad in ("nivel SAFE 12", "FRICCIÓN DE SUELO (FLOOR_FRICTION)", "VIGILANCIA", "fase REPOSICIÓN", "ESTABLE", "valor undefined", "WATCH NaN", "[label_en missing]", "saldos ES del día"):
        if not scan({"x": bad}):
            print("FAIL el escáner no detecta «%s»" % bad)
            return 1
    for bad in ("only confirms (TRANSMISION_DIVERGENTE)", "FISCAL DIVERGENTE · confidence media", "1 · Banco central", "suma 4 semanas", "saldo aproximado", "Capa 1"):  # t549u
        if not scan({"x": bad}):
            print("FAIL el escáner no detecta «%s»" % bad)
            return 1
    if scan({"x": "quote «saldo de caja» and https://www.rba.gov.au/semana/ · FISCAL DIVERGENT · confidence medium · 1 · Central bank · Approximate net fiscal flow, 4-week sum"}):  # t549u
        print("FAIL el escáner marca una cita literal, una URL o texto inglés")
        return 1
    if scan({"x": "level WATCH 12 · STRESS 13 · FLOOR FRICTION (FLOOR_FRICTION) · funding_stress_5d · NORMAL · REPLENISHMENT"}):
        print("FAIL el escáner confunde un texto inglés con español")
        return 1
    if not scan_pills({"command": [{"title": "x", "pills": ["unavailable"]}]}) or scan_pills({"command": [{"title": "x", "pills": ["FRESCA", "REFERENCIA"]}]}):
        print("FAIL el escáner de pastillas no distingue unavailable de FRESCA y REFERENCIA")
        return 1
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
            print("FAIL sin playwright: %s" % e)
            return 1
        print("SKIP sin playwright (%s): no se puede abrir el panel" % e)
        return 0
    fails = []
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    texts, js_errors, served = {}, [], set()
    import json as _json
    _fs = (_json.load(open(os.path.join(ROOT, "data/nzd/rates.json"), encoding="utf-8")).get("derived") or {}).get("funding_stress_5d") or {}
    extra_info = {"gaps_expected": any(v is None for v in ((_fs.get("history") or {}).get("values") or []))}
    cards = {}
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(headless=True)
            except Exception as e:
                if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
                    print("FAIL sin chromium: %s" % e)
                    return 1
                print("SKIP sin chromium (%s): no se puede abrir el panel" % str(e).splitlines()[0])
                return 0
            pg = br.new_context(viewport={"width": 1500, "height": 1000}).new_page()
            pg.on("pageerror", lambda e: js_errors.append("pageerror: %s" % e))
            pg.on("console", lambda m: js_errors.append("console.error: %s" % m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            def route(r):
                rel = r.request.url.split("/main/", 1)[1].split("?")[0]
                fp = os.path.join(ROOT, rel)
                if os.path.isfile(fp):
                    served.add(rel)
                    r.fulfill(path=fp, headers={"access-control-allow-origin": "*", "content-type": "application/json"})
                else:
                    r.fulfill(status=404, body="")
            pg.route(RAW + "**", route)
            pg.goto("http://127.0.0.1:%d/nzd/index.html" % port, wait_until="networkidle", timeout=60000)
            pg.wait_for_function("() => { const e = document.getElementById('regimePill'); return e && e.textContent !== 'LOADING'; }", timeout=30000)
            pg.wait_for_timeout(1500)
            pill = pg.evaluate("() => document.getElementById('regimePill').innerText")
            texts["cabecera"] = pg.evaluate("() => document.querySelector('header, .hdr, body').innerText.slice(0, 600)") + " " + pill
            for t in TABS:
                pg.click('[data-tab="%s"]' % t)
                pg.wait_for_timeout(800)
                # t548u: los titulares de noticias (#wire, fuente externa) se pintan tal cual y no se escanean
                texts[t] = pg.evaluate("() => { const w = document.getElementById('wire'); const d = w ? w.style.display : null; if (w) w.style.display = 'none'; const t = document.body.innerText; if (w) w.style.display = d; return t; }")
                if t != "system":
                    cards[t] = pg.evaluate("""() => Array.from(document.querySelectorAll('.card'))
                        .filter(el => el.offsetParent !== null)
                        .map(el => {
                            const title = el.querySelector('.card-title');
                            const header = el.querySelector('.card-hdr');
                            const pills = header ? header.querySelectorAll('.badge')
                                : title?.parentElement.querySelectorAll(':scope > .badge');
                            return {
                                title: title?.innerText.trim() || el.innerText.trim().slice(0, 60),
                                pills: Array.from(pills || [], pill => pill.innerText)
                            };
                        })""")
            pg.click('[data-tab="command"]')
            pg.wait_for_timeout(500)
            extra_info["gaps_drawn"] = pg.evaluate('''() => { const c = document.querySelector('[data-metric="rates.funding_stress_5d"] desc[data-gaps]'); return c ? Number(c.dataset.gaps) : 0; }''')
            br.close()
    finally:
        srv.shutdown()
    fails += scan_pills(cards)
    if "data/nzd/regime.json" not in served:
        fails.append("el panel no leyó data/nzd/regime.json (no hay datos que comprobar)")
    fails += scan(texts)
    fails += js_errors
    if any(len(texts.get(t, "")) < 200 for t in TABS):
        fails.append("alguna pestaña salió casi vacía: %s" % {t: len(texts.get(t, "")) for t in TABS})
    cmd = texts.get("command") or ""
    # t547u/t548u · orden expresa de Sander 6-dic-2026: la fase REPOSICION se pinta «REPLENISHMENT» (antes se exigía «REPOSICIÓN»)
    if "REPLENISHMENT" not in cmd:
        fails.append("pestaña COMMAND: no aparece «REPLENISHMENT» (tarjeta de fase o marca del blotter)")
    # t557u · marcas propias del NZD
    if "ERA_THIN" not in cmd:
        fails.append("pestaña COMMAND: falta la marca ERA_THIN del funding (era corta: ESTRÉS bloqueado)")
    if "APPROXIMATION" not in cmd:
        fails.append("pestaña COMMAND: faltan las etiquetas de aproximación")
    if "Seasonality" not in cmd:
        fails.append("pestaña COMMAND: falta el aviso estacional del flujo fiscal")
    if "COHERENT" not in cmd:
        fails.append("pestaña COMMAND: falta la tarjeta de coherencia OCR (ODR = OCR, ORRF = OCR + 50)")
    if "does not drain ESAS" not in cmd or "LGFA" not in cmd:
        fails.append("pestaña COMMAND: faltan las ventas LSAP a la NZDM (no drenan ESAS) y las ventas LGFA (drenan) por separado")
    if "external layer" not in cmd.lower() or ("monthly · context" not in cmd.lower() and "no current monthly datum" not in cmd.lower()):
        fails.append("pestaña COMMAND: falta la capa externa con la tarjeta de China «monthly · context» (t561u)")
    if extra_info.get("gaps_expected") and not extra_info.get("gaps_drawn"):
        fails.append("gráfica del funding: el histórico tiene días sin dato y no se pintan como hueco")
    for x in fails:
        print("FAIL", x)
    print("tests_nzd_t557u_panel: %d fallos (pestañas %s, píldora «%s»)" % (len(fails), ", ".join(TABS), pill))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
