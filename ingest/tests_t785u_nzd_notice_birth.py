"""CORRECCION_10 · El aviso real de NZD se traduce donde nace y llega en inglés al registro del operador.
Archivo nuevo. Si falta la traducción, el original en español se queda y la barrera t563u sigue parando."""
import copy
import json
import os
import tempfile
import unittest

from ingest import texts_en as TE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = ("NZD_BILL_30D.csv: último dato 2026-12-23 anterior al mínimo por calendario "
        "2026-12-29 (hoy en Auckland 2027-01-01)")
REAL_EN = ("NZD_BILL_30D.csv: latest observation 2026-12-23 is earlier than calendar minimum "
           "2026-12-29 (today in Auckland 2027-01-01)")
PREFIXED = "nzd_b2_pipeline: " + REAL
EMBEDDED_EN = "the series did not arrive in the download (VPS B2 file in g8-macro-pipeline (" + REAL + ")) · the last official value of 23 Dec 2026 is kept"


class NzdNoticeBirth(unittest.TestCase):
    def test_real_notice_in_operator_log_becomes_english(self):
        log = {"entries": [{
            "timestamp": "2026-12-31T19:29:21+00:00",
            "type": "NZD_B2_SOURCE",
            "category": "system",
            "details": {"source": "rbnz_direct_backup", "check_failed": REAL, "corridor": {}},
        }, {
            "timestamp": "2026-12-31T19:29:21+00:00",
            "type": "REFRESH_AUTO",
            "category": "system",
            "details": {"errors": [PREFIXED]},
        }]}
        TE.translate_nzd_notice_obj(log)
        dumped = json.dumps(log, ensure_ascii=False)
        self.assertNotIn("último", dumped)
        self.assertIn(REAL_EN, dumped)
        self.assertIn("latest observation", dumped)

    def test_embedded_reason_becomes_english(self):
        out, ok = TE.translate_nzd_notice(EMBEDDED_EN)
        self.assertTrue(ok)
        self.assertNotIn("último", out)
        self.assertIn(REAL_EN, out)

    def test_missing_translation_keeps_spanish(self):
        odd = "NZD_BILL_30D.csv: último dato 2026-12-23 anterior al mínimo por calendario"
        out, ok = TE.translate_nzd_notice(odd)
        self.assertFalse(ok)
        self.assertEqual(out, odd)

    def test_birth_site_translates_before_storing(self):
        src = open(os.path.join(ROOT, "ingest", "run.py"), encoding="utf-8").read()
        self.assertIn("translate_nzd_notice", src)
        self.assertIn("translate_nzd_notice_obj", src)


if __name__ == "__main__":
    unittest.main()
