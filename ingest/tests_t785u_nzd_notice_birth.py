"""CORRECCION_10 · El aviso real de NZD se traduce donde nace y llega en inglés al registro publicado.
El original en español del operador no se reescribe. Si falta la traducción, el original se queda y la barrera t563u sigue parando."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from datetime import date

from ingest import nzd_b2_pipeline as NB2
from ingest import run as R
from ingest import source_regression as SR
from ingest import texts_en as TE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "t686u_nzd_b2")
NZ_TODAY = date(2026, 12, 14)
REAL = ("NZD_BILL_30D.csv: último dato 2026-12-23 anterior al mínimo por calendario "
        "2026-12-29 (hoy en Auckland 2027-01-01)")
REAL_EN = ("NZD_BILL_30D.csv: latest observation 2026-12-23 is earlier than calendar minimum "
           "2026-12-29 (today in Auckland 2027-01-01)")
PREFIXED = "nzd_b2_pipeline: " + REAL
EMBEDDED_EN = "the series did not arrive in the download (VPS B2 file in g8-macro-pipeline (" + REAL + ")) · the last official value of 23 Dec 2026 is kept"

# Los ocho avisos que puede lanzar nzd_b2_pipeline.py (con y sin prefijo nzd_b2_pipeline:).
EIGHT = [
    ("NZD_BILL_30D.csv: no está en g8-macro-pipeline",
     "NZD_BILL_30D.csv: missing from g8-macro-pipeline"),
    ("NZD_BILL_30D.csv: sin filas",
     "NZD_BILL_30D.csv: no rows"),
    ("NZD_BILL_30D.csv: HTTP 404 en GitHub raw",
     "NZD_BILL_30D.csv: HTTP 404 on GitHub raw"),
    ("NZD_BILL_30D.csv: columnas ['Fecha', 'Valor'], se esperaban ['Date', 'Value']",
     "NZD_BILL_30D.csv: columns ['Fecha', 'Valor'], expected ['Date', 'Value']"),
    ("NZD_BILL_30D.csv: fecha no ISO «31/12/2026»",
     "NZD_BILL_30D.csv: non-ISO date «31/12/2026»"),
    ("NZD_OCR.csv: fecha no válida «2026-13-40»",
     "NZD_OCR.csv: invalid date «2026-13-40»"),
    ("NZD_BILL_30D.csv: valor no numérico «abc» (2026-12-10)",
     "NZD_BILL_30D.csv: non-numeric value «abc» (2026-12-10)"),
    ("NZD_BILL_30D.csv: último dato 2026-12-04 anterior al mínimo por calendario 2026-12-09 (hoy en Auckland 2026-12-14)",
     "NZD_BILL_30D.csv: latest observation 2026-12-04 is earlier than calendar minimum 2026-12-09 (today in Auckland 2026-12-14)"),
]


def _fetch(overrides=None):
    overrides = overrides or {}

    def f(name):
        if name in overrides:
            val = overrides[name]
            if isinstance(val, Exception):
                raise val
            return val
        p = os.path.join(FIX, name)
        return open(p, encoding="utf-8").read() if os.path.exists(p) else None
    return f


def _hist():
    hist = tempfile.mkdtemp()
    for key in NB2.ENTRIES:
        with open(os.path.join(hist, "%s.csv" % key), "w", encoding="utf-8") as f:
            f.write("date,%s\n2026-12-03,3.0\n2026-12-04,3.1\n" % key)
    return hist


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

    def test_eight_notices_with_and_without_prefix(self):
        self.assertEqual(len(EIGHT), 8)
        for es, en in EIGHT:
            out, ok = TE.translate_nzd_notice(es)
            self.assertTrue(ok, es)
            self.assertEqual(out, en, es)
            pref = "nzd_b2_pipeline: " + es
            out_p, ok_p = TE.translate_nzd_notice(pref)
            self.assertTrue(ok_p, pref)
            self.assertEqual(out_p, "nzd_b2_pipeline: " + en, pref)

    def test_eight_notices_by_executing_birth_function(self):
        """Ejecuta _nzd_b2_from_pipeline con un aviso falso y mira la salida: español en check_failed, inglés en errors."""
        cases = [
            ("missing", _fetch({"NZD_BILL_30D.csv": None}), EIGHT[0]),
            ("empty", _fetch({"NZD_BILL_30D.csv": "Date,Value\n"}), EIGHT[1]),
            ("http", _fetch({"NZD_BILL_30D.csv": NB2.B2CheckError("NZD_BILL_30D.csv: HTTP 404 en GitHub raw")}), EIGHT[2]),
            ("cols", _fetch({"NZD_BILL_30D.csv": "Fecha,Valor\n2026-12-10,3.17\n"}), EIGHT[3]),
            ("iso", _fetch({"NZD_BILL_30D.csv": "Date,Value\n31/12/2026,3.17\n"}), EIGHT[4]),
            ("num", _fetch({"NZD_BILL_30D.csv": "Date,Value\n2026-12-10,abc\n"}), EIGHT[6]),
            ("stale", _fetch({"NZD_BILL_30D.csv": "Date,Value\n2026-12-04,3.1\n"}), EIGHT[7]),
        ]
        hist = _hist()
        try:
            SR.configure("nzd", True)
            for name, fetch, (es, en) in cases:
                data, errors = {}, []
                oplog = os.path.join(hist, "oplog_%s.json" % name)

                def direct():
                    raise RuntimeError("403 RBNZ")

                rep = R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, oplog,
                                              fetch_text=fetch, direct=direct, nz_today=NZ_TODAY)
                self.assertEqual(rep.get("check_failed"), es, name)
                self.assertEqual(rep.get("check_failed_en"), en, name)
                joined = " | ".join(errors)
                self.assertIn("nzd_b2_pipeline: " + es, joined, name)
                pub = TE.translate_nzd_notice("nzd_b2_pipeline: " + es)
                self.assertTrue(pub[1], name)
                self.assertEqual(pub[0], "nzd_b2_pipeline: " + en, name)
                log = json.load(open(oplog, encoding="utf-8"))
                dumped = json.dumps(log, ensure_ascii=False)
                self.assertIn(es, dumped, name)
                self.assertNotIn(en, dumped, name)
        finally:
            SR.configure(None, False)
            shutil.rmtree(hist, ignore_errors=True)

    def test_ocr_invalid_date_corridor_error_keeps_spanish_and_publishes_english(self):
        hist = _hist()
        try:
            SR.configure("nzd", True)
            data, errors = {}, []
            oplog = os.path.join(hist, "oplog_ocr.json")
            bad_ocr = "DATE,OPEN,HIGH,LOW,CLOSE,VOLUME\n2026-13-40,3,3,3,3,0\n"

            def direct():
                raise RuntimeError("403 RBNZ")

            fetch = _fetch({"NZD_OCR.csv": bad_ocr})
            rep = R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, oplog,
                                          fetch_text=fetch, direct=direct, nz_today=NZ_TODAY)
            es, en = EIGHT[5]
            self.assertEqual(rep.get("corridor_error"), es)
            self.assertEqual(rep.get("corridor_error_en"), en)
            joined = " | ".join(errors)
            self.assertIn("fecha no válida", joined)
            pub, ok = TE.translate_nzd_notice("nzd_ocr_corridor: " + es)
            self.assertTrue(ok)
            self.assertIn(en, pub)
            log = json.load(open(oplog, encoding="utf-8"))
            dumped = json.dumps(log, ensure_ascii=False)
            self.assertIn(es, dumped)
            self.assertNotIn(en, dumped)
        finally:
            SR.configure(None, False)
            shutil.rmtree(hist, ignore_errors=True)

    def test_backup_diff_and_backup_error_published_in_english(self):
        hist = _hist()
        try:
            SR.configure("nzd", True)
            data, errors = {}, []
            oplog = os.path.join(hist, "oplog_diff.json")

            def direct():
                got, _ = NB2.read_pipeline(_fetch(), "2026-12-01", NZ_TODAY)
                backup = {k: list(v) for k, v in got.items()}
                key = "B2:INM.DB01.NZZV"
                d, v = backup[key][-1]
                backup[key][-1] = (d, v + 0.5)
                return backup

            R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, oplog,
                                    fetch_text=_fetch(), direct=direct, nz_today=NZ_TODAY)
            joined = " | ".join(errors)
            self.assertTrue(any(e.startswith("nzd_b2_backup_diff:") for e in errors), joined)
            self.assertIn("diferencias", joined)
            pub, ok = TE.translate_nzd_notice(errors[0])
            self.assertTrue(ok, errors[0])
            self.assertNotIn("diferencias", pub)
            self.assertIn("differences", pub)
            log = json.load(open(oplog, encoding="utf-8"))
            dumped = json.dumps(log, ensure_ascii=False)
            self.assertNotIn("differences VPS", dumped)

            data, errors = {}, []
            oplog = os.path.join(hist, "oplog_backup.json")

            def direct_es():
                raise NB2.B2CheckError("NZD_BILL_30D.csv: HTTP 503 en GitHub raw")

            stale = _fetch({"NZD_BILL_30D.csv": "Date,Value\n2026-12-04,3.1\n"})
            rep = R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, oplog,
                                          fetch_text=stale, direct=direct_es, nz_today=NZ_TODAY)
            self.assertEqual(rep.get("backup_error"), "NZD_BILL_30D.csv: HTTP 503 en GitHub raw")
            self.assertEqual(rep.get("backup_error_en"), "NZD_BILL_30D.csv: HTTP 503 on GitHub raw")
            log = json.load(open(oplog, encoding="utf-8"))
            self.assertIn("HTTP 503 en GitHub raw", json.dumps(log, ensure_ascii=False))
        finally:
            SR.configure(None, False)
            shutil.rmtree(hist, ignore_errors=True)

    def test_publish_copy_translates_without_rewriting_original_oplog(self):
        hist = _hist()
        data_dir = tempfile.mkdtemp()
        try:
            oplog = os.path.join(hist, "oplog.json")
            original = {"entries": [{
                "timestamp": "2026-12-31T19:29:21+00:00",
                "type": "NZD_B2_SOURCE",
                "category": "system",
                "details": {"source": "pipeline", "check_failed": REAL},
            }]}
            with open(oplog, "w", encoding="utf-8") as f:
                json.dump(original, f, ensure_ascii=False)
            R._publish_oplog_copy(oplog, data_dir)
            kept = json.load(open(oplog, encoding="utf-8"))
            published = json.load(open(os.path.join(data_dir, "oplog.json"), encoding="utf-8"))
            self.assertEqual(kept, original)
            self.assertIn(REAL, json.dumps(kept, ensure_ascii=False))
            self.assertIn(REAL_EN, json.dumps(published, ensure_ascii=False))
            self.assertNotIn("último", json.dumps(published, ensure_ascii=False))
        finally:
            shutil.rmtree(hist, ignore_errors=True)
            shutil.rmtree(data_dir, ignore_errors=True)

    def test_guard_missing_spanish_reason_stays_spanish(self):
        hist = _hist()
        try:
            SR.configure("nzd", True)
            data, errors = {}, []
            oplog = os.path.join(hist, "oplog_guard.json")

            def direct():
                raise RuntimeError("403 RBNZ")

            R._nzd_b2_from_pipeline(None, data, hist, "2026-12-01", errors, oplog,
                                    fetch_text=_fetch({"NZD_BILL_30D.csv": "Date,Value\n2026-12-04,3.1\n"}),
                                    direct=direct, nz_today=NZ_TODAY)
            notes = [ev.get("note_es") or "" for ev in SR.events()]
            notes_en = [ev.get("note_en") or "" for ev in SR.events()]
            self.assertTrue(notes)
            self.assertTrue(any("último dato" in n for n in notes), notes)
            self.assertFalse(any("latest observation" in n for n in notes), notes)
            self.assertTrue(any("latest observation" in n for n in notes_en), notes_en)
        finally:
            SR.configure(None, False)
            shutil.rmtree(hist, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
