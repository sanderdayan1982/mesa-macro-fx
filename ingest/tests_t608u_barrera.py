"""t608u (orden de Sander, 8-dic-2026) · §2.2 barrera previa de los refrescos visible y alineada.
Archivo nuevo (no modifica ningún test existente). Cubre:
  1) apply_v04.APPROVED ya no trae CHF y config/chf.json queda como estaba (regime.dual.v04 vacío);
  2) tests_v04 --ccy activation sale limpio sobre los datos actuales y su lista de monedas es la de apply_v04.APPROVED;
  3) si falta v03_shadow, o config y APPROVED se desalinean, falla con moneda, capa y qué falta, nunca con un KeyError;
  4) smoke.sh y smoke-panel-check llevan tests_v04 --ccy activation; los 8 refrescos pasan por t608u_prebarrier;
  5) t608u_prebarrier: pasa limpio si el comando pasa; si falla escribe la incidencia con el run y la línea del error, sale con el mismo rc;
  6) /mesa/ (ESTADO) pinta la incidencia con el run y la línea, y la oculta cuando hay un refresco posterior correcto (navegador;
     obligatorio con T531U_REQUIRE_BROWSER=1, como los demás tests de panel)."""
from __future__ import annotations

import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import apply_v04 as A  # noqa: E402
from ingest import tests_v04 as T  # noqa: E402
from tools import t608u_prebarrier as P  # noqa: E402

RAW = "https://raw.githubusercontent.com/sanderdayan1982/mesa-macro-fx/main/"


def _read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def _activation():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = T.main_activation()
    return rc, out.getvalue()


class Aprobadas(unittest.TestCase):
    def test_chf_fuera_de_approved_y_config_intacta(self):
        self.assertNotIn("chf", A.APPROVED)
        self.assertNotIn("chf", A.CCYS)
        self.assertIn("sustituido por t569u (A+B, ±0,25), 7-dic-2026", _read("ingest/apply_v04.py"))
        dual = json.load(open(os.path.join(ROOT, "config/chf.json"), encoding="utf-8"))["regime"]["dual"]
        self.assertFalse(dual.get("v04"))   # t569u: config/chf.json manda y no se toca

    def test_activation_usa_la_lista_de_apply_v04(self):
        # el resultado global (0/1) lo da el CHECK tests_v04_activation del smoke; aquí: la lista que se recorre es la de APPROVED y
        # ningún fallo sale como excepción (todo fallo es una línea «FAIL moneda capa: …»)
        rc, out = _activation()
        self.assertIn(rc, (0, 1))
        self.assertNotIn("Traceback", out)
        self.assertNotIn("chf fiscal", out)
        for ccy, blocks in A.APPROVED.items():
            cfg = json.load(open(os.path.join(ROOT, "config/%s.json" % ccy), encoding="utf-8"))["regime"]["dual"].get("v04") or {}
            for b in blocks:
                if (cfg.get(b) or {}).get("active"):
                    self.assertRegex(out, r"(?m)^ok   %s %s: engine 0\.4" % (ccy, b))

    def test_falta_v03_shadow_mensaje_claro(self):
        from ingest import engine as E
        real = E.classify_regime

        def sin_sombra(*a, **k):
            reg = real(*a, **k)
            reg["regimes"]["fiscal"].pop("v03_shadow", None)
            return reg
        E.classify_regime = sin_sombra
        try:
            rc, out = _activation()   # una excepción (KeyError) haría fallar el test aquí
        finally:
            E.classify_regime = real
        self.assertEqual(rc, 1)
        fails = [x for x in out.splitlines() if x.startswith("FAIL")]
        self.assertTrue(any(re.match(r"FAIL (CAD|AUD|JPY|EUR) fiscal: falta v03_shadow en regime\.regimes\.fiscal", x) for x in fails), fails)
        self.assertFalse(any("KeyError" in x for x in out.splitlines()))

    def test_desalineacion_config_vs_approved_dice_moneda_y_capa(self):
        real = dict(A.APPROVED)
        A.APPROVED["chf"] = {"fiscal": {"injection_enter": 0.034, "injection_exit": 0.0092, "drain_enter": -0.0701, "drain_exit": -0.0392}}
        try:
            rc, out = _activation()
        finally:
            A.APPROVED.clear()
            A.APPROVED.update(real)
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"FAIL CHF: apply_v04\.APPROVED pide las capas v04 \['fiscal'\] y config/chf\.json tiene \[\] \(faltan en config: \['fiscal'\]")
        # a la inversa: la config lleva capas v04 que APPROVED no tiene
        cad = A.APPROVED.pop("cad")
        try:
            rc, out = _activation()
        finally:
            A.APPROVED["cad"] = cad
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"FAIL CAD: config/cad\.json lleva capas v04 \['fiscal'\] que apply_v04\.APPROVED no tiene")


