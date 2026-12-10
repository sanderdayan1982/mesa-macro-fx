"""t614u (orden de Sander, 9-dic-2026, punto 4) · prueba en seco del refresco de las 8 monedas en el CI de cada PR.
Archivo nuevo (no modifica ningún test existente). Cubre, sin red y en segundos (la prueba en seco de verdad corre en el job
refresh-dryrun de smoke-panel-check, no aquí):
  1) los workflows son YAML válido (lección de la #51) y smoke-panel-check lleva el job refresh-dryrun: en cada PR, matriz de las
     8 monedas sin fail-fast, que llama a tools/t614u_refresh_dryrun.py, solo lectura (sin push, sin commit, sin secretos);
  2) las barreras de la prueba en seco son las del refresco real: ingest.validate, tests_v04 --ccy activation, tests_t548u_en y
     t563u_refresh_gate --run-tests, y los refresh*.yml siguen corriendo validate y la barrera t563u --run-tests;
  3) una barrera rota pone la prueba en rojo con la moneda, la barrera y TODAS las líneas de error (no solo la última);
     se corren todas las barreras aunque falle la primera; ingest.run con rc 2 (errores de fuente) no es rotura, otro rc sí;
  4) sin forma de cortar la red, la prueba falla (nunca corre con red); el ingest corre con el prefijo sin red."""
from __future__ import annotations

import contextlib
import glob
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import t614u_refresh_dryrun as D  # noqa: E402

CCYS = ["usd", "eur", "gbp", "jpy", "aud", "nzd", "cad", "chf"]


def _read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read()


class Workflow(unittest.TestCase):
    def test_workflows_son_yaml_valido(self):
        import yaml
        files = sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml")))
        self.assertTrue(files)
        for f in files:
            with self.subTest(f=os.path.basename(f)):
                self.assertIsInstance(yaml.safe_load(open(f, encoding="utf-8")), dict)

    def test_job_refresh_dryrun_en_cada_pr(self):
        import yaml
        txt = _read(".github/workflows/smoke-panel-check.yml")
        wf = yaml.safe_load(txt)
        on = wf.get("on", wf.get(True))   # PyYAML lee «on» como True
        self.assertIn("pull_request", on)
        self.assertEqual(wf["permissions"], {"contents": "read"})
        self.assertIn("smoke", wf["jobs"])   # el smoke de siempre sigue ahí
        job = wf["jobs"]["refresh-dryrun"]
        self.assertIs(job["strategy"]["fail-fast"], False)
        self.assertEqual(job["strategy"]["matrix"]["ccy"], CCYS)
        runs = "\n".join(s.get("run", "") for s in job["steps"])
        self.assertIn("python tools/t614u_refresh_dryrun.py --ccy ${{ matrix.ccy }}", runs)
        self.assertIn("pip install -r requirements.txt -r requirements-test.txt pyyaml numpy scipy", runs)
        self.assertIn("playwright install --with-deps chromium", runs)
        # t627u (orden de Sander 10-dic-2026, punto 1): la prueba en seco entra como INFORMATIVA: corre en cada PR y enseña en el resumen
        # todas las líneas de error por moneda, pero no bloquea la fusión (continue-on-error a nivel de job). Test nuevo de esta PR (no está
        # en main): se adapta aquí; cuando pase a obligatoria en su propia PR, esta comprobación se invertirá en esa PR.
        self.assertIs(job.get("continue-on-error"), True)
        self.assertNotIn("continue-on-error", wf["jobs"]["smoke"])   # el smoke sigue siendo bloqueante
        self.assertNotRegex(runs, r"git (push|commit|add)\b")
        self.assertNotIn("secrets.", txt)
        self.assertNotIn("[skip netlify]", txt)


class Barreras(unittest.TestCase):
    def test_mismas_barreras_que_el_refresco_real(self):
        for c in CCYS:
            names = [n for n, _ in D.barriers(c)]
            self.assertEqual(names, ["ingest.validate", "tests_v04 --ccy activation", "tests_t548u_en", "t563u_refresh_gate --run-tests"])
            argv = dict(D.barriers(c))
            self.assertEqual(argv["ingest.validate"][1:], ["-m", "ingest.validate", "--ccy", c])
            self.assertEqual(argv["tests_v04 --ccy activation"][1:], ["-m", "ingest.tests_v04", "--ccy", "activation"])
            self.assertEqual(argv["tests_t548u_en"][1:], ["-m", "ingest.tests_t548u_en"])
            self.assertEqual(argv["t563u_refresh_gate --run-tests"][1:], ["tools/t563u_refresh_gate.py", "--ccy", c, "--no-log", "--run-tests"])
        self.assertEqual(sorted(D.CCYS), sorted(CCYS))

    def test_los_refrescos_reales_usan_esas_barreras(self):
        txt = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, ".github/workflows/refresh*.yml")))
        for c in CCYS:
            if c == "cad":
                c = "${{ matrix.ccy }}"   # el CAD va por la matriz de refresh.yml
            self.assertIn("python -m ingest.validate --ccy %s" % c, txt)
            self.assertIn("tools/t563u_refresh_gate.py --ccy %s --run-tests" % c, txt)
        self.assertIn("python -m ingest.tests_v04 --ccy activation", txt)


