"""CORRECCION_10 · La columna AORRLFCRT rellenada tarde entra con su fecha; si sigue vacía, queda sin dato y nunca 0."""
import csv
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ingest import blocks_aud
from ingest.providers import RbaProvider
from ingest import run as R

ROOT = Path(__file__).resolve().parents[1]
# Extracto fijo de la copia del RBA del 31-dic-2026 guardada en el acta; no depende de los registros diarios.
SAMPLE = (
    "Series ID,AESAT,AORRLFCRT\n"
    "11-Sep-2023,100000,2054\n"
    "31-Aug-2026,168193,3868\n"
    "29-Sep-2026,188271,3867\n"
    "30-Sep-2026,190150,3864\n"
    "01-Oct-2026,188640,\n"
    "16-Nov-2026,191807,\n"
    "30-Dec-2026,171947,\n"
)
# Fila anterior al inicio de history/aud/AORRLFCRT.csv (11-sep-2023): no debe entrar al releer.
SAMPLE_WITH_OLD = (
    "Series ID,AESAT,AORRLFCRT\n"
    "01-Sep-2023,99000,2000\n"
    "11-Sep-2023,100000,2054\n"
    "31-Aug-2026,168193,3868\n"
    "29-Sep-2026,188271,3867\n"
    "30-Sep-2026,190150,3864\n"
    "01-Oct-2026,188640,\n"
    "16-Nov-2026,191807,\n"
    "30-Dec-2026,171947,\n"
)
KEYS = ("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb")


def cfg_subset():
    cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
    cb = cfg["blocks"]["central_bank"]
    cfg["blocks"] = {"central_bank": {"series": {k: cb["series"][k] for k in KEYS}}}
    return cfg, cb


def _write_hist(hist, last_date="2026-08-31", last_val="3868.0"):
    os.makedirs(hist, exist_ok=True)
    with open(os.path.join(hist, "AORRLFCRT.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "AORRLFCRT"])
        w.writerow(["2023-09-11", "2054.0"])
        w.writerow([last_date, last_val])
    with open(os.path.join(hist, "AESAT.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "AESAT"])
        w.writerow(["2026-08-31", "168193.0"])
        w.writerow(["2026-12-30", "171947.0"])


def _fixture_dir(sample):
    d = tempfile.mkdtemp()
    src = ROOT / "fixtures" / "aud"
    for name in os.listdir(src):
        shutil.copy(src / name, os.path.join(d, name))
    with open(os.path.join(d, "rba_a3_es.csv"), "w", encoding="utf-8") as f:
        f.write(sample)
    return d


class AudLateColumn(unittest.TestCase):
    def test_late_filled_column_keeps_its_date(self):
        text = SAMPLE
        short = RbaProvider.parse(text, ["AORRLFCRT"], since="2026-11-16")
        self.assertEqual(short.get("AORRLFCRT"), [])
        full = RbaProvider.parse(text, ["AORRLFCRT"], since="2026-08-31")
        self.assertEqual(full["AORRLFCRT"][-1], ("2026-09-30", 3864.0))
        cfg, cb = cfg_subset()
        ids = [cfg["blocks"]["central_bank"]["series"][k]["id"] for k in KEYS]
        data = {"AESAT": [("2026-12-30", 10000.0)], "AORRLFCRT": full["AORRLFCRT"],
                ids[1]: [], ids[2]: [], "_rba_missing": set()}
        entry = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {}, cb["thresholds"], zero_if_empty=KEYS)[KEYS[0]]
        self.assertNotEqual(entry.get("value"), 0.0)
        self.assertIsNone(entry.get("value"))
        self.assertEqual(entry.get("status"), "unavailable")
        cause = entry.get("withheld_cause") or ""
        self.assertIn("2026-09-30", cause)
        self.assertIn("3864", cause)
        self.assertNotIn("2026-08-31", cause)

    def test_fetch_rereads_late_column_from_sample_file(self):
        """Ejecuta fetch_aud con un archivo de ejemplo: entra septiembre, el resto de columnas no cambia, nunca 0."""
        cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
        fx = _fixture_dir(SAMPLE_WITH_OLD)
        hist = tempfile.mkdtemp()
        oplog = os.path.join(hist, "oplog.json")
        try:
            _write_hist(hist)
            aesat_before = list(csv.reader(open(os.path.join(hist, "AESAT.csv"), encoding="utf-8")))
            a = SimpleNamespace(lane="daily", backfill=False, fixtures=fx)
            errors = []
            blocks = R.fetch_aud(cfg, a, {}, hist, oplog, errors)
            rows = list(csv.reader(open(os.path.join(hist, "AORRLFCRT.csv"), encoding="utf-8")))
            by_date = {r[0]: r[1] for r in rows[1:] if len(r) >= 2}
            self.assertEqual(by_date.get("2026-09-30"), "3864.0")
            self.assertNotIn("2026-09-01", by_date)
            self.assertNotIn("2023-09-01", by_date)
            self.assertEqual(min(by_date), "2023-09-11")
            self.assertNotEqual(by_date.get("2026-10-01"), "0")
            self.assertNotIn("2026-10-01", by_date)
            aesat_after = list(csv.reader(open(os.path.join(hist, "AESAT.csv"), encoding="utf-8")))
            # AESAT del fixture de ejemplo sí puede añadir 29/30-sep y posteriores; no debe reescribir 2026-08-31 ni 2026-12-30.
            aesat_map_before = {r[0]: r[1] for r in aesat_before[1:]}
            aesat_map_after = {r[0]: r[1] for r in aesat_after[1:]}
            self.assertEqual(aesat_map_after.get("2026-08-31"), aesat_map_before.get("2026-08-31"))
            self.assertEqual(aesat_map_after.get("2026-12-30"), "171947.0")
            entry = blocks["central_bank"]["series"]["sf_repos_surplus_rate"]
            self.assertIsNone(entry.get("value"))
            self.assertNotEqual(entry.get("value"), 0)
            self.assertEqual(entry.get("status"), "unavailable")
            cause = entry.get("withheld_cause") or ""
            self.assertIn("2026-09-30", cause)
            self.assertIn("3864", cause)
        finally:
            shutil.rmtree(fx, ignore_errors=True)
            shutil.rmtree(hist, ignore_errors=True)

    def test_reread_skips_when_last_table_is_not_a3_es(self):
        cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
        rba = RbaProvider(fixtures_dir=None)
        rba.last_text = SAMPLE
        rba.last_table = "f1-data"
        data = {"AORRLFCRT": [("2026-08-31", 3868.0)], "AESAT": [("2026-12-30", 171947.0)]}
        before = {k: list(v) for k, v in data.items()}
        hist = tempfile.mkdtemp()
        try:
            _write_hist(hist)
            R._reread_late_rba_columns(rba, cfg, hist, data, fixtures=True)
            self.assertEqual(data["AORRLFCRT"], before["AORRLFCRT"])
            self.assertEqual(data["AESAT"], before["AESAT"])
        finally:
            shutil.rmtree(hist, ignore_errors=True)

    def test_empty_column_stays_no_data(self):
        cfg, cb = cfg_subset()
        data = {"AESAT": [("2026-12-30", 10000.0)], "AORRLFCRT": [], "_rba_missing": set()}
        entry = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {}, cb["thresholds"], zero_if_empty=KEYS)[KEYS[0]]
        self.assertIsNone(entry.get("value"))
        self.assertNotEqual(entry.get("value"), 0)
        self.assertEqual(entry.get("status"), "unavailable")
        self.assertIn("sin dato", entry.get("withheld_cause") or "")


if __name__ == "__main__":
    unittest.main()