class Cableado(unittest.TestCase):
    def test_smoke_y_panel_check(self):
        smoke = _read("tools/smoke.sh")
        self.assertRegex(smoke, r'run "tests_v04_activation" "\$PY" -m ingest\.tests_v04 --ccy activation')
        panel = _read(".github/workflows/smoke-panel-check.yml")
        self.assertIn("bash tools/smoke.sh", panel)
        self.assertRegex(panel, r"pip install -r requirements\.txt -r requirements-test\.txt pyyaml numpy scipy")
        self.assertEqual(len(re.findall(r"pip install -r requirements\.txt pyyaml numpy scipy", _read(".github/workflows/maintenance-agent.yml"))), 2)

    def test_workflows_son_yaml_valido(self):
        # t608u: un «: » dentro de un name sin comillas dejó los 8 refrescos como YAML inválido en la primera versión de la PR #51
        import yaml
        for f in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml"))):
            with self.subTest(f=os.path.basename(f)):
                self.assertIsInstance(yaml.safe_load(open(f, encoding="utf-8")), dict)

    def test_los_ocho_refrescos_pasan_por_el_wrapper(self):
        seen = set()
        for f in glob.glob(os.path.join(ROOT, ".github/workflows/refresh*.yml")):
            s = open(f, encoding="utf-8").read()
            self.assertNotRegex(s, r"(?m)^\s+run: python -m ingest\.validate --ccy", f)
            for m in re.finditer(r"t608u_prebarrier\.py --ccy (\S+(?: \S+ \S+)?) --barrier \"ingest\.validate\" -- python -m ingest\.validate --ccy (\S+(?: \S+ \S+)?)\n", s):
                self.assertEqual(m.group(1), m.group(2))
                seen.add(m.group(1))
        self.assertEqual(seen, {"usd", "eur", "jpy", "gbp", "aud", "nzd", "chf", "${{ matrix.ccy }}"})   # cad va por la matriz de refresh.yml
        usd = _read(".github/workflows/refresh-usd.yml")
        self.assertIn('t608u_prebarrier.py --ccy usd --barrier "tests_v04 --ccy activation" -- python -m ingest.tests_v04 --ccy activation', usd)
        self.assertNotRegex(usd, r"(?m)^\s+python -m ingest\.tests_v04 --ccy activation")   # el alcance (todas las monedas) no cambia: es el mismo comando


class Wrapper(unittest.TestCase):
    def test_pasa_limpio(self):
        with tempfile.TemporaryDirectory() as d:
            rc = P.main(["--ccy", "usd", "--barrier", "x", "--root", d, "--", sys.executable, "-c", "print('ok')"])
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(os.path.join(d, "logs", "usd", "prebarrier_incident.json")))

    def test_falla_con_run_y_linea(self):
        code = "print('ok algo'); print('FAIL chf config: dual.version 0.4 on [\\'fiscal\\']'); raise KeyError('v03_shadow')"
        with tempfile.TemporaryDirectory() as d:
            env = {"GITHUB_RUN_ID": "47910177354", "GITHUB_REPOSITORY": "sanderdayan1982/mesa-macro-fx"}
            old = {k: os.environ.get(k) for k in env}
            os.environ.update(env)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = P.main(["--ccy", "usd", "--barrier", "tests_v04 --ccy activation", "--root", d, "--no-publish", "--", sys.executable, "-c", code])
            finally:
                for k, v in old.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
            self.assertEqual(rc, 1)
            j = json.load(open(os.path.join(d, "logs", "usd", "prebarrier_incident.json"), encoding="utf-8"))
            i = j["incidents"][-1]
            self.assertEqual((i["ccy"], i["barrier"], i["run"], i["published"], i["rc"]), ("usd", "tests_v04 --ccy activation", "47910177354", False, 1))
            self.assertEqual(i["run_url"], "https://github.com/sanderdayan1982/mesa-macro-fx/actions/runs/47910177354")
            self.assertTrue(i["line"].startswith("FAIL chf config: dual.version 0.4"), i["line"])
            self.assertTrue(any("KeyError" in x for x in i["lines"]), i["lines"])

    def test_limpia_ip_y_claves_y_acota_el_historial(self):
        self.assertEqual(P.scrub("conexión a 10.20.30.40 api_key=abc123 ok"), "conexión a [ip] api_key=[oculto] ok")
        with tempfile.TemporaryDirectory() as d:
            for n in range(P.KEEP + 5):
                P.append_incident(d, "eur", {"at": "2026-12-08T00:00:%02d+00:00" % n, "barrier": "b", "line": str(n)})
            j = json.load(open(os.path.join(d, "logs", "eur", "prebarrier_incident.json"), encoding="utf-8"))
            self.assertEqual(len(j["incidents"]), P.KEEP)
            self.assertEqual(j["incidents"][-1]["line"], str(P.KEEP + 4))


