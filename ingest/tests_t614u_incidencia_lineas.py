"""t614u (orden de Sander, 9-dic-2026, punto 1) · la incidencia de una barrera guarda TODAS las líneas de error, no solo la última.
Archivo nuevo (no modifica ningún test existente). Caso real: el 9-dic el validador del NZD imprimió
    SCHEMA banking signals/score -> None is not of type 'number'
    banking       ERR as_of=2026-12-04 health=fresh signal=NO DATA
    SCHEMA rates signals/score -> None is not of type 'number'
    rates         ERR as_of=2026-12-07 health=fresh signal=SIN DATO NUEVO
y la incidencia guardó solo la última, sin la causa."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import t608u_prebarrier as P  # noqa: E402

VALIDATOR_OUT = """central_bank  OK as_of=2026-12-08 health=fresh signal=NEUTRAL
fiscal        OK as_of=2026-12-08 health=fresh signal=NEUTRAL
SCHEMA banking signals/score -> None is not of type 'number'
banking       ERR as_of=2026-12-04 health=fresh signal=NO DATA
SCHEMA rates signals/score -> None is not of type 'number'
rates         ERR as_of=2026-12-07 health=fresh signal=SIN DATO NUEVO
"""


class Lineas(unittest.TestCase):
    def test_validador_guarda_las_cuatro_lineas_en_orden(self):
        self.assertEqual(P.error_lines(VALIDATOR_OUT), [
            "SCHEMA banking signals/score -> None is not of type 'number'",
            "banking       ERR as_of=2026-12-04 health=fresh signal=NO DATA",
            "SCHEMA rates signals/score -> None is not of type 'number'",
            "rates         ERR as_of=2026-12-07 health=fresh signal=SIN DATO NUEVO"])

    def test_las_lineas_ok_no_entran(self):
        self.assertFalse(any(" OK " in x for x in P.error_lines(VALIDATOR_OUT)))

    def test_mas_de_tres_fail_y_la_excepcion(self):
        out = "\n".join(["FAIL a %d" % i for i in range(6)] + ["Traceback (most recent call last):", "KeyError: 'x'"])
        got = P.error_lines(out)
        self.assertEqual(got[:6], ["FAIL a %d" % i for i in range(6)])
        self.assertEqual(got[-1], "KeyError: 'x'")

    def test_gate_missing_heartbeat(self):
        out = "GATE FAIL x\nMISSING data/nzd/rates.json\nHEARTBEAT rates missing generated_at/as_of\nok y"
        self.assertEqual(len(P.error_lines(out)), 3)

    def test_sin_patron_deja_la_ultima_linea(self):
        self.assertEqual(P.error_lines("uno\ndos\ntres\n"), ["tres"])

    def test_acotado_y_sin_secretos(self):
        out = "\n".join("FAIL %d host 10.1.2.3 token=abc" % i for i in range(100))
        got = P.error_lines(out)
        self.assertEqual(len(got), P.MAX_LINES)
        self.assertTrue(all("10.1.2.3" not in x and "abc" not in x for x in got))

    def test_incidencia_completa(self):
        inc = P.incident("nzd", "ingest.validate", 1, VALIDATOR_OUT, env={"GITHUB_RUN_ID": "1", "GITHUB_REPOSITORY": "o/r"})
        self.assertEqual(len(inc["lines"]), 4)
        self.assertTrue(inc["line"].startswith("SCHEMA banking signals/score"))
        self.assertIn("rates         ERR as_of=2026-12-07", inc["line"])

    def test_de_extremo_a_extremo_con_el_wrapper(self):
        code = "import sys\nsys.stdout.write(%r)\nsys.exit(1)" % VALIDATOR_OUT
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = P.main(["--ccy", "nzd", "--barrier", "ingest.validate", "--root", d, "--no-publish", "--", sys.executable, "-c", code])
            self.assertEqual(rc, 1)
            with open(os.path.join(d, "logs", "nzd", "prebarrier_incident.json"), encoding="utf-8") as f:
                i = json.load(f)["incidents"][-1]
            self.assertEqual(len(i["lines"]), 4)
            self.assertTrue(any(x.startswith("SCHEMA rates") for x in i["lines"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