class Rojo(unittest.TestCase):
    OUT_VALIDATE = ("central_bank  OK as_of=2026-12-08 health=fresh signal=NEUTRAL\n"
                    "SCHEMA banking signals/score -> None is not of type 'number'\n"
                    "banking       ERR as_of=2026-12-04 health=fresh signal=NO DATA\n"
                    "SCHEMA rates signals/score -> None is not of type 'number'\n"
                    "rates         ERR as_of=2026-12-07 health=fresh signal=SIN DATO NUEVO\n")

    def test_error_lines_da_todas(self):
        e = D.error_lines(self.OUT_VALIDATE)
        self.assertEqual(len(e), 4)
        self.assertIn("SCHEMA banking signals/score -> None is not of type 'number'", e)
        self.assertIn("rates         ERR as_of=2026-12-07 health=fresh signal=SIN DATO NUEVO", e)
        self.assertEqual(D.error_lines("algo raro\notra cosa\n"), ["algo raro", "otra cosa"])   # sin patrón: la salida entera

    def test_failed_gate_tests(self):
        out = "GATE TEST tests_nzd_t557u_panel 1\nGATE TEST tests_t548u_en 0\nGATE FAIL x\n"
        self.assertEqual(D.failed_gate_tests(out), ["tests_nzd_t557u_panel"])

    def _fake(self, rcs):
        calls = []

        def run(argv, cwd, timeout):
            calls.append(argv)
            key = " ".join(argv)
            for k, (rc, out) in rcs.items():
                if k in key:
                    return rc, out, 0.1
            return 0, "ok\n", 0.1
        return run, calls

    def _dry(self, rcs, ccy="nzd"):
        run, calls = self._fake(rcs)
        with mock.patch.object(D, "_run", run), mock.patch.object(D, "copy_tree", lambda dst: dst):
            res = D.dry_run(ccy, browser=True, net_prefix=["NONET"])
        return res, calls

    def test_barrera_rota_nombra_moneda_barrera_y_todas_las_lineas(self):
        res, calls = self._dry({"ingest.validate": (1, self.OUT_VALIDATE),
                                "t563u_refresh_gate": (1, "GATE TEST tests_nzd_t557u_panel 1\nGATE FAIL a\nGATE FAIL b\n"),
                                "ingest.tests_nzd_t557u_panel": (1, "FAIL pestaña COMMAND: x\nFAIL pestaña FISCAL: y\n")})
        self.assertFalse(res["ok"])
        self.assertEqual(calls[0][:1], ["NONET"])                       # el ingest corre sin red
        self.assertEqual(calls[0][1:], [sys.executable, "-m", "ingest.run", "--ccy", "nzd", "--lane", "all", "--no-rss"])
        names = [s["barrier"] for s in res["steps"]]
        self.assertEqual(names[:5], ["ingest.run (sin red)", "ingest.validate", "tests_v04 --ccy activation", "tests_t548u_en", "t563u_refresh_gate --run-tests"])
        self.assertIn("t563u_refresh_gate --run-tests › tests_nzd_t557u_panel", names)   # el test recortado se repite entero
        val = res["steps"][1]
        self.assertEqual(len(val["errors"]), 4)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            md = D.report([res], gh=True)
        out = buf.getvalue()
        self.assertIn("DRYRUN NZD ingest.validate rc=1 FAIL", out)
        self.assertIn("::error title=Refresco en seco NZD roto · ingest.validate::", out)
        self.assertIn("SCHEMA banking signals/score -> None is not of type 'number'%0A", out)
        self.assertIn("FAIL pestaña FISCAL: y", out)
        self.assertIn("DRYRUN NZD FAIL", out)
        self.assertTrue(any("NZD · ingest.validate" in x for x in md))

    def test_rc2_del_ingest_no_es_rotura_otro_rc_si(self):
        res, _ = self._dry({"ingest.run": (2, "regime=NEUTRAL errors=['x: no series returned']\n")})
        self.assertTrue(res["ok"], res)
        res, _ = self._dry({"ingest.run": (1, "Traceback (most recent call last):\nKeyError: 'foo'\n")})
        self.assertFalse(res["ok"])
        self.assertEqual(res["steps"][0]["errors"], ["Traceback (most recent call last):", "KeyError: 'foo'"])
        self.assertEqual(len(res["steps"]), 5)   # las barreras se corren igualmente

    def test_sin_forma_de_cortar_la_red_falla(self):
        with mock.patch.object(D.subprocess, "run", side_effect=OSError("no unshare")):
            with self.assertRaises(RuntimeError):
                D.no_net_prefix()
        with mock.patch.object(D, "no_net_prefix", side_effect=RuntimeError("no se puede cortar la red")), \
                mock.patch.object(D, "copy_tree", lambda dst: dst):
            res = D.dry_run("cad")
        self.assertFalse(res["ok"])
        self.assertEqual(res["steps"][0]["barrier"], "sin red")

    def test_main_sale_1_si_una_moneda_falla(self):
        fake = {"ccy": "cad", "ok": False, "steps": [{"barrier": "tests_t548u_en", "rc": 1, "ok": False, "secs": 0.1,
                "errors": ["FAIL data/cad/rates.json/signals/label_es: ruta dependiente esperada ausente"], "output": ""}]}
        with mock.patch.object(D, "dry_run", return_value=fake), mock.patch.dict(os.environ, {"GITHUB_ACTIONS": ""}):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = D.main(["--ccy", "cad"])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL en CAD", buf.getvalue())
        self.assertIn("rates.json/signals/label_es", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