class Mesa(unittest.TestCase):
    def _issues(self, incident_at, usd_generated_at=None):
        from playwright.sync_api import sync_playwright
        inc = {"order": "t608u", "incidents": [{"at": incident_at, "ccy": "usd", "barrier": "tests_v04 --ccy activation", "rc": 1, "run": "47910177354",
                                                "run_url": "https://github.com/sanderdayan1982/mesa-macro-fx/actions/runs/47910177354",
                                                "line": "FAIL chf config: dual.version 0.4 on ['fiscal'] <b>x</b>", "published": False}]}
        handler = partial(SimpleHTTPRequestHandler, directory=ROOT)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                browser = driver.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 950})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))

                def reply(route):
                    suffix = route.request.url.split("/main/", 1)[1].split("?", 1)[0]
                    hdr = {"content-type": "application/json", "access-control-allow-origin": "*"}
                    if suffix == "logs/usd/prebarrier_incident.json":
                        return route.fulfill(body=json.dumps(inc), headers=hdr)
                    path = os.path.join(ROOT, suffix)
                    if suffix == "data/usd/regime.json" and usd_generated_at:
                        j = json.load(open(path, encoding="utf-8"))
                        j["generated_at"] = usd_generated_at
                        return route.fulfill(body=json.dumps(j), headers=hdr)
                    if os.path.isfile(path):
                        return route.fulfill(path=path, headers=hdr)
                    route.fulfill(status=404, headers={"access-control-allow-origin": "*"})
                page.route(RAW + "**", reply)
                page.goto("http://127.0.0.1:%d/mesa/index.html" % server.server_address[1])
                # misma orden de Sander, 26-dic-2026 (idioma): la página dice «Loading…»; con «Cargando» no esperaba a que terminara de cargar
                page.wait_for_function("() => document.getElementById('msg').textContent.indexOf('Loading') < 0", timeout=30000)
                html = page.locator("#issues").inner_html()
                text = page.locator("#issues").inner_text()
                link = page.locator("#issues a[href*='/actions/runs/47910177354']").count()
                browser.close()
                self.assertFalse(errors, errors)
                return html, text, link
            finally:
                server.shutdown()

    def test_incidencia_visible_y_se_resuelve(self):
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError:
            if os.environ.get("T531U_REQUIRE_BROWSER") == "1":
                self.fail("playwright obligatorio (T531U_REQUIRE_BROWSER=1)")
            self.skipTest("sin playwright")
        usd = json.load(open(os.path.join(ROOT, "data/usd/regime.json"), encoding="utf-8")).get("generated_at")
        # incidencia POSTERIOR al último refresco bueno: se ve, con barrera, run y línea del error (y el HTML del error escapado)
        html, text, link = self._issues("2099-01-01T00:00:00+00:00")
        # Orden de Sander, 26-dic-2026: «Sí, publica», a la pregunta «¿Publico Mesa Macro y paso al inglés esas dos pruebas?». Solo cambia el idioma del texto buscado
        self.assertIn('USD · pre-publication check "tests_v04 --ccy activation" failed', text)
        self.assertIn("run 47910177354", text)
        self.assertIn("FAIL chf config: dual.version 0.4 on ['fiscal'] <b>x</b>", text)
        self.assertNotIn("<b>x</b>", html)
        self.assertEqual(link, 1)
        # incidencia ANTERIOR al refresco: ya está resuelta y no se pinta
        html, text, link = self._issues("2000-01-01T00:00:00+00:00")
        self.assertNotIn("pre-publication check", text)
        self.assertEqual(link, 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
