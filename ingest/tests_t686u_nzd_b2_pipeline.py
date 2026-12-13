"""t628u / t686u · NZD B2 desde el fichero del VPS en g8-macro-pipeline. Entradas fijas (t634u): ingest/fixtures/t686u_nzd_b2/ (copia de los
CSV publicados por el VPS el 13-dic-2026, últimas filas). Comprueba: lectura por Series Id, columnas esperadas, frescura por calendario,
filas PROXY fuera, respaldo comparado, y que un control fallido mantiene el último dato oficial con incidencia (nunca B2 en silencio)."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from datetime import date

from . import nzd_b2_pipeline as NB2
from . import source_regression as SR

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "t686u_nzd_b2")
NZ_TODAY = date(2026, 12, 14)  # lunes en Auckland → mínimo por calendario = miércoles 2026-12-09


def _fetch(overrides=None):
    overrides = overrides or {}

    def f(name):
        if name in overrides:
            return overrides[name]
        p = os.path.join(FIX, name)
        return open(p, encoding="utf-8").read() if os.path.exists(p) else None
    return f


class NzdB2Pipeline(unittest.TestCase):
    def test_lectura_y_claves(self):
        got, rep = NB2.read_pipeline(_fetch(), "2026-12-01", NZ_TODAY)
        self.assertEqual(rep["min_expected"], "2026-12-09")
        self.assertEqual(got["B2:INM.DB01.NZZV"][-1], ("2026-12-10", 3.17))
        self.assertEqual(set(NB2.DAILY.values()) | {"B2:INM.DN.NZK"}, set(got))
        self.assertEqual(sorted(rep["not_published"]), sorted(NB2.OPTIONAL.values()))

    def test_proxy_nunca_entra(self):
        got, _ = NB2.read_pipeline(_fetch(), "2026-12-01", NZ_TODAY)
        self.assertEqual(got["B2:INM.DN.NZK"], [("2026-12-04", 2.82), ("2026-12-08", 2.83), ("2026-12-09", 2.84)])

    def test_columnas_inesperadas(self):
        bad = "Fecha,Valor\n2026-12-10,3.17\n"
        with self.assertRaises(NB2.B2CheckError):
            NB2.read_pipeline(_fetch({"NZD_BILL_30D.csv": bad}), "2026-12-01", NZ_TODAY)

    def test_frescura_por_calendario(self):
        old = "Date,Value\n2026-12-04,3.1\n2026-12-08,3.13\n"
        with self.assertRaises(NB2.B2CheckError):
            NB2.read_pipeline(_fetch({"NZD_BOND_10Y.csv": old}), "2026-12-01", NZ_TODAY)
        self.assertEqual(NB2.min_expected(date(2026, 12, 16)), "2026-12-11")  # miércoles → viernes anterior (salta el fin de semana)

    def test_fichero_ausente_y_guion(self):
        with self.assertRaises(NB2.B2CheckError):
            NB2.read_pipeline(_fetch({"NZD_BILL_60D.csv": None}), "2026-12-01", NZ_TODAY)
        got = NB2.parse_csv("Date,Value\n2026-12-09,-\n2026-12-10,3.2\n", "x", NB2.HEADER)
        self.assertEqual(got, [("2026-12-10", 3.2)])  # «-» = sin dato, nunca 0

    def test_respaldo_comparado(self):
        got, _ = NB2.read_pipeline(_fetch(), "2026-12-01", NZ_TODAY)
        backup = {"B2:INM.DB01.NZZV": [("2026-12-10", 3.17), ("2026-12-09", 3.15)]}
        diffs = NB2.compare(got, backup)
        self.assertEqual(len(diffs), 1)
        self.assertIn("2026-12-09", diffs[0])

    def test_control_fallido_mantiene_con_incidencia(self):
        from . import run as R
        hist = tempfile.mkdtemp()
        try:
            for key in NB2.ENTRIES:
                with open(os.path.join(hist, "%s.csv" % key), "w") as f:
                    f.write("date,%s\n2026-12-03,3.0\n2026-12-04,3.1\n" % key)
            SR.configure("nzd", True)
            data, errors = {}, []
            old = "Date,Value\n2026-12-04,3.1\n"

            def direct():
                raise RuntimeError("403 RBNZ")
            rep = R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, os.path.join(hist, "oplog.json"),
                                          fetch_text=_fetch({"NZD_BILL_30D.csv": old}), direct=direct, nz_today=NZ_TODAY)
            self.assertIn("check_failed", rep)
            self.assertTrue(any(e.startswith("nzd_b2_pipeline") for e in errors))
            self.assertFalse([k for k in data if k in NB2.ENTRIES])
            names = {ev["name"] for ev in SR.events()}
            self.assertEqual(names, set(NB2.ENTRIES))
            self.assertTrue(all(ev["stored_last"] == "2026-12-04" for ev in SR.events()))
            # con el fichero bueno: las 7 diarias entran y solo los swaps (no publicados por el VPS) quedan mantenidos
            SR.configure("nzd", True)
            data, errors = {}, []
            rep = R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, os.path.join(hist, "oplog.json"),
                                          fetch_text=_fetch(), direct=direct, nz_today=NZ_TODAY)
            self.assertNotIn("check_failed", rep)
            self.assertEqual(data["B2:INM.DB01.NZZV"][-1], ("2026-12-10", 3.17))
            self.assertEqual({ev["name"] for ev in SR.events()}, {k for k in NB2.ENTRIES if "DS" in k})
        finally:
            SR.configure(None, False)
            shutil.rmtree(hist, ignore_errors=True)


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(NzdB2Pipeline))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
