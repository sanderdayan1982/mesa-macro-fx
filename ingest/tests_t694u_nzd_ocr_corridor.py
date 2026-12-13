"""t694u (orden de Sander 13-dic-2026): OCR / ODR / ORRF del NZD sin acceso directo a la RBNZ.
OCR desde data/NZD_OCR.csv del pipeline solo después del último dato oficial; ODR = OCR y ORRF = OCR + 50 pb (documentado por la RBNZ).
Fixtures en línea, sin red. Ejecutar: python -m ingest.tests_t694u_nzd_ocr_corridor"""
import sys
import unittest
from datetime import date

from . import nzd_b2_pipeline as NB2

OCR_CSV = "DATE,OPEN,HIGH,LOW,CLOSE,VOLUME\n20261203,2.75,2.75,2.75,2.75,0\n20261204,2.75,2.75,2.75,2.75,0\n20261205,2.75,2.75,2.75,2.75,0\n" \
          "20261207,2.75,2.75,2.75,2.75,0\n20261209,2.75,2.75,2.75,2.75,0\n20261210,3.0000,3.0000,3.0000,3.0000,0\n20261211,3.0,3.0,3.0,3.0,0\n" \
          "20261214,-,-,-,-,0\n"
HIST_LAST = {NB2.OCR: "2026-12-04", NB2.ODR: "2026-12-04", NB2.ORRF: "2026-12-04"}
HIST_OCR = [("2026-12-03", 2.75), ("2026-12-04", 2.75)]
NZ = date(2026, 12, 14)


def ft(files):
    return lambda name: files.get(name)


class Corridor(unittest.TestCase):
    def test_ocr_only_after_official_and_weekdays(self):
        got = {}
        rep = NB2.complete_corridor(got, HIST_LAST, HIST_OCR, ft({"NZD_OCR.csv": OCR_CSV}), NZ)
        self.assertEqual(got[NB2.OCR], [("2026-12-07", 2.75), ("2026-12-09", 2.75), ("2026-12-10", 3.0), ("2026-12-11", 3.0)])
        self.assertEqual(rep["ocr_from_policy_file"]["n"], 4)  # 05-12 es sábado; «-» del 14-12 = sin dato, nunca 0

    def test_odr_equals_ocr_orrf_plus_50(self):
        got = {}
        rep = NB2.complete_corridor(got, HIST_LAST, HIST_OCR, ft({"NZD_OCR.csv": OCR_CSV}), NZ)
        self.assertEqual(dict(got[NB2.ODR])["2026-12-10"], 3.0)
        self.assertEqual(dict(got[NB2.ORRF])["2026-12-10"], 3.5)
        self.assertNotIn("2026-12-04", dict(got[NB2.ODR]))  # nunca reescribe la historia oficial
        self.assertIn("rbnz.govt.nz", rep["derived_" + NB2.ORRF]["doc"])

    def test_official_files_win(self):
        got = {NB2.OCR: [("2026-12-10", 3.0)], NB2.ODR: [("2026-12-10", 3.0)], NB2.ORRF: [("2026-12-10", 3.5)]}
        NB2.complete_corridor(got, HIST_LAST, HIST_OCR, ft({"NZD_OCR.csv": OCR_CSV}), NZ)
        self.assertEqual(got[NB2.OCR], [("2026-12-10", 3.0), ("2026-12-11", 3.0)])
        self.assertEqual(got[NB2.ODR], [("2026-12-10", 3.0), ("2026-12-11", 3.0)])

    def test_missing_file_keeps_last_official(self):
        got = {}
        rep = NB2.complete_corridor(got, HIST_LAST, HIST_OCR, ft({}), NZ)
        self.assertEqual(got, {})
        self.assertTrue(rep["ocr_policy_file_missing"])

    def test_bad_header_raises(self):
        with self.assertRaises(NB2.B2CheckError):
            NB2.parse_ocr_policy("Fecha,OCR\n2026-12-03,2.75\n")


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    print("CHECK tests_t694u_nzd_ocr_corridor %d" % (len(r.failures) + len(r.errors)))
    sys.exit(1 if (r.failures or r.errors) else 0)
